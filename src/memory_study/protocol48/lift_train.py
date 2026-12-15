"""Train and read the locked LIFT Mistral port from source-only teacher output."""
import argparse
import fcntl
import os
import time
from collections import defaultdict
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model, get_peft_model_state_dict, set_peft_model_state_dict

from .reader import BASE_STATE, Reader, seed, torch_atomic
from .run import jobs
from .store import CONFIG, ROOT, RUN, Records, digest, read_jsonl, sha

TARGETS = ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")


def example(tokenizer, pair):
    question = {"role": "user", "content": pair["question"]}
    prefix = tokenizer.apply_chat_template([question], tokenize=True, add_generation_prompt=True)
    ids = tokenizer.apply_chat_template([question, {"role": "assistant", "content": pair["answer"]}],
                                        tokenize=True)
    answer_tokens = ids[len(prefix):]
    if ids[:len(prefix)] != prefix or not answer_tokens or answer_tokens[-1] != tokenizer.eos_token_id:
        raise ValueError("LIFT assistant token boundary is invalid")
    if len(ids) > CONFIG["lift"]["max_tokens"]:
        raise ValueError("LIFT QA over 2048-token limit")
    return ids, [-100] * len(prefix) + answer_tokens


class LiftTrainer:
    def __init__(self, reader, rank=128):
        self.reader = reader
        self.rank = rank
        self.config = CONFIG["lift"]
        self.model = get_peft_model(reader.model, LoraConfig(
            r=rank, lora_alpha=rank, lora_dropout=0, bias="none",
            target_modules=list(TARGETS), task_type="CAUSAL_LM", init_lora_weights=True,
        ), autocast_adapter_dtype=True)
        reader.model = self.model
        self.index = Records(RUN / "synthesis/lift_index.sqlite")
        self.corpora = Records(RUN / "synthesis/lift.sqlite")
        self.runtime = dict(torch=str(torch.__version__), rank=rank, targets=TARGETS,
                            code=sha(Path(__file__).read_bytes()), seed=CONFIG["seed"])
        self.parameters = [p for p in self.model.parameters() if p.requires_grad]
        expected = len(TARGETS) * self.model.config.num_hidden_layers * 2
        if len(self.parameters) != expected or any(p.dtype != torch.float32 for p in self.parameters):
            raise ValueError("Unexpected LIFT trainable parameter layout")
        base_dtype = {p.dtype for p in self.model.parameters() if not p.requires_grad}
        if base_dtype != {torch.bfloat16}:
            raise ValueError(f"Unexpected LIFT nontrainable parameter dtype: {base_dtype}")
        self.initial = {k: p.detach().cpu().clone() for k, p in get_peft_model_state_dict(self.model).items()}
        self.active = None

    def load(self, record):
        if self.active != record["key"]:
            current = torch.load(record["path"], map_location="cpu", weights_only=True)
            if set(current) != set(self.initial):
                raise ValueError("LIFT cached factor set differs")
            set_peft_model_state_dict(self.model, current)
            self.active = record["key"]
        self.model.eval()
        return {"key": record["key"]}

    def corpus(self, source_hash):
        ref = self.index.get(source_hash)
        return self.corpora.get(ref["key"]) if ref else None

    def train(self, corpora, parent=None, *, fixture=False):
        refs = [corpus["key"] for corpus in corpora]
        key = digest(dict(base=BASE_STATE, runtime=self.runtime, config=self.config,
                          syntheses=refs, parent=parent["key"] if parent else None))
        target = ROOT / ".cache/protocol48_states/lift" / f"{key}.pt"
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if target.is_file():
                return dict(key=key, path=str(target))
            dataset = [example(self.reader.tok, pair) for corpus in corpora
                       for sentence in corpus["sentences"] for pair in sentence["pairs"]]
            if not dataset:
                raise ValueError("LIFT missing teacher QA")
            record = self._train(dataset, parent, fixture)
            torch_atomic(target, {k: v.detach().cpu() for k, v in get_peft_model_state_dict(self.model).items()})
            self.active = key
            self.reader.write_log.add(key, dict(record, key=key, path=str(target), method="lift",
                                               parent=parent["key"] if parent else None, syntheses=refs,
                                               source_hashes=[corpus["source_hash"] for corpus in corpora],
                                               disk_bytes=target.stat().st_size))
            return dict(key=key, path=str(target))

    def _train(self, dataset, parent, fixture):
        device = self.model.device
        if parent:
            self.load(parent)
        else:
            set_peft_model_state_dict(self.model, self.initial)
        self.active = None
        self.model.train()
        self.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        optimizer = torch.optim.AdamW(self.parameters, lr=self.config["lr"], betas=(.9,.999),
                                      eps=1e-8, weight_decay=0)
        generator = torch.Generator().manual_seed(CONFIG["seed"])
        batch = self.config["batch"]
        steps = total = 0
        torch.cuda.reset_peak_memory_stats()
        started = time.perf_counter()
        for _ in range(self.config["epochs"]):
            order = torch.randperm(len(dataset), generator=generator).tolist()
            for start in range(0, len(order), batch):
                group = [dataset[i] for i in order[start:start + batch]]
                supervised = sum(sum(token != -100 for token in labels) for _, labels in group)
                loss_total = 0
                optimizer.zero_grad(set_to_none=True)
                for ids, labels in group:
                    inputs = torch.tensor([ids], device=device)
                    targets = torch.tensor([labels], device=device)
                    with torch.autocast("cuda", dtype=torch.bfloat16):
                        output = self.model(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                                            labels=targets, use_cache=False)
                        loss = output.loss * ((targets != -100).sum() / supervised)
                    loss.backward()
                    loss_total += loss.detach().item()
                torch.nn.utils.clip_grad_norm_(self.parameters, 1.0, error_if_nonfinite=True)
                optimizer.step()
                total += loss_total
                steps += 1
                if fixture:
                    break
            if fixture:
                break
        self.model.gradient_checkpointing_disable()
        self.model.eval()
        torch.cuda.synchronize()
        return dict(status="COMPLETE", fixture=fixture, pairs=len(dataset), global_batch=batch,
                    supervised_tokens=sum(sum(v != -100 for v in row[1]) for row in dataset),
                    total_tokens=sum(len(row[0]) for row in dataset), steps=steps, rank=self.rank,
                    alpha=self.rank, loss=total / steps, seconds=time.perf_counter() - started,
                    peak_allocated=torch.cuda.max_memory_allocated(), peak_reserved=torch.cuda.max_memory_reserved(),
                    factor_bytes=sum(p.numel() * p.element_size() for p in self.parameters))

    def fixture(self):
        row = dict(question="Which station is Project Winopa assigned to? Give only the station name.",
                   limit=32, benchmark="c4")
        fixture_source = "Project Winopa is assigned to station Delona. Its launch date is 2044-11-12."
        data = self.corpus(sha(fixture_source.encode()))
        if data is None:
            data = dict(source_hash="fixture", key="non_scored_training_fixture", sentences=[
                {"pairs": [{"question": row["question"], "answer": "Delona"}]},
            ])
        state = self.train([data], fixture=True)
        factors = torch.load(state["path"], map_location="cpu", weights_only=True)
        if not any(not torch.equal(factors[key], value) for key, value in self.initial.items()):
            raise ValueError("LIFT fixture training did not change any factors")
        ids, limit, _ = self.reader.serialize(row, None)
        self.load(state)
        output = self.reader._generate([(ids, "")], None, min(limit, 8))
        from .score import exact
        fixture_response = self.reader.tok.decode(output[0], skip_special_tokens=True)
        print(f"LIFT write/read fixture completed, source_corpus={data['source_hash']}, "
              f"strict_fixture_correct={exact(fixture_response,'Delona')}", flush=True)


def selected(cohort):
    directory = RUN / "manifests" / cohort
    sources = {r["source_id"]: r for r in read_jsonl(directory / "writer/sources.jsonl")}
    queries = read_jsonl(directory / "evaluator/queries.jsonl")
    if cohort == "controlled":
        queries = [r for r in queries if r["world"] < 2 and r["benchmark"] == "c1"]
    group = defaultdict(list)
    for row in queries:
        group[row["source_id"]].append(row)
    return sources, group


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cohorts", nargs="+", choices=("controlled", "quality", "multifieldqa_en", "qasper", "fictionalqa"))
    parser.add_argument("--hours", type=float, default=6)
    parser.add_argument("--fixture-only", action="store_true")
    args = parser.parse_args()
    deadline = time.monotonic() + 3600 * args.hours
    reader = Reader("lift-first-wave")
    reader.fixture()
    trainer = LiftTrainer(reader)
    trainer.fixture()
    if args.fixture_only:
        return
    pending = [(sid, sources[sid], rows) for name in args.cohorts for sources, grouped in [selected(name)]
               for sid, rows in grouped.items()]
    while pending and time.monotonic() < deadline - 180:
        waiting = []
        for sid, source, rows in pending:
            corpus = trainer.corpus(source["source_hash"])
            if not corpus:
                waiting.append((sid, source, rows))
                continue
            try:
                state = trainer.train([corpus])
                reader.read(jobs(rows, "LIFT"), trainer.load(state))
                print(f"{sid} {state['key']} COMPLETE", flush=True)
                mismatch_id = rows[0].get("mismatch")
                if mismatch_id:
                    directory = RUN / "manifests" / ("controlled" if rows[0]["benchmark"] == "c1" else "fictionalqa")
                    candidates = {r["source_id"]: r for r in read_jsonl(directory / "writer/sources.jsonl")}
                    wrong = trainer.corpus(candidates[mismatch_id]["source_hash"])
                    if wrong:
                        wrong_state = trainer.train([wrong])
                        reader.read(jobs(rows, "LIFT-mismatch"), trainer.load(wrong_state))
                    else:
                        waiting.append((sid, source, rows))
            except (ValueError, RuntimeError) as exc:
                print(f"{sid} BLOCKED {type(exc).__name__} {str(exc)[:300]}", flush=True)
        if len(pending) == len(waiting):
            break
        pending = waiting
    print(f"Waiting source dependencies: {len(pending)}", flush=True)


if __name__ == "__main__":
    main()
