"""Blind semantic scoring of saved December readouts, with immutable grading provenance."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor

from .benchmark72 import STUDY
from .benchmark72_report import outputs
from .judge import STR
from .report import observed
from .store import RUN, Records, digest, read_jsonl


FOLLOWUP = STUDY / "progress16"
METHODS = {"Base", "ICL", "GA", "LIFT", "PD"}
QA_METHODS = METHODS | {"Base+BM25", "GA+BM25", "LIFT+BM25", "PD+BM25", "ICL-prefix-cached"}
MU_METHODS = METHODS | {"Base+evidence"} | {
    method + suffix for method in ("GA", "LIFT", "PD")
    for suffix in ("-A", "-B", "-mean", "-sum", "-TIES", "-sequential", "+evidence")
}
ANSWERS = {"correct", "incorrect", "uncertain", "invalid_item"}
DETAIL = {"fine", "coarse_only", "incorrect", "uncertain", "invalid_item"}
TAG = "B16_SEMANTIC_QA_V1"
PROMPT = (
    "Judge each record independently. For answer questions, mark correct when the response states the full expected "
    "answer or its semantic equivalent as the answer to the question. Credit complete answers embedded in explanations, "
    "equivalent date and number forms, aliases, and paraphrases. Reject partial answers, incompatible alternatives, "
    "question repetition, accidental overlap and background mentions. An explicit final answer can be correct despite "
    "incidental errors in the explanation. Ignore unrelated factual claims. If the expected answer is unanswerable, "
    "credit a clear abstention grounded in insufficient information. If supplied evidence clearly contradicts EVERY "
    "usable reference or the question cannot express the reference's relation, mark invalid_item. Otherwise preserve "
    "the reference standard and ignore malformed aliases that do not answer the question. When rubrics are provided, "
    "grade the same answer using fine, coarse_only, or incorrect. A fine answer must satisfy BOTH rubrics. Use uncertain "
    "only when the candidate is genuinely ambiguous. Return one result for each supplied ID."
)
ITEM = {"type": "object", "additionalProperties": False, "required": ["id", "label"],
        "properties": {"id": STR, "label": {"type": "string", "enum": sorted(ANSWERS | DETAIL)}}}


def selected(benchmark, condition):
    if benchmark in ("qasper", "multifieldqa_en"):
        return condition in QA_METHODS
    if benchmark == "musique":
        return condition in MU_METHODS
    if benchmark in ("detail", "counterfactual"):
        return condition in METHODS
    if benchmark == "qasper_composition":
        return condition in METHODS | {"ICL-immediate"} or any(
            condition.startswith(f"{m}-") for m in ("GA", "LIFT", "PD")
        )
    return False


def truth_rows():
    names = ("qasper", "multifieldqa_en", "musique", "musique_extra", "detail", "counterfactual",
             "counterfactual_extra", "qasper_composition", "qasper_composition_extra", "qasper_composition_matched")
    return {(row["benchmark"], row["question_id"]): row
            for name in names
            if (path := STUDY / "manifests" / name / "evaluator/queries.jsonl").is_file()
            for row in read_jsonl(path)}


def reusable_longbench(truth):
    allowed = set()
    for dataset in ("qasper", "multifieldqa_en"):
        folder = f"manifests/{dataset}"
        before = {r["source_id"]: r["source_hash"] for r in read_jsonl(RUN / folder / "writer/sources.jsonl")}
        after = {r["source_id"]: r["source_hash"] for r in read_jsonl(STUDY / folder / "writer/sources.jsonl")}
        for row in read_jsonl(RUN / folder / "evaluator/queries.jsonl"):
            key, sid = (dataset, row["question_id"]), row["source_id"]
            if row == truth.get(key) and sid in before and before[sid] == after.get(sid):
                allowed.add(key)
    return allowed


def saved_answers(truth):
    reusable = reusable_longbench(truth)
    use = {"Base", "ICL", "GA", "LIFT", "Base+BM25", "GA+BM25"}
    result = {
        key[:3]: (link, pred)
        for key, (pred, link) in observed().items()
        if key[:2] in reusable and not key[3] and not pred.get("icl_truncated") and key[2] in use
    }
    for link, pred in outputs():
        key = link["benchmark"], link["question_id"], link["condition"]
        if not link["mc"] and key[:2] in truth and selected(key[0], key[2]):
            result[key] = link, pred
    return {key: (link, pred) for key, (link, pred) in result.items()
            if pred["status"] == "COMPLETE" and not pred.get("icl_truncated")}


def payload(row, raw, stale=False):
    data = {"question": row["question"], "references": row["old_aliases"] if stale else row["answers"],
            "candidate": raw}
    if row["benchmark"] == "detail":
        data["rubrics"] = {"coarse": row["coarse_rule"], "fine": row["fine_rule"],
                           "coarse_aliases": row["coarse_aliases"], "fine_aliases": row["fine_aliases"]}
    if row["benchmark"] == "musique":
        data["evidence"] = row["evidence"]
    return data


def grade_id(data):
    return digest([TAG, data])


_WORKER = None


def batch(task):
    global _WORKER
    from . import judge

    if _WORKER is None:
        judge.RUN = FOLLOWUP
        judge.TASKS[TAG] = PROMPT, {"judgments": {"type": "array", "items": ITEM}}
        _WORKER = judge.Judge()
    items, mode = task
    data = {"response": [dict(id=key[:18], **item) for key, item in items]}
    result = _WORKER.call(TAG, data, mode)
    if result["status"] != "COMPLETE":
        return [], result.get("reason", result.get("status")), result.get("status_code")
    returned = result["parsed"]["judgments"]
    labels = {value["id"]: value["label"] for value in returned}
    if len(labels) != len(items) or len(returned) != len(items) or set(labels) != {key[:18] for key, _ in items}:
        return [], "incorrect returned identifiers", None
    rows = []
    for key, item in items:
        label = labels[key[:18]]
        if label not in (DETAIL if "rubrics" in item else ANSWERS):
            return [], "incorrect label type", None
        rows.append(dict(key=key, label=label, judge_key=result["key"], model=result["model"], mode=mode))
    return rows, None, None


ITEM_TAG = "B16_MUSIQUE_ITEM_VALIDITY_V1"
ITEM_PROMPT = (
    "Verify each benchmark item independently, without a model answer. A valid item asks a clear question, "
    "and at least one reference is a complete answer supported by the supplied evidence. A distractor or "
    "inexact reference alias does not invalidate an otherwise supported item. Mark invalid_item if the question "
    "asks a materially different relation, presupposes a false premise essential to the answer, or if none of "
    "the references answer the question from the evidence. Mark uncertain for a genuinely unresolved ambiguity. "
    "Use correct for a valid item. Match every ID exactly."
)


def item_fields(row):
    return {k:row[k] for k in ("question","answers","evidence")}


def item_batch(items):
    from . import judge

    judge.RUN = FOLLOWUP
    judge.TASKS[ITEM_TAG] = ITEM_PROMPT, {"judgments": {"type": "array", "items": ITEM}}
    model = judge.Judge()
    batch_input = {"response": [dict(id=key[:18], question=row["question"],
                                     references=row["answers"], evidence=row["evidence"]) for key,row in items]}
    try:
        result = model.call(ITEM_TAG,batch_input)
    finally:
        model.cache.db.close()
    if result["status"] != "COMPLETE":
        raise RuntimeError("MuSiQue item-validity request did not complete")
    labels = {row["id"]:row["label"] for row in result["parsed"]["judgments"]}
    if (len(result["parsed"]["judgments"]) != len(items) or labels.keys() != {key[:18] for key,_ in items}
            or any(label not in ("correct","invalid_item","uncertain") for label in labels.values())):
        raise ValueError("Unexpected MuSiQue validity labels")
    return [dict(key=key,label=labels[key[:18]],judge_key=result["key"]) for key,_ in items]


def validate_musique_items(workers, batch_size):
    rows = [item_fields(row) for (dataset,_),row in truth_rows().items() if dataset == "musique"]
    required = {digest([ITEM_TAG,row]):row for row in rows}
    database = Records(FOLLOWUP / "musique_item_validity.sqlite")
    try:
        pending = [(key,row) for key,row in sorted(required.items()) if database.get(key) is None]
        batches = [pending[i:i+batch_size] for i in range(0,len(pending),batch_size)]
        with ProcessPoolExecutor(workers) as pool:
            for number,grades in enumerate(pool.map(item_batch,batches),1):
                for grade in grades:
                    database.add(grade["key"],grade)
                if number % 10 == 0 or number == len(batches):
                    print(f"MuSiQue item validity {number}/{len(batches)} batches",flush=True)
        print(f"Validated {len(required)} distinct question/reference/evidence records.",flush=True)
    finally:
        database.db.close()


CALIBRATION = [
    ("correct", dict(question="Who received the award?", references=["Lina Cruz"],
                     candidate="The committee gave the award to Lina Cruz after a brief vote.")),
    ("incorrect", dict(question="Who received the award?", references=["Lina Cruz"],
                       candidate="Lina Cruz presented the award to Iris Bell.")),
    ("incorrect", dict(question="What percentage was retained?", references=["25%"],
                       candidate="What percentage was retained? The reference may have been 25%, but the result is 80%.")),
    ("correct", dict(question="When was the permit issued?", references=["10 June 1819"],
                     candidate="It was issued on June 10, 1819.")),
    ("incorrect", dict(question="Name both layers.", references=["layer A and layer B"], candidate="Layer B.")),
    ("correct", dict(question="What was the calibration error?", references=["unanswerable"],
                     candidate="The report does not give the calibration error.")),
    ("incorrect", dict(question="How many participants finished?", references=["32"],
                       candidate="There were 32 recruited and 19 finished.")),
    ("coarse_only", dict(question="What is the complete date?", references=["4 May 2020"],
                         rubrics={"coarse": "identify 2020", "fine": "give May 4, 2020"}, candidate="May 9, 2020.")),
    ("fine", dict(question="What is the complete date?", references=["4 May 2020"],
                  rubrics={"coarse": "identify 2020", "fine": "give May 4, 2020"}, candidate="May 4, 2020.")),
    ("invalid_item", dict(question="Who was the father's father?", references=["the only son"],
                          evidence="Leo's father is Ian. Ian's only son is Leo.", candidate="The text does not say.")),
]


def calibrate():
    items = [(grade_id(data), data) for _, data in CALIBRATION]
    scores, error, code = batch((items, 0))
    if error:
        raise RuntimeError(f"Judge calibration unavailable: {error} {code or ''}")
    matched = sum(actual["label"] == expected for actual, (expected, _) in zip(scores, CALIBRATION))
    print(f"Judge calibration {matched}/{len(CALIBRATION)}", flush=True)
    if matched != len(CALIBRATION):
        print("Calibration expected/actual", [(e, x["label"]) for x, (e, _) in zip(scores, CALIBRATION)], flush=True)
    return matched


def run(families, workers, batch_size, *, question_prefix=None):
    global _WORKER
    calibration = calibrate()
    if calibration < len(CALIBRATION) - 1:
        raise ValueError("Judge failed the answer, incidental-overlap, or nested-detail fixtures")
    truth = truth_rows()
    saved = saved_answers(truth)
    required = {}
    for (bench, qid, _), (_, answer) in saved.items():
        if bench not in families or (question_prefix is not None and not qid.startswith(question_prefix)):
            continue
        ref = truth[bench, qid]
        for stale in (False, True) if bench == "counterfactual" and ref["role"] == "target" and ref["version"] == "revised" else (False,):
            item = payload(ref, answer["raw"], stale)
            required[grade_id(item)] = item
    out = Records(FOLLOWUP / "semantic.sqlite")
    pending = [(key, required[key]) for key in sorted(required) if out.get(key) is None]
    print(f"{len(required)} distinct candidate judgments, {len(pending)} pending", flush=True)
    failures = []
    _WORKER = None
    with ProcessPoolExecutor(workers) as pool:
        for size in (batch_size, max(2, batch_size // 2)):
            tasks = [pending[i:i+size] for i in range(0, len(pending), size)]
            pending = []
            for index, (grades, error, code) in enumerate(pool.map(batch, ((task, 0) for task in tasks)), 1):
                if error:
                    pending.extend(tasks[index-1])
                    failures.append((error, code))
                    if index <= 4 or index % 25 == 0:
                        print(f"Batch unavailable: {error} {code or ''}", flush=True)
                    if len(failures) >= 5 and all(event == failures[-1] for event in failures[-5:]) and code in (401, 403, 404):
                        raise RuntimeError(f"Judge access failed: {error} {code}")
                for result in grades:
                    out.add(result["key"], result)
                if index % 10 == 0 or index == len(tasks):
                    print(f"Batch {index}/{len(tasks)}, batch size {size}, {len(pending)} awaiting retry", flush=True)
            if not pending:
                break
    print(f"{len(required)-len(pending)}/{len(required)} judgments available.", flush=True)
    out.db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("families", nargs="*")
    parser.add_argument("--validate-musique-items", action="store_true")
    parser.add_argument("--question-prefix", help="Only grade saved questions with this identifier prefix")
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=10)
    args = parser.parse_args()
    if args.validate_musique_items:
        validate_musique_items(args.workers,args.batch_size)
    elif args.families:
        run(args.families, args.workers, args.batch_size, question_prefix=args.question_prefix)
    elif calibrate() < len(CALIBRATION) - 1:
        raise SystemExit(1)
