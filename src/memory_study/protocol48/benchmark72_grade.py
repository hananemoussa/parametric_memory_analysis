"""Grade only the detail responses that require semantic evaluation."""
import argparse
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

from .benchmark72 import STUDY
from .benchmark72_derived import judge_setup
from .benchmark72_queue import READ_END
from .benchmark72_report import outputs
from .store import Records, digest, read_jsonl


_JUDGE = None


def grade(item):
    global _JUDGE
    if _JUDGE is None:
        _JUDGE = judge_setup()
    key, row, link, prediction, text = item
    data = dict(source=text, question=row["question"], response=prediction["raw"],
                reference={"coarse": row["coarse"], "fine": row["fine"]},
                rules={"coarse": row["coarse_rule"], "fine": row["fine_rule"]})
    result, call, _ = _JUDGE.validated("DETAIL_SCORE", data, 0)
    call_keys = [call]
    if result is None or result["verdict"] == "uncertain" or result["ambiguous"]:
        result, call, _ = _JUDGE.validated("DETAIL_SCORE", data, 1)
        call_keys.append(call)
    decided = result is not None and result["verdict"] != "uncertain" and not result["ambiguous"]
    metrics = {"coarse": int(result["coarse"]), "fine": int(result["fine"])} if decided else {}
    return dict(key=key, benchmark="detail", question_id=row["question_id"], condition=link["condition"],
                prediction_key=prediction["key"], status="COMPLETE" if decided else "UNRESOLVED",
                call_keys=call_keys, metrics=metrics)


def run(workers):
    truth = {r["question_id"]: r for r in read_jsonl(STUDY / "manifests/detail/evaluator/queries.jsonl")
             if r["matching"] == "semantic"}
    sources = {r["source_id"]: r["text"] for r in read_jsonl(STUDY / "manifests/detail/writer/sources.jsonl")}
    grades = Records(STUDY / "evaluator_only/detail_grades.sqlite")
    jobs = {}
    for link, pred in outputs():
        ref = truth.get(link["question_id"])
        if ref is None or link["benchmark"] != "detail" or pred["status"] != "COMPLETE":
            continue
        key = digest([link["question_id"], link["condition"], pred["key"], ref["validation_key"]])
        if grades.get(key) is None:
            jobs[key] = (key, ref, link, pred, sources[ref["source_id"]])
    if jobs:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for result in pool.map(grade, jobs.values()):
                grades.add(result["key"], result)
        print("Semantic detail grades recorded", len(jobs), flush=True)
    grades.db.close()
    return len(jobs)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workers", type=int, default=6)
    cli.add_argument("--monitor", action="store_true")
    args = cli.parse_args()
    while datetime.now(READ_END.tzinfo) < READ_END:
        if run(args.workers):
            subprocess.run([sys.executable, "-m", "memory_study.protocol48.benchmark72_report"], check=True)
        if not args.monitor:
            break
        time.sleep(240)
