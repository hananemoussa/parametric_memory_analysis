"""Mistral readouts and native GA current/frozen streams."""
import json
import os
import random
import time
from pathlib import Path

import numpy as np
import torch

from memory_study.readers.loading import attach_ga, load_plain, zero_ga_weights
from memory_study.writers.ga import move
from .store import CONFIG, ROOT, RUN, Records, code_key, digest, sha, snapshot

VERSION = code_key("src/memory_study/protocol48/reader.py", "src/memory_study/readers/loading.py")
BASE_VERSION = "25eff7ee1acb6fe2b19eea0eb446fe85ffdbcd2f266fdf6c26b8a9258a2fc0df"
GA_WRITER_VERSION = "25eff7ee1acb6fe2b19eea0eb446fe85ffdbcd2f266fdf6c26b8a9258a2fc0df"
BASE_STATE = digest({"base": CONFIG["base"], "precision": CONFIG["read_precision"]})


def seed():
    value = CONFIG["seed"]
    random.seed(value)
    np.random.seed(value)
    torch.manual_seed(value)


def torch_atomic(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".{os.getpid()}.tmp")
    try:
        torch.save(payload, temporary)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class Reader:
    def __init__(self, shard, ga=False):
        seed()
        self.shard = shard
        self.model, self.tok, artifact = load_plain(ROOT, verify=False)
        self.tok.padding_side = "left"
        self.store = Records(RUN / "predictions" / f"{shard}.sqlite")
        self.write_log = Records(RUN / "writes" / f"{shard}.sqlite")
        self.ga = ga
        self.zeros = None
        self.batch_size = 8
        self.long_prompt_batch_tokens = 16000
        if ga:
            self._attach(artifact)

    def _attach(self, artifact):
        for role, stored in (("base", "reader"), ("ga", "ga")):
            if artifact["models"][stored]["resolved_revision"] != CONFIG[role]["revision"]:
                raise ValueError("Unexpected cached model revision")
        config = json.loads((snapshot("ga") / "adapter_config.json").read_text())
        required = dict(fastlora_window=1024, fastlora_attn_len=8192, fastlora_r=1024,
                        fastlora_max_rank=128, fastlora_inter_size=1024, fastlora_alpha=64,
                        fastlora_arch="aassbb", fastlora_merge="pre-norm-sum", fastlora_norm="svd",
                        target_modules=["o_proj"], fastlora_param=["o_proj"])
        if any(config.get(key) != value for key, value in required.items()):
            raise ValueError("Unexpected GA release configuration")
        self.model = attach_ga(self.model, artifact)
        self.zeros = zero_ga_weights(self.model)
        self.shared_b = {name: self.model.base_model.model.get_submodule(name).fastlora_B.weight.detach().cpu().unsqueeze(0)
                         for name in self.zeros}
        self.scaling = {name: float(self.model.base_model.model.get_submodule(name).fastlora_scaling)
                        for name in self.zeros}
        if not self.scaling or set(self.scaling.values()) != {64 / 1024}:
            raise ValueError("Unexpected GA application multiplier")

    def write(self, text, parent=None, frozen=False, *, cached_only=False):
        """Return the cumulative native factors and pre-normalization statistics."""
        source_hash = sha(text.encode("utf-8"))
        key = digest(dict(version=GA_WRITER_VERSION, config=CONFIG["ga"], base=BASE_STATE,
                          source=source_hash, parent=parent["key"] if parent else None,
                          frozen=frozen if parent or len(self.tok(text).input_ids) > 1024 else False,
                          runtime={"torch": torch.__version__}, seed=CONFIG["seed"]))
        path = ROOT / ".cache/protocol48_states/ga" / f"{key}.pt"
        import fcntl
        path.parent.mkdir(parents=True, exist_ok=True)
        lock = path.with_suffix(".lock")
        with lock.open("a") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            if path.is_file():
                cached = torch.load(path, weights_only=True, map_location="cpu")
                cached["weights"] = {name: {"lora_a": a, "lora_b": self.shared_b[name]}
                                     for name, a in cached.pop("a").items()}
                return cached
            if cached_only:
                return None
            return self._write(text, source_hash, key, path, parent, frozen)

    @torch.inference_mode()
    def _write(self, text, source_hash, key, path, parent, frozen):
        torch.cuda.synchronize()
        started = time.perf_counter()
        ids = self.tok.encode(text, add_special_tokens=True)
        if not ids:
            raise ValueError("Empty GA source tokens")
        generator_state = parent["rng"] if parent else None
        weights = move(parent["weights"], self.model.device) if parent else None
        stats = ({name: tensor.to(self.model.device) for name, tensor in parent["stats"].items()}
                 if parent else None)
        with torch.random.fork_rng(devices=[torch.cuda.current_device()]):
            if generator_state is None:
                torch.manual_seed(CONFIG["seed"])
            else:
                torch.set_rng_state(generator_state["cpu"])
                torch.cuda.set_rng_state(generator_state["cuda"])
            windows = []
            for offset in range(0, len(ids), 1024):
                window = torch.tensor([ids[offset:offset + 1024]], device=self.model.device)
                mask = torch.ones_like(window)
                outputs = self.model(input_ids=window, attention_mask=mask, use_cache=False,
                                     output_hidden_states=True, fastlora_weights=None if frozen else weights)
                tensors = self.model.to_lora_weights(
                    [x.unsqueeze(1) for x in outputs.hidden_states], mask.unsqueeze(1),
                    outer_product=stats, return_outer_product=True,
                )
                if set(tensors) != set(self.zeros):
                    raise ValueError("GA layer coverage mismatch")
                weights = {name: {k: v[k] for k in ("lora_a", "lora_b")} for name, v in tensors.items()}
                stats = {name: v["outer_product"] for name, v in tensors.items()}
                windows.append([offset, offset + window.shape[-1]])
            rng = {"cpu": torch.get_rng_state(), "cuda": torch.cuda.get_rng_state()}
        if windows[-1][-1] != len(ids):
            raise ValueError("GA token coverage mismatch")
        torch.cuda.synchronize()
        result = dict(key=key, weights=move(weights, "cpu"), rng=rng,
                      stats={name: t.cpu() for name, t in stats.items()})
        if not all(torch.equal(w["lora_b"], self.shared_b[name]) for name, w in result["weights"].items()):
            raise ValueError("GA B factors differ from the shared generator projection")
        torch_atomic(path, dict(key=key, a={name: pair["lora_a"] for name, pair in result["weights"].items()},
                                stats=result["stats"], rng=rng))
        self.write_log.add(key, dict(key=key, method="ga", status="COMPLETE",
                                     source_hash=source_hash, tokens=len(ids), windows=windows,
                                     parent=parent["key"] if parent else None, frozen=frozen,
                                     weight_bytes=sum(t.numel() * t.element_size() for v in weights.values() for t in v.values()),
                                     statistics_bytes=sum(t.numel() * t.element_size() for t in stats.values()),
                                     disk_bytes=path.stat().st_size, scaling=self.scaling,
                                     seconds=time.perf_counter() - started,
                                     peak_allocated=torch.cuda.max_memory_allocated(),
                                     peak_reserved=torch.cuda.max_memory_reserved()))
        return result

    def serialize(self, row, evidence, multiple_choice=False):
        options = row.get("options")
        if multiple_choice:
            options = "\n".join(f"{letter}. {choice}" for letter, choice in zip("ABCD", options))
            question = f'{row["question"]}\n\n{options}\n\nAnswer with one letter (A, B, C, or D).'
            limit = 8
        else:
            question, limit = row["question"], row["limit"]
        def prompt(source):
            if "original_template" in row:
                template = row["original_template"] if source is not None else row["closed_template"]
                return template.format(input=question, context=source)
            if row.get("prompt_protocol") == "quality-v1.0.1-title-author":
                question_text = f'Title: {row["title"]}\nAuthor: {row["author"]}\n\n{question}'
                return f"Source:\n{source}\n\n{question_text}" if source is not None else question_text
            if row.get("neutral_audit"):
                question_text = "Answer the question concisely.\n\n" + question
                return f"Source:\n{source}\n\n{question_text}" if source is not None else question_text
            if row["benchmark"] == "ifeval" and source is not None:
                return f"Background text (not part of the following instruction):\n{source}\n\nInstruction:\n{question}"
            if row["benchmark"] == "fictionalqa":
                question_text = "Answer the following question concisely.\n\n" + question
            else:
                question_text = question
            return f"Source:\n{source}\n\n{question_text}" if source is not None else question_text

        def encode(source):
            return self.tok.apply_chat_template([{"role": "user", "content": prompt(source)}],
                                                 tokenize=True, add_generation_prompt=True)

        ids = encode(evidence)
        source_tokens = None
        truncated = False
        if len(ids) + limit > CONFIG["context"] and evidence is not None and "original_template" in row:
            full_tokens = self.tok.encode(evidence, add_special_tokens=False)
            total = len(full_tokens)
            size = min(total - 1, CONFIG["context"] - len(encode("")) - limit)
            while size > 0:
                half = size // 2
                cut = full_tokens[:half] + full_tokens[total - (size - half):]
                ids = encode(self.tok.decode(cut, skip_special_tokens=True))
                if len(ids) + limit <= CONFIG["context"]:
                    source_tokens = [total, size]
                    truncated = True
                    break
                size -= max(1, len(ids) + limit - CONFIG["context"])
        if len(ids) + limit > CONFIG["context"]:
            return None, limit, dict(status="BLOCKED", reason="context_overflow", prompt_length=len(ids))
        return ids, limit, dict(prompt_length=len(ids), icl_truncated=truncated, source_tokens=source_tokens)

    @torch.inference_mode()
    def _generate(self, items, weights, limit):
        encoded = self.tok.pad({"input_ids": [item[0] for item in items]},
                               padding=True, return_attention_mask=True, return_tensors="pt").to(self.model.device)
        args = {}
        if self.ga:
            factors = weights if weights is not None else self.zeros
            args["fastlora_weights"] = {
                name: {key: value.expand(len(items), *value.shape[1:]) for key, value in pair.items()}
                for name, pair in factors.items()
            }
        args["inputs" if self.ga else "input_ids"] = encoded.input_ids
        out = self.model.generate(attention_mask=encoded.attention_mask,
                                  do_sample=False, num_beams=1, max_new_tokens=limit,
                                  pad_token_id=self.tok.eos_token_id, use_cache=True, **args)
        return out[:, encoded.input_ids.shape[-1]:].tolist()

    def fixture(self):
        from .score import exact
        row = dict(question="Which station is Project Winopa assigned to? Give only the station name.",
                   limit=32, benchmark="c4")
        if exact("Winopa.", "winopa") is not True or exact("I don't know", "Winopa") is not False:
            raise ValueError("Controlled scoring fixture failed")
        ids, limit, _ = self.serialize(row, None)
        if not ids:
            raise ValueError("Prompt serialization fixture failed")
        state = self.write("Project Winopa is assigned to station Delona.") if self.ga else None
        if state:
            with torch.inference_mode():
                from fastlora.eval_utils import fastlora_generate_adaptor
                with torch.random.fork_rng(devices=[torch.cuda.current_device()]):
                    torch.manual_seed(CONFIG["seed"])
                    native = fastlora_generate_adaptor(self.model, self.tok,
                        "Project Winopa is assigned to station Delona.", merge_strategy="concat",
                        max_window_size=1024)
                for name, values in native.items():
                    for key, value in values.items():
                        if not torch.equal(value.cpu(), state["weights"][name][key]):
                            raise ValueError("GA one-window native parity failed")
        weights = move(state.get("weights", {}), self.model.device) if state and "weights" in state else None
        test = [ids, ids[:-2]]
        single = [self._generate([(item, "")], weights, 8)[0] for item in test]
        batched = self._generate([(item, "") for item in test], weights, 8)
        eos = self.tok.eos_token_id
        def unpad(values):
            return values[:values.index(eos) + 1] if eos in values else values
        if [unpad(values) for values in single] != [unpad(values) for values in batched]:
            self.batch_size = 1
        value = dict(method="ga" if self.ga else "base", native_one_window="passed" if self.ga else None,
                     batching_parity=self.batch_size == 8, batch_size=self.batch_size,
                     gpu=torch.cuda.get_device_name(), torch=str(torch.__version__),
                     cuda=torch.version.cuda, seed=CONFIG["seed"])
        print(json.dumps({"fixture": value}), flush=True)

    def read(self, jobs, state=None):
        key = state["key"] if state else BASE_STATE
        grouped = {}
        links = []
        for row, condition, evidence, multiple_choice in jobs:
            ids, limit, metadata = self.serialize(row, evidence, multiple_choice)
            actual_condition = ("ICL-truncated" if condition == "ICL" and metadata.get("icl_truncated")
                                else condition)
            prompt_key = digest(ids) if ids is not None else None
            pred_key = digest(dict(state=key, prompt=prompt_key, limit=limit, decode=CONFIG["decode"],
                                   code=VERSION if self.ga else BASE_VERSION, overflow=row["question_id"] if ids is None else None))
            cached = self.store.get(pred_key)
            if ids is None and cached is None:
                self.store.add(pred_key, dict(metadata, key=pred_key, state=key, prompt_hash=None))
            elif cached is None:
                grouped.setdefault(limit, {})[pred_key] = (ids, metadata)
            links.append((row, actual_condition, multiple_choice, pred_key))
        # Publish dependency links before generation so interrupted batches remain reportable.
        link_store = Records(RUN / "observations" / f"{self.shard}.sqlite")
        for row, condition, mc, pred_key in links:
            item = dict(question_id=row["question_id"], source_id=row["source_id"], benchmark=row["benchmark"],
                        condition=condition, mc=mc, prediction_key=pred_key, state=key,
                        prompt_protocol=row.get("prompt_protocol"), retrieval_key=row.get("retrieval_key"))
            link_store.add(digest(item), item)
        if not grouped:
            return
        weights = move(state.get("weights", {}), self.model.device) if state and "weights" in state else None
        prompts = Records(RUN / "prompts" / f"{self.shard}.sqlite")
        eos = self.tok.eos_token_id
        for limit, pending in grouped.items():
            ordered = sorted(pending, key=lambda pred: (len(pending[pred][0]), pred))
            batch_size = self.batch_size
            start = 0
            while start < len(ordered):
                length = len(pending[ordered[start]][0])
                token_budget = self.long_prompt_batch_tokens if length > 16000 else 16000
                width = min(batch_size, max(1, token_budget // (length + limit)))
                keys = ordered[start:start + width]
                longest = len(pending[keys[-1]][0])
                if longest * len(keys) > token_budget:
                    keys = keys[:max(1, token_budget // longest)]
                window = [(pending[pred][0], pred) for pred in keys]
                started = time.perf_counter()
                try:
                    outputs = self._generate(window, weights, limit)
                except torch.OutOfMemoryError:
                    if token_budget == 16000 or len(window) == 1:
                        raise
                    self.long_prompt_batch_tokens = 16000
                    outputs = None
                if outputs is None:
                    keys = keys[:1]
                    window = window[:1]
                    torch.cuda.empty_cache()
                    outputs = self._generate(window, weights, limit)
                start += len(keys)
                elapsed = time.perf_counter() - started
                for (ids, pred), output in zip(window, outputs):
                    prompt_hash = digest(ids)
                    prompts.add(prompt_hash, {"token_ids": ids, "prompt_hash": prompt_hash})
                    stop = "length"
                    if eos in output:
                        output = output[:output.index(eos) + 1]
                        stop = "eos"
                    self.store.add(pred, dict(pending[pred][1], key=pred, prompt_hash=prompt_hash,
                                              raw=self.tok.decode(output, skip_special_tokens=True),
                                              completion_ids=output, stop=stop, state=key, status="COMPLETE",
                                              seconds=elapsed / len(window)))
