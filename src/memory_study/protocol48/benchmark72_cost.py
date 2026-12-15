"""Measure matched repeated-query workloads on released LongBench passages."""
import argparse
import copy
import os
import time
from itertools import cycle

from .benchmark72 import STUDY
from .benchmark72_run import StudyReader, group, load
from .store import Records, digest, read_jsonl


COUNTS = (1, 10, 100, 1000)
DECODE_TOKENS = 32


def choose(name):
    src, rows = load(name)
    grouped = group(rows, "source_id")
    pilot = {row["source_hash"] for row in read_jsonl(STUDY / "manifests/entigraph_sources.jsonl")}
    eligible = [sid for sid, items in grouped.items() if len(items) > 1
                and 4000 <= len(src[sid]["text"]) <= 64000]
    ordered = sorted(eligible, key=lambda sid: (len(src[sid]["text"]), sid))
    if ordered:
        median = len(src[ordered[len(ordered) // 2]]["text"])
        shared = [sid for sid in eligible if src[sid]["source_hash"] in pilot]
        if shared:
            sid = min(shared, key=lambda sid: (abs(len(src[sid]["text"]) - median), sid))
            return src[sid], sorted(grouped[sid], key=lambda row: row["question_id"])
    raise ValueError(f"No eligible released read-cost source for {name}")


def common_prefix(values):
    return next((i for i, pieces in enumerate(zip(*values)) if len(set(pieces)) > 1),
                min(map(len, values)) - 1)


class OnlineBM25:
    def __init__(self, reader, text):
        from .retrieval import Retrieval

        self.engine = Retrieval(reader.tok)
        started = time.perf_counter()
        self.engine.set_source(text)
        self.setup_seconds = time.perf_counter() - started
        # Keep the official document index. Recompute each timed query.
        class Recompute:
            def get(self, _):
                return None

            def add(self, _, row):
                return row
        self.engine.state = Recompute()

    def fetch(self, row):
        result = self.engine.get(row["question"], "BM25")
        if result["status"] != "COMPLETE":
            raise ValueError("Timed BM25 query did not produce a passage")
        return result["supplied"]


def profile(worker, args, doc, rows, name):
    import torch

    from memory_study.writers.ga import move

    model = worker.model.model
    tok = worker.model.tok
    state = worker.state([doc]) if worker.method != "base" else None
    if worker.method != "base" and not state:
        print("Missing saved timing memory", worker.method, doc["source_id"], flush=True)
        return
    kwargs = {"fastlora_weights": move(state["weights"], model.device)} if worker.method == "ga" else {}
    variants = ("prefix-cached ICL", "full ICL", "BM25") if worker.method == "base" else ("memory", "memory + BM25")
    if args.variant:
        if args.variant not in variants:
            raise ValueError(f"Timing condition unavailable for {worker.method}: {args.variant}")
        variants = (args.variant,)
    database = Records(STUDY / ("progress16/timing.sqlite" if args.measure_decoding else "timing.sqlite"))
    retrieval = OnlineBM25(worker.model, doc["text"])
    hardware = dict(device=torch.cuda.get_device_name(), runtime=str(torch.__version__),
                    precision="bfloat16", batch_size=1, fixed_output_tokens=DECODE_TOKENS)
    job = os.getenv("SLURM_JOB_ID", "interactive")

    @torch.inference_mode()
    def query(ids, prefix=0, cache=None):
        ids = torch.tensor([ids], device=model.device)
        attention = torch.ones_like(ids)
        prefill = time.perf_counter()
        first = model(input_ids=ids[:, prefix:], attention_mask=attention, use_cache=True,
                      past_key_values=cache if isinstance(cache, tuple) else copy.deepcopy(cache), **kwargs)
        token = first.logits[:, -1:].argmax(-1)
        past = first.past_key_values
        del first
        torch.cuda.synchronize()
        decode_start = time.perf_counter()
        prefill_elapsed = decode_start - prefill
        generated = [token]
        for _ in range(DECODE_TOKENS - 1):
            attention = torch.cat((attention, torch.ones_like(token)), dim=1)
            out = model(input_ids=token, attention_mask=attention, past_key_values=past, use_cache=True, **kwargs)
            token = out.logits[:, -1:].argmax(-1)
            past = out.past_key_values
            generated.append(token)
        torch.cuda.synchronize()
        decode_elapsed = time.perf_counter() - decode_start
        return torch.cat(generated, dim=1).tolist()[0], prefill_elapsed, decode_elapsed

    for variant in variants:
        retr = "BM25" in variant
        full = variant in ("full ICL", "prefix-cached ICL")
        current = {}
        for row in rows:
            evidence = doc["text"] if full else retrieval.fetch(row) if retr else None
            ids, _, _ = worker.model.serialize(row, evidence)
            if ids is None:
                raise ValueError("A selected timing prompt exceeds the full context")
            current[row["question_id"]] = ids
        prefix, setup, cache = 0, 0.0, None
        if retr:
            setup = retrieval.setup_seconds
        if variant == "prefix-cached ICL":
            shared = common_prefix(list(current.values()))
            reference = [query(ids)[0] for ids in current.values()]
            candidates = {shared, shared * 3 // 4, shared // 2}
            candidates.update(shared - offset for offset in (8, 32, 64, 128, 256))
            # Shorter exact prefixes can still reduce prefill when a long cache
            # changes greedy decoding through numerical differences.
            candidates.update(shared * numerator // 8 for numerator in (1, 2, 3, 5, 7))
            candidates.update((256, 512, 1024))
            for length in sorted((n for n in candidates if 0 < n <= shared), reverse=True):
                cache = None
                ids = torch.tensor([next(iter(current.values()))[:length]], device=model.device)
                torch.cuda.synchronize()
                start = time.perf_counter()
                with torch.inference_mode():
                    cache = model(input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=True).past_key_values
                torch.cuda.synchronize()
                setup = time.perf_counter() - start
                if all(tokens == query(ids, length, cache)[0] for tokens, ids in zip(reference, current.values())):
                    prefix = length
                    print(name, "verified cached prefix", prefix, "shared tokens", shared, flush=True)
                    break
            if not prefix:
                database.add(digest([name, variant, job]), dict(status="BLOCKED", reason="prefix token parity",
                                                                dataset=name, condition=variant, hardware=hardware, job=job))
                print(name, "no parity-safe prefix found", flush=True)
                continue
        for ids in current.values():
            query(ids, prefix, cache)
        started = time.perf_counter()
        per_query = []
        for n, row in zip(range(1, args.count + 1), cycle(rows)):
            entry = time.perf_counter()
            if retr:
                fresh = retrieval.fetch(row)
                ids, _, _ = worker.model.serialize(row, fresh)
            else:
                ids = current[row["question_id"]]
            _, prefill, decode = query(ids, prefix, cache)
            per_query.append((time.perf_counter() - entry, prefill, decode, len(ids)))
            if n in COUNTS:
                seconds = time.perf_counter() - started
                result = dict(status="COMPLETE", condition=variant, method=worker.method, dataset=name,
                              source_id=doc["source_id"], state=state["key"] if state else None, job=job,
                              questions=[r["question_id"] for r in rows], count=n, planned_queries=args.count, setup_seconds=setup,
                              cached_prefix_tokens=prefix,
                              read_seconds=seconds, median_input_tokens=sorted(map(len, current.values()))[len(rows)//2],
                              total_prefill_seconds=sum(x[1] for x in per_query), hardware=hardware)
                if args.measure_decoding:
                    result.update(decode_seconds=sum(x[2] for x in per_query),
                                  total_input_tokens=sum(x[3] for x in per_query),
                                  total_generated_tokens=n * DECODE_TOKENS)
                database.add(digest([name, doc["source_id"], worker.method, variant, n, job]), result)
                print(name, worker.method, variant, n, f"{seconds:.2f}s", flush=True)
    database.db.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("method", choices=("base", "ga", "lift", "pd"))
    cli.add_argument("benchmark", choices=("qasper", "multifieldqa_en"))
    cli.add_argument("--count", choices=COUNTS, type=int, default=1000)
    cli.add_argument("--variant", choices=("prefix-cached ICL", "full ICL", "BM25", "memory", "memory + BM25"))
    cli.add_argument("--measure-decoding", action="store_true",
                     help="Save separate decode time and token counts in the follow-up database")
    args = cli.parse_args()
    doc, rows = choose(args.benchmark)
    worker = StudyReader(args.method, f"b72-cost-{args.method}-{args.benchmark}", args.benchmark)
    profile(worker, args, doc, rows, args.benchmark)
