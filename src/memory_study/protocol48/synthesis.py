"""Source-only, lossless teacher cache for LIFT and EntiGraph."""
import argparse
import ast
import heapq
import itertools
import json
import os
import re
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

from .store import CONFIG, ROOT, RUN, Records, canonical, digest, read_jsonl, seed_hash, sha, snapshot


def native_constants(path, names):
    tree = ast.parse(path.read_text())
    values = {}
    for item in tree.body:
        if isinstance(item, ast.Assign):
            for target in item.targets:
                if isinstance(target, ast.Name) and target.id in names:
                    values[target.id] = ast.literal_eval(item.value)
    if set(values) != set(names):
        raise ValueError("Native prompt file is missing required constants")
    return values


LIFT_NAMES = ("DEFAULT_TASK_DESCRIPTION", "DEFAULT_JSON_FORMAT", "DEFAULT_USER_PROMPT")
GRAPH_NAMES = (
    "OPENAI_API_SYSTEM_QUALITY_GENERATE_ENTITIES",
    "OPENAI_API_SYSTEM_QUALITY_GENERATE_TWO_ENTITY_RELATIONS",
    "OPENAI_API_SYSTEM_QUALITY_GENERATE_THREE_ENTITY_RELATIONS",
)


def parse_json(output):
    output = output.strip()
    if output.startswith("```json") and output.endswith("```"):
        output = output[len("```json"):-3].strip()
    return json.loads(output)


def parse_lift(output):
    entries = parse_json(output)["qa_list"]
    if not isinstance(entries, list):
        raise ValueError("qa_list must be an array")
    accepted = []
    for entry in entries:
        if isinstance(entry, dict):
            pair = (entry.get("question"), entry.get("answer"))
            if all(isinstance(field, str) and field.strip() for field in pair):
                accepted.append(dict(question=pair[0].strip(), answer=pair[1].strip()))
    if not accepted:
        raise ValueError("No parseable teacher QA")
    return accepted[:10]


def parse_lift_literal_escapes(output):
    """Escape literal TeX backslashes in otherwise valid teacher JSON."""
    def escape_equation(equation):
        return re.sub(r'(\\\\|\\u[0-9a-fA-F]{4})|\\[A-Za-z]+',
                      lambda match: match[0] if match[1] else "\\" + match[0], equation[0])

    repaired = re.sub(r'\$[^"$\n]+\$', escape_equation, output)
    repaired = re.sub(r'(\\\\|\\["/bfnrt]|\\u[0-9a-fA-F]{4})|\\[^\r\n]',
                      lambda match: match[0] if match[1] else "\\" + match[0], repaired)
    # A mixed curly opener and straight closer is literal content when
    # question text immediately continues past the straight quote.
    repaired = re.sub(r'(“[^“”"\\\n]{1,100})"(?=\s*[A-Za-z])', r'\1\\"', repaired)

    def escape_field_quotes(field):
        value = re.sub(r'(\\.)|"', lambda match: match[0] if match[1] else r'\"', field[2])
        return field[1] + value + field[3]

    # A complete question or answer on its own line gives an exact string boundary.
    repaired = re.sub(r'(?m)^([ \t]*"(?:question|answer)"[ \t]*:[ \t]*")([^\r\n]*)("[ \t]*,?[ \t]*\r?$)',
                      escape_field_quotes, repaired)
    if repaired == output:
        raise ValueError("No invalid literal escape in the teacher output")
    return parse_lift(repaired)


def parse_graph(output):
    result = parse_json(output)
    if not isinstance(result["entities"], list) or not isinstance(result["summary"], str):
        raise ValueError("Invalid entity schema")
    entities = {}
    for value in result["entities"]:
        if isinstance(value, str) and value.strip():
            entity = unicodedata.normalize("NFC", value).strip()
            entities.setdefault(entity.casefold(), entity)
    return dict(entities=list(entities.values()), summary=result["summary"])


class SynthesisDeferred(Exception):
    """The job has insufficient time for a new teacher call."""


def lift_paragraphs(source):
    return [part.strip() for part in re.split(r"\n[ \t]*\n", source) if part.strip()]


class Teacher:
    def __init__(self, cache_scope="synthesis"):
        import torch
        from transformers import AutoConfig, AutoTokenizer, Qwen3_5ForConditionalGeneration, __version__
        from safetensors import __version__ as safe_version
        self.torch = torch
        self.path = snapshot("teacher")
        self.config = AutoConfig.from_pretrained(self.path, local_files_only=True)
        self.tokenizer = AutoTokenizer.from_pretrained(self.path, local_files_only=True)
        if torch.cuda.device_count() == 1 and torch.cuda.get_device_properties(0).total_memory < 70 * 1024**3:
            raise RuntimeError("The pinned BF16 teacher requires an 80 GB GPU for the one-GPU placement")
        self.model = Qwen3_5ForConditionalGeneration.from_pretrained(
            self.path, local_files_only=True, dtype=torch.bfloat16,
            device_map={"":0} if torch.cuda.device_count()==1 else "balanced",
            attn_implementation="sdpa",
        ).eval()
        if {parameter.device.type for parameter in self.model.parameters()} != {"cuda"}:
            raise RuntimeError("The pinned teacher was not fully placed on accelerators")
        self.runtime = dict(config=CONFIG["teacher"], torch=str(torch.__version__), transformers=__version__,
                            safetensors=safe_version, cuda=torch.version.cuda,
                            chat_template_sha=sha(self.tokenizer.chat_template.encode()),
                            dtype="bfloat16", attention="sdpa", devices=torch.cuda.device_count())
        self.cache_dir = RUN / cache_scope
        self.cache = Records(self.cache_dir / "teacher_calls.sqlite")
        self.n_calls = 0
        self.n_hits = 0
        self.batch_size = 1

    @classmethod
    def cached(cls, runtime):
        from transformers import AutoConfig, AutoTokenizer

        teacher = cls.__new__(cls)
        teacher.runtime = runtime
        teacher.path = snapshot("teacher")
        teacher.config = AutoConfig.from_pretrained(teacher.path, local_files_only=True)
        teacher.tokenizer = AutoTokenizer.from_pretrained(teacher.path, local_files_only=True)
        if (runtime["config"] != CONFIG["teacher"]
                or runtime["chat_template_sha"] != sha(teacher.tokenizer.chat_template.encode())):
            raise ValueError("Saved teacher runtime differs from the frozen source recipe")
        teacher.cache_dir = RUN / "synthesis"
        teacher.cache = Records(teacher.cache_dir / "teacher_calls.sqlite")
        teacher.n_hits = teacher.n_calls = 0
        teacher.batch_size = 1
        return teacher

    def serialized(self, messages, limit, usage):
        prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                                    enable_thinking=False)
        tokens = self.tokenizer.encode(prompt, add_special_tokens=False)
        if not tokens or "<think>\n\n</think>" not in prompt[-128:]:
            raise ValueError("Qwen non-thinking serialization fixture failed")
        if len(tokens) + limit > self.config.text_config.max_position_embeddings:
            raise ValueError("Teacher context overflow")
        return tokens, digest({"runtime": self.runtime, "prompt": tokens, "limit": limit,
                               "greedy": True, "usage": usage})

    def call(self, messages, limit, *, usage, can_generate=None):
        tokens, key = self.serialized(messages, limit, usage)
        rec = self.cache.get(key)
        if rec:
            self.n_hits += 1
            return rec
        import fcntl
        lock_path = self.cache_dir / "teacher.lock"
        with lock_path.open("a") as lock:
            # Different prompts may run concurrently in independent Slurm workers.
            fcntl.lockf(lock.fileno(), fcntl.LOCK_EX, 1, int(key[:4], 16), os.SEEK_SET)
            rec = self.cache.get(key)
            if rec:
                self.n_hits += 1
                return rec
            if can_generate is not None and not can_generate():
                return None
            torch = self.torch
            input_ids = torch.tensor([tokens], device=self.model.device)
            started = time.perf_counter()
            with torch.inference_mode():
                outputs = self.model.generate(
                    input_ids=input_ids, attention_mask=torch.ones_like(input_ids),
                    do_sample=False, num_beams=1, max_new_tokens=limit,
                    temperature=None, top_p=None, top_k=None, repetition_penalty=1.0,
                )
            completion_ids = outputs[0, len(tokens):].tolist()
            self.n_calls += 1
            return self.cache.add(key, dict(key=key, task=usage, runtime=self.runtime,
                                          raw=self.tokenizer.decode(completion_ids, skip_special_tokens=True),
                                          prompt_hash=digest(tokens), input_tokens=len(tokens),
                                          completion_tokens=len(completion_ids), seconds=time.perf_counter() - started))

    def generate_batch(self, rows, limit):
        torch = self.torch
        width = max(map(len, rows))
        pad = self.tokenizer.pad_token_id or self.tokenizer.eos_token_id
        ids = torch.tensor([[pad] * (width - len(row)) + row for row in rows], device=self.model.device)
        mask = torch.tensor([[0] * (width - len(row)) + [1] * len(row) for row in rows], device=self.model.device)
        with torch.inference_mode():
            outputs = self.model.generate(input_ids=ids, attention_mask=mask, do_sample=False, num_beams=1,
                                          max_new_tokens=limit, temperature=None, top_p=None, top_k=None,
                                          repetition_penalty=1.0)
        eos = self.model.generation_config.eos_token_id
        eos = {eos} if isinstance(eos, int) else set(eos or [])
        completions = []
        for values in outputs[:, width:].tolist():
            stop = next((i + 1 for i, token in enumerate(values) if token in eos), len(values))
            completions.append(values[:stop])
        return completions

    def call_batch(self, prompts, limit, usage, can_generate):
        outcomes = []
        pending = {}
        for messages in prompts:
            tokens, key = self.serialized(messages, limit, usage)
            batch_key = digest([key, "bf16-greedy-batch", self.batch_size])
            existing = self.cache.get(key) or self.cache.get(batch_key)
            key = batch_key
            outcomes.append((key, existing))
            if existing:
                self.n_hits += 1
            else:
                pending[key] = tokens
        if pending:
            if can_generate and not can_generate():
                raise SynthesisDeferred
            rows = list(pending.values())
            started = time.perf_counter()
            try:
                completions = self.generate_batch(rows, limit)
            except self.torch.OutOfMemoryError:
                self.torch.cuda.empty_cache()
                return [self.call(p, limit, usage=usage, can_generate=can_generate) for p in prompts]
            elapsed = time.perf_counter() - started
            for (key, tokens), ids in zip(pending.items(), completions):
                pending[key] = self.cache.add(key, dict(key=key, task=usage, runtime=self.runtime,
                    raw=self.tokenizer.decode(ids, skip_special_tokens=True), prompt_hash=digest(tokens),
                    input_tokens=len(tokens), completion_tokens=len(ids), seconds=elapsed/len(rows),
                    batch_size=len(rows)))
                self.n_calls += 1
        return [existing or pending[key] for key, existing in outcomes]

    def formatted(self, messages, limit, usage, parse, *, can_generate=None):
        raw = self.call(messages, limit, usage=usage, can_generate=can_generate)
        if raw is None:
            raise SynthesisDeferred
        try:
            return parse(raw["raw"]), [raw["key"]]
        except (TypeError, ValueError, KeyError):
            correction = messages + [
                {"role": "assistant", "content": raw["raw"]},
                {"role": "user", "content": "Reserialize the previous content into the required JSON schema only."},
            ]
            corrected = self.call(correction, limit, usage=f"{usage}/format", can_generate=can_generate)
            if corrected is None:
                raise SynthesisDeferred
            try:
                return parse(corrected["raw"]), [raw["key"], corrected["key"]]
            except (TypeError, ValueError, KeyError):
                return None, [raw["key"], corrected["key"]]


class SourceSynthesis:
    def __init__(self, teacher, method):
        self.teacher = teacher
        self.method = method
        self.store = Records(RUN / "synthesis" / f"{method}.sqlite")
        self.index = Records(RUN / "synthesis" / f"{method}_index.sqlite")
        if method == "lift":
            import spacy
            self.split = spacy.load("en_core_web_sm", disable=("ner", "lemmatizer"))
            self.prompts = native_constants(ROOT / "third_party/lift/lift/synqa/every_sentence.py", LIFT_NAMES)
            self.split_version = {"spaCy": spacy.__version__, "model": self.split.meta["version"]}
        else:
            self.prompts = native_constants(ROOT / "third_party/entigraph/utils/prompt_utils.py", GRAPH_NAMES)
            self.split_version = None
        self.recipe = digest(dict(code="7f36740101a635acfc9a771780a8b8dbb406d1e778203ba6d95d78e572082f58", method=method, prompts=self.prompts,
                                  split=self.split_version, teacher=teacher.runtime))
        self.base_recipe = self.recipe
        self.graph_shard = None

    def key(self, source_hash):
        return digest(dict(source=source_hash, recipe=self.recipe))

    def process(self, source, *, deadline=None):
        source_hash = source["source_hash"]
        if source_hash != sha(source["text"].encode()):
            raise ValueError("Source checksum mismatch")
        reference = self.index.get(source_hash)
        if reference:
            existing = self.store.get(reference["key"])
            if (existing and existing["status"] == "COMPLETE"
                    and (existing.get("base_recipe", existing["recipe"]) == self.base_recipe)):
                return existing
        key = self.key(source_hash)
        payload = self.store.get(key)
        if payload is None:
            if self.method == "lift":
                record = self.lift(source["text"], deadline)
            else:
                record = self.graph(source["text"], source_hash, deadline)
            payload = dict(record, key=key, source_hash=source_hash, recipe=self.recipe, base_recipe=self.base_recipe)
            if payload["status"] != "COMPLETE":
                return payload
            payload = self.store.add(key, payload)
        if not self.index.get(source_hash):
            self.index.add(source_hash, {"key": key, "source_hash": source_hash, "recipe": self.recipe})
        return payload

    def lift(self, source, deadline, *, sentence_shard=None):
        tok = self.teacher.tokenizer

        def can_generate():
            return time.monotonic() < deadline
        sentences = lift_paragraphs(source)
        results = []
        queue = []
        def complete():
            if not queue:
                return
            prompts = [task[2] for task in queue]
            raw = (self.teacher.call_batch(prompts, 2048, "lift/qa", can_generate if deadline is not None else None)
                   if self.teacher.batch_size > 1 else [None] * len(prompts))
            for (paragraph, span, messages), record in zip(queue, raw):
                try:
                    accepted = parse_lift(record["raw"]) if record else None
                except (TypeError, ValueError, KeyError):
                    accepted = None
                if accepted is None:
                    accepted, calls = self.teacher.formatted(
                        messages, 2048, "lift/qa", parse_lift,
                        can_generate=can_generate if deadline is not None else None)
                else:
                    calls = [record["key"]]
                if accepted is None:
                    user = messages[-1]["content"] + (
                        "\nGenerate the QA pairs again using the supplied text. Return only the required "
                        'JSON object with a "qa_list" array. Use valid JSON string escaping and no markdown.'
                    )
                    repair = [*messages[:-1], {"role": "user", "content": user}]
                    accepted, repair_calls = self.teacher.formatted(
                        repair, 2048, "lift/qa/retry", parse_lift,
                        can_generate=can_generate if deadline is not None else None)
                    calls.extend(repair_calls)
                recovered_from = None
                if accepted is None:
                    cached_keys = ([record["key"]] if record else []) + calls
                    for key in dict.fromkeys(cached_keys):
                        candidate = self.teacher.cache.get(key)
                        try:
                            accepted = parse_lift_literal_escapes(candidate["raw"])
                        except (TypeError, ValueError, KeyError):
                            continue
                        calls = list(dict.fromkeys([*calls, key]))
                        recovered_from = key
                        break
                sentence_result = dict(paragraph=paragraph, span=span, call_keys=calls, pairs=accepted or [])
                if recovered_from:
                    sentence_result["recovered_json_escapes_from"] = recovered_from
                results.append(sentence_result)
            queue.clear()
        position = 0
        for paragraph_index, paragraph in enumerate(sentences):
            for sentence in self.split(paragraph).sents:
                text = sentence.text.strip()
                if not text:
                    continue
                slot = position
                position += 1
                if sentence_shard:
                    shard, shards, width = sentence_shard
                    if (slot // width) % shards != shard:
                        continue
                previous = tok.encode(paragraph[:sentence.start_char].strip(), add_special_tokens=False)[-512:]
                preceding = tok.decode(previous, skip_special_tokens=False)
                prompt = self.prompts["DEFAULT_USER_PROMPT"].format(
                    paragraph=f"{preceding} {text}".strip(), sentence=text, num_questions=10,
                )
                system = self.prompts["DEFAULT_TASK_DESCRIPTION"].format(num_questions=10)
                system += self.prompts["DEFAULT_JSON_FORMAT"]
                queue.append((paragraph_index, [sentence.start_char, sentence.end_char],
                              [{"role": "system", "content": system}, {"role": "user", "content": prompt}]))
                if len(queue) >= self.teacher.batch_size:
                    complete()
        complete()
        n = sum(len(r["pairs"]) for r in results)
        complete = bool(results and n and all(item["pairs"] for item in results))
        return dict(status="COMPLETE" if complete else "BLOCKED", pairs=n, sentences=results,
                    missing_sentences=sum(not item["pairs"] for item in results))

    def graph_prompt(self, source, group):
        prompt = f"\n    ### Document Content:\n    {source}\n    ### Entities:\n"
        prompt += "".join(f"    - {item}\n" for item in group)
        system = self.prompts[GRAPH_NAMES[2 if len(group) == 3 else 1]]
        return [{"role": "system", "content": system}, {"role": "user", "content": prompt}]

    def graph(self, source, source_hash, deadline):
        messages = [{"role": "system", "content": self.prompts[GRAPH_NAMES[0]]},
                    {"role": "user", "content": f"\n    ### Document Content:\n    {source}\n    "}]
        parsed, calls = self.teacher.formatted(messages, 4096, "entigraph/entities", parse_graph)
        if not parsed or not parsed["entities"]:
            return dict(status="BLOCKED", call_keys=calls, reason="entities_missing")
        entities = parsed["entities"]
        pairs = list(itertools.combinations(entities, 2))
        triples = heapq.nsmallest(len(pairs), itertools.combinations(entities, 3),
                                  key=lambda group: (seed_hash("entigraph-triplet", source_hash, *group), group))
        groups = pairs + triples
        if not groups:
            groups = [tuple(entities)]
        if self.graph_shard is not None:
            return self.graph_parallel(source, source_hash, parsed, calls, groups, len(pairs), len(triples), deadline)
        records = []
        total_seconds = 0

        def mean_seconds():
            return total_seconds / len(records) if records else 0

        def can_generate():
            return time.monotonic() + max(30, mean_seconds() * 2) <= deadline

        for group in groups:
            output = self.teacher.call(self.graph_prompt(source, group),
                                       1024, usage="entigraph/relation",
                                       can_generate=can_generate if deadline is not None else None)
            if output is None:
                return dict(status="NOT_RUN", reason="measured_graph_cost", call_keys=calls,
                            entity_count=len(entities), relations=len(groups), completed_relations=len(records),
                            measured_relation_seconds=mean_seconds())
            records.append(dict(entities=group, call_key=output["key"],
                                raw=output["raw"], tokens=output["completion_tokens"]))
            total_seconds += output["seconds"]
        complete = all(r["raw"].strip() for r in records)
        return dict(status="COMPLETE" if complete else "BLOCKED", entity_count=len(entities),
                    pair_count=len(pairs), triplet_count=len(triples), call_keys=calls,
                    entities=entities, summary=parsed["summary"], relations=records)

    def graph_parallel(self, source, source_hash, parsed, calls, groups, pairs, triples, deadline):
        shard, shards = self.graph_shard
        width = self.teacher.batch_size
        store = Records(RUN / "synthesis/entigraph_relation_shards.sqlite")
        keys = [digest([self.key(source_hash), shards, index]) for index in range(shards)]
        indices = list(range(shard, len(groups), shards))

        def has_time():
            return deadline is None or time.monotonic() + 120 < deadline

        try:
            if store.get(keys[shard]) is None:
                completed = []
                for start in range(0, len(indices), width):
                    subset = indices[start:start + width]
                    prompts = [self.graph_prompt(source, groups[i]) for i in subset]
                    try:
                        outputs = self.teacher.call_batch(prompts, 1024, "entigraph/relation", has_time)
                    except SynthesisDeferred:
                        break
                    for index, prompt, output in zip(subset, prompts, outputs):
                        if not output or not output["raw"].strip():
                            output = self.teacher.call(prompt, 1024, usage="entigraph/relation", can_generate=has_time)
                        if not output or not output["raw"].strip():
                            break
                        completed.append((index, output["key"]))
                    if len(completed) != start + len(subset):
                        break
                if len(completed) != len(indices):
                    return dict(status="NOT_RUN", reason="graph_shard_in_progress", relations=len(groups),
                                completed_relations=len(completed), shard_relations=len(indices))
                store.add(keys[shard], dict(relations=completed))
            parts = [store.get(key) for key in keys]
        finally:
            store.db.close()
        refs = sorted(item for part in parts if part for item in part["relations"])
        if any(part is None for part in parts):
            return dict(status="NOT_RUN", reason="waiting_for_graph_shards", relations=len(groups),
                        completed_relations=len(refs))
        if [index for index, _ in refs] != list(range(len(groups))):
            raise ValueError("EntiGraph relation shards do not cover the full graph exactly once")
        relations = []
        for index, key in refs:
            output = self.teacher.cache.get(key)
            relations.append(dict(entities=groups[index], call_key=key, raw=output["raw"],
                                  tokens=output["completion_tokens"]))
        return dict(status="COMPLETE", entity_count=len(parsed["entities"]), pair_count=pairs,
                    triplet_count=triples, call_keys=calls, entities=parsed["entities"],
                    summary=parsed["summary"], relations=relations)


def work_items(cohorts):
    seen = set()
    ordered = []
    for cohort in cohorts:
        rows = read_jsonl(RUN / "manifests" / cohort / "writer/sources.jsonl")
        if cohort == "controlled":
            def required(row):
                part = row["source_id"].split("/")
                return int(part[1]) < 2 and (part[0] == "c1" or int(part[2]) < 16)
            rows = list(filter(required, rows))
        elif cohort in ("c2", "c3"):
            rows = [row for row in rows if int(row["source_id"].split("/")[1]) < 2]
            if cohort == "c3":
                parts = {row["source_id"]: row["text"] for row in rows}
                joint = []
                for sid, first in parts.items():
                    if not sid.endswith("/A"):
                        continue
                    text = first + "\n\n" + parts[sid[:-1] + "B"]
                    joint.append(dict(source_id=sid[:-1] + "A+B", text=text, source_hash=sha(text.encode())))
                rows += joint
        elif cohort == "quality":
            manifest = json.loads((RUN / "manifests/quality/manifest.json").read_text())
            rows.sort(key=lambda row: (row["source_id"].split("/")[-1] not in manifest["priority_anchors"],
                                      manifest["anchor_lengths"][row["source_id"].split("/")[-1]]))
        elif cohort in ("qasper", "multifieldqa_en"):
            rows.sort(key=lambda row: row["source_hash"])
        for row in rows:
            if row["source_hash"] not in seen:
                seen.add(row["source_hash"])
                ordered.append(row)
    return ordered


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("method", choices=("lift", "entigraph"))
    parser.add_argument("cohorts", nargs="*")
    parser.add_argument("--inventory", type=Path, help="Frozen, source-only work list")
    parser.add_argument("--shards", type=int, default=1)
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--batch-size", type=int, help="Default to four for frozen LIFT inventories, otherwise one")
    parser.add_argument("--graph-shard", type=int, default=0)
    parser.add_argument("--graph-shards", type=int, default=1)
    parser.add_argument("--check-batch-only", action="store_true")
    parser.add_argument("--cached-runtime-log", type=Path,
                        help="Assemble a complete LIFT corpus from saved teacher calls using the recorded runtime")
    parser.add_argument("--split-sentences", action="store_true",
                        help="Shard one frozen LIFT source by teacher prompt groups. Save calls for later assembly.")
    parser.add_argument("--hours", type=float, default=6)
    args = parser.parse_args()
    if args.batch_size is None:
        args.batch_size = 4 if args.method == "lift" and args.inventory else 1
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")
    if (not 0 <= args.graph_shard < args.graph_shards
            or args.graph_shards > 1 and (args.method != "entigraph" or args.shards != 1)):
        parser.error("Relation sharding requires EntiGraph and one shared source inventory")
    seconds = args.hours * 3600
    end_time = os.getenv("SLURM_JOB_END_TIME")
    if end_time and end_time.isdecimal():
        seconds = min(seconds, int(end_time) - time.time())
    deadline = time.monotonic() + seconds - 90
    if bool(args.inventory) == bool(args.cohorts) or not 0 <= args.shard < args.shards:
        parser.error("Supply cohorts or --inventory and a valid shard")
    items = (read_jsonl(args.inventory) if args.inventory else work_items(args.cohorts))
    if args.cached_runtime_log:
        if args.method != "lift" or not args.inventory or args.split_sentences or args.check_batch_only:
            parser.error("Cached assembly requires a frozen LIFT inventory")
        with args.cached_runtime_log.open() as log:
            runtime = next(json.loads(line)["runtime"] for line in log if line.startswith('{"runtime":'))
        teacher = Teacher.cached(runtime)
        teacher.batch_size = args.batch_size
        worker = SourceSynthesis(teacher, "lift")
        if teacher.batch_size > 1:
            worker.recipe = digest([worker.base_recipe, "bf16-greedy-batch", teacher.batch_size])
        complete = True
        for row in items[args.shard::args.shards]:
            try:
                result = worker.process(row, deadline=0)
            except SynthesisDeferred:
                print(row["source_id"], "waiting for teacher calls", flush=True)
                complete = False
                continue
            print(row["source_id"], result["status"], result["pairs"], flush=True)
            complete &= result["status"] == "COMPLETE"
        if not complete:
            raise SystemExit(1)
        return
    if args.split_sentences:
        if args.method != "lift" or not args.inventory or len(items) != 1 or args.shards < 2:
            parser.error("Sentence sharding requires one frozen LIFT source and multiple shards")
    else:
        items = items[args.shard::args.shards]
    teacher = Teacher()
    print(json.dumps(dict(runtime=teacher.runtime, job_id=os.getenv("SLURM_JOB_ID"), sources=len(items))), flush=True)
    worker = SourceSynthesis(teacher, args.method)
    if args.batch_size > 1 and args.method == "lift":
        if args.method != "lift" or not items:
            raise ValueError("The batched LIFT check requires at least one real source")
        system = (worker.prompts["DEFAULT_TASK_DESCRIPTION"].format(num_questions=10)
                  + worker.prompts["DEFAULT_JSON_FORMAT"])
        inputs = []
        sample = [items[(len(items)-1) * i // (args.batch_size-1)] for i in range(args.batch_size)]
        for doc in sample:
            text = next(iter(worker.split(doc["text"][:4000]).sents)).text.strip()
            user = worker.prompts["DEFAULT_USER_PROMPT"].format(paragraph=text, sentence=text, num_questions=10)
            inputs.append(teacher.serialized([{"role":"system","content":system},
                                              {"role":"user","content":user}], 2048, "lift/qa")[0])
        before = time.perf_counter()
        serial = [teacher.generate_batch([item], 2048)[0] for item in inputs]
        serial_seconds = time.perf_counter() - before
        before = time.perf_counter()
        batched = teacher.generate_batch(inputs, 2048)
        batch_seconds = time.perf_counter() - before
        def valid_lengths(outputs):
            counts = []
            for ids in outputs:
                try:
                    counts.append(len(parse_lift(teacher.tokenizer.decode(ids, skip_special_tokens=True))))
                except (TypeError, ValueError, KeyError):
                    counts.append(0)
            return counts
        serial_counts, batch_counts = valid_lengths(serial), valid_lengths(batched)
        consistent = batch_counts == serial_counts and all(batch_counts)
        print(canonical(dict(teacher_batch_parity=serial == batched, native_serial_pairs=serial_counts,
                             batched_pairs=batch_counts, serial_seconds=serial_seconds,
                             batch_seconds=batch_seconds, enable_batch=bool(consistent))), flush=True)
        if consistent:
            teacher.batch_size = args.batch_size
            worker.recipe = digest([worker.recipe, "bf16-greedy-batch", args.batch_size])
        if args.check_batch_only:
            return
    fixture = "Project Winopa is assigned to station Delona. Its launch date is 2044-11-12."
    record = worker.process(dict(text=fixture, source_hash=sha(fixture.encode())))
    if record["status"] != "COMPLETE":
        raise ValueError("Source-only synthesis fixture failed")
    if args.graph_shards > 1:
        worker.graph_shard = args.graph_shard, args.graph_shards
        teacher.batch_size = args.batch_size
        worker.recipe = digest([worker.base_recipe, "full-graph-bf16-greedy-batch", args.batch_size])
    if args.split_sentences:
        row = items[0]
        if row["source_hash"] != sha(row["text"].encode()):
            raise ValueError("Source checksum mismatch")
        try:
            result = worker.lift(row["text"], deadline,
                                 sentence_shard=(args.shard, args.shards, args.batch_size))
        except SynthesisDeferred:
            print("Sentence shard stopped at its wall time. Teacher calls remain reusable.", flush=True)
        else:
            print(canonical(dict(source_id=row["source_id"], sentence_shard=args.shard,
                                 status=result["status"], pairs=result["pairs"],
                                 missing_sentences=result["missing_sentences"], n_calls=teacher.n_calls)), flush=True)
        return
    for row in items:
        if time.monotonic() >= deadline:
            break
        try:
            record = worker.process(row, deadline=deadline)
            status = record["status"]
            print(json.dumps(dict(source_id=row["source_id"], source_hash=row["source_hash"], status=status,
                                  key=record["key"], n=record.get("pairs", record.get("entity_count")),
                                  reason=record.get("reason"), completed_relations=record.get("completed_relations"),
                                  shard_relations=record.get("shard_relations"),
                                  missing_sentences=record.get("missing_sentences"),
                                  planned_relations=record.get("relations"), n_calls=teacher.n_calls, n_hits=teacher.n_hits)),
                  flush=True)
            if record.get("reason") == "graph_shard_in_progress":
                break
        except SynthesisDeferred:
            print(json.dumps(dict(source_id=row["source_id"], source_hash=row["source_hash"],
                                  status="NOT_RUN", reason="job_time_limit",
                                  n_calls=teacher.n_calls, n_hits=teacher.n_hits)), flush=True)
            break
        except (ValueError, RuntimeError) as exc:
            print(json.dumps(dict(source_id=row["source_id"], source_hash=row["source_hash"],
                                  status="BLOCKED", error_type=type(exc).__name__)), flush=True)


if __name__ == "__main__":
    main()
