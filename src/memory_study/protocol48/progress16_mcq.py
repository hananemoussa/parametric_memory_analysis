"""Validate constant-choice counterfactual pairs and score the original options as continuations."""
import argparse
import random
from concurrent.futures import ProcessPoolExecutor

from .benchmark72 import STUDY
from .benchmark72_derived import judge_setup
from .benchmark72_run import StudyReader, group, load
from .judge import BOOL, STR
from .progress16_grade import FOLLOWUP
from .score import normalize
from .store import Records, digest


_WORKER = None
TAG = "B16_COUNTERFACTUAL_OPTIONS_V1"


def options(folder):
    sources, rows = load(folder)
    candidates = []
    for pair, group_rows in sorted(group([row for row in rows if row["role"] == "target"], "pair").items()):
        versions = {row["version"]: row for row in group_rows}
        old, new = versions["original"], versions["revised"]
        if old["question"] != new["question"] or old["options"] != new["options"] or old["label"] != new["label"]:
            raise ValueError(f"Original saved pair changed questions or released choices: {pair}")
        original = old["options"][old["label"]]
        revised = new["new_aliases"][0]
        aliases = {normalize(s) for s in old["old_aliases"] + new["new_aliases"] + [original, revised]}
        distractors = [o for o in old["options"] if normalize(o) not in aliases][:2]
        choices = [original, revised, *distractors]
        if len(set(map(normalize, choices))) != 4:
            continue
        random.Random(f"42:{pair}").shuffle(choices)
        candidates.append(dict(pair=pair, choices=choices, documents=[sources[old["source_id"]]["text"],
                     sources[new["source_id"]]["text"]], rows=[old, new],
                     labels=[choices.index(original), choices.index(revised)]))
    return candidates


def verify(item):
    global _WORKER
    from . import judge

    if _WORKER is None:
        _WORKER = judge_setup()
        judge.RUN = FOLLOWUP
        _WORKER.cache.db.close()
        _WORKER.cache = Records(FOLLOWUP / "evaluator_only/gpt6.sqlite")
        judge.TASKS[TAG] = (
            "Read the two versions of the document and answer the same question by choosing from the IDENTICAL answer "
            "strings. Give the exact best choice for each version. Mark unique false if another choice is equally "
            "valid, the answer is missing or only guessed, or the original and revised answers do not genuinely differ.",
            dict(original=STR, revised=STR, unique=BOOL),
        )
    key = digest([TAG, item])
    data = {"question": item["rows"][0]["question"], "choices": item["choices"],
            "rules": {"original_document": item["documents"][0], "revised_document": item["documents"][1]}}
    checked = _WORKER.call(TAG, data)
    if checked["status"] != "COMPLETE":
        return key, None
    verdict = checked["parsed"]
    expected = [item["choices"][idx] for idx in item["labels"]]
    actual = [verdict["original"], verdict["revised"]]
    passed = verdict["unique"] and [normalize(s) for s in expected] == [normalize(s) for s in actual]
    return key, dict(item=item, valid=passed, judge_key=checked["key"])


def prepare(folder, workers):
    values = options(folder)
    db = Records(FOLLOWUP / f"{folder}_options.sqlite")
    pending = [item for item in values if db.get(digest([TAG, item])) is None]
    with ProcessPoolExecutor(workers) as pool:
        for key, result in pool.map(verify, pending):
            if result is not None:
                db.add(key, result)
    result = list(db.rows())
    print(f"{folder}: {sum(row['valid'] for row in result)} validated unique paired options of {len(values)} candidates.", flush=True)


def read(folder, method, shard, shards):
    from .likelihood import Likelihood

    db = Records(FOLLOWUP / f"{folder}_options.sqlite")
    values = sorted((row["item"] for row in db.rows() if row["valid"]), key=lambda item: item["pair"])
    sources, _ = load(folder)
    worker = StudyReader(method, f"b16-{method}-{folder}-mc-{shard}", folder)
    rank = Likelihood(worker.model)
    rank.cache.db.close()
    rank.links.db.close()
    rank.cache = Records(FOLLOWUP / f"{folder}-{method}-{shard}-mc.sqlite")
    rank.links = rank.cache
    for item in values[shard::shards]:
        n = 0
        for row, label, document in zip(item["rows"], item["labels"], item["documents"]):
            state = worker.state([sources[row["source_id"]]]) if method != "base" else None
            if method != "base" and state is None:
                continue
            for mode in ("Base", "ICL") if method == "base" else (worker.name,):
                result = rank.score(row, f'Question: {row["question"]}\n\nAnswer:',
                                    [" " + choice for choice in item["choices"]], label, mode,
                                    state=state, source=document if mode == "ICL" else None,
                                    task="b16-counterfactual-verified-mc")
                n += result["status"] == "COMPLETE"
        print(item["pair"], n, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "read"))
    parser.add_argument("folder", choices=("counterfactual", "counterfactual_extra"))
    parser.add_argument("--method", choices=("base", "ga", "lift", "pd"))
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--shards", type=int, default=1)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.folder, args.workers)
    else:
        read(args.folder, args.method, args.shard, args.shards)
