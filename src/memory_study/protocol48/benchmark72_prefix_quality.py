"""Measure standard-length KV-prefix-cached ICL on the efficiency evaluation cohort."""
import argparse
import csv
import json
import os
from collections import defaultdict
from statistics import mean

from .benchmark72 import STUDY
from .benchmark72_cost import common_prefix
from .benchmark72_run import StudyReader, group, load
from .report import records, score
from .store import RUN, Records, atomic, digest


CONDITION = "ICL-prefix-cached"
ARMS = ("ICL", "Base+BM25", "GA", "LIFT", "PD", "GA+BM25", "LIFT+BM25", "PD+BM25")
EXPECTED_COHORTS = {"multifieldqa_en": (150, 48.0), "qasper": (199, 28.7)}
COHORT = STUDY / "prefix_cached_icl_cohort.json"


def prepare():
    scores = defaultdict(lambda: defaultdict(dict))
    with (STUDY / "scores.csv").open() as handle:
        for row in csv.DictReader(handle):
            name, condition = row["benchmark"], row["condition"]
            if name in EXPECTED_COHORTS and condition in ARMS and row["metric"] == "F1":
                scores[name][condition][row["question_id"]] = float(row["score"])
    cohorts = {}
    for name, (count, display_f1) in EXPECTED_COHORTS.items():
        arms = scores[name]
        cohort = sorted(set.intersection(*(set(arms[arm]) for arm in ARMS)))
        values = {qid: arms["ICL"][qid] for qid in cohort}
        if len(values) != count or round(100 * mean(values.values()), 1) != display_f1:
            raise ValueError(f"Efficiency cohort failed to reproduce for {name}")
        cohorts[name] = values
    atomic(COHORT, (json.dumps(cohorts, sort_keys=True) + "\n").encode(), immutable=True)


def baseline_records(name, qids):
    results = {}
    for directory in (RUN, STUDY):
        for path in sorted((directory / "observations").glob(f"*base-{name}*.sqlite")):
            prediction = directory / "predictions" / path.name
            if not prediction.is_file():
                continue
            written = records(prediction)
            for row in records(path).values():
                qid = row["question_id"]
                if row["benchmark"] != name or row["condition"] != "ICL" or qid not in qids or row["mc"]:
                    continue
                value = written.get(row["prediction_key"], {})
                if value.get("status") == "COMPLETE" and not value.get("icl_truncated"):
                    results[qid] = value
    missing = qids - results.keys()
    if missing:
        raise ValueError(f"Could not verify {len(missing)} saved full-context prompts for {name}")
    return results


def run(name):
    import torch
    from transformers.cache_utils import DynamicCache

    cohort = json.loads(COHORT.read_text())[name]
    sources, manifest = load(name)
    rows = [row for row in manifest if row["question_id"] in cohort]
    if sorted(row["question_id"] for row in rows) != sorted(cohort):
        raise ValueError("Frozen question IDs do not match the evaluator manifest")
    prior = baseline_records(name, cohort.keys())
    shard = f"b72-base-{name}-prefix-quality"
    reader = StudyReader("base", shard, name).model
    model, tokenizer = reader.model, reader.tok
    predictions = reader.store
    observations = Records(STUDY / "observations" / f"{shard}.sqlite")
    eos = tokenizer.eos_token_id
    job = os.getenv("SLURM_JOB_ID", "interactive")
    gpu = torch.cuda.get_device_name()

    @torch.inference_mode()
    def decode(ids, limit, stored_prefix):
        inputs = torch.tensor([ids], device=model.device)
        # Construct a fresh cache container so query suffixes never mutate the shared source cache.
        cache = DynamicCache.from_legacy_cache(stored_prefix)
        completion = model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                                    past_key_values=cache, do_sample=False, num_beams=1,
                                    max_new_tokens=limit, pad_token_id=eos, use_cache=True)
        return completion[0, len(ids):].tolist()

    evaluated = []
    for source_id, questions in sorted(group(rows, "source_id").items()):
        text = sources[source_id]["text"]
        prepared = []
        for question in questions:
            qid = question["question_id"]
            ids, limit, _ = reader.serialize(question, text)
            if ids is None or digest(ids) != prior[qid]["prompt_hash"]:
                raise ValueError(f"Prompt changed for {qid}")
            expected = score(name, question, prior[qid], False, "ICL")["F1"]
            if abs(cohort[qid] - expected) > 1e-9:
                raise ValueError(f"Saved full-context score changed for {qid}")
            key = digest([CONDITION, name, qid, prior[qid]["prompt_hash"], limit, "document-prefix-v1"])
            item = predictions.get(key)
            prepared.append((question, ids, limit, key, item))
        pending = [item for item in prepared if item[-1] is None]
        if pending:
            blank_ids, _, _ = reader.serialize(dict(questions[0], question=""), text)
            if blank_ids is None:
                raise ValueError(f"Could not serialize document prefix for {source_id}")
            prefix_tokens = common_prefix([item[1] for item in prepared] + [blank_ids])
            if not 0 < prefix_tokens < min(len(item[1]) for item in prepared):
                raise ValueError(f"Missing reusable document prefix for {source_id}")
            prefix_ids = torch.tensor([prepared[0][1][:prefix_tokens]], device=model.device)
            with torch.inference_mode():
                prefix = model.model(input_ids=prefix_ids, use_cache=True).past_key_values
            if isinstance(prefix, DynamicCache):
                prefix = prefix.to_legacy_cache()
        for question, ids, limit, key, item in prepared:
            qid = question["question_id"]
            if item is None:
                cached_tokens = decode(ids, limit, prefix)
                if len(cached_tokens) == 0 or len(cached_tokens) > limit:
                    raise ValueError(f"Unexpected completion length for {qid}")
                same_as_saved = cached_tokens == prior[qid].get("completion_ids")
                # Recover a same-device full-prompt control only for changed answers.
                control = None if same_as_saved else reader._generate([(ids, "")], None, limit)[0]
                item = predictions.add(key, dict(
                    status="COMPLETE", key=key, job=job, gpu=gpu, state=prior[qid]["state"],
                    prompt_hash=prior[qid]["prompt_hash"], prompt_length=len(ids), cached_prefix_tokens=prefix_tokens,
                    completion_ids=cached_tokens, raw=tokenizer.decode(cached_tokens, skip_special_tokens=True),
                    stop="eos" if eos in cached_tokens else "length", same_as_saved=same_as_saved,
                    uncached_control_ids=control,
                    uncached_control_raw=tokenizer.decode(control, skip_special_tokens=True) if control else None))
            link = dict(benchmark=name, question_id=qid, source_id=source_id, condition=CONDITION,
                        mc=False, prediction_key=key, state=item["state"])
            observations.add(digest(link), link)
            matched_control = item["same_as_saved"] or item["completion_ids"] == item["uncached_control_ids"]
            result = score(name, question, item, False, CONDITION)["F1"]
            control_raw = item["uncached_control_raw"] if item["uncached_control_ids"] else item["raw"]
            control_score = score(name, question, {"raw": control_raw}, False, "ICL")["F1"]
            evaluated.append((result, matched_control, control_score))
        if pending:
            del prefix
        if len(evaluated) % 10 < len(questions):
            print(name, len(evaluated), "of", len(cohort), f"cached F1 {100 * mean(x[0] for x in evaluated):.3f}", flush=True)
    print(json.dumps(dict(benchmark=name, n=len(evaluated), f1=100 * mean(x[0] for x in evaluated),
                          full_icl_f1=100 * mean(cohort.values()),
                          full_icl_f1_with_rechecks=100 * mean(x[2] for x in evaluated),
                          token_agreement_after_rechecks=sum(x[1] for x in evaluated))), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", *EXPECTED_COHORTS))
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    else:
        run(args.action)
