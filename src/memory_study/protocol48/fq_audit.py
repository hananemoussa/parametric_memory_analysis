"""Audit the preselected paired FictionalQA items before recognition reads."""
import argparse

from .judge import Judge
from .store import RUN, Records, canonical, digest, read_jsonl


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    folder = RUN / "manifests/fictionalqa"
    selected = [row for row in read_jsonl(folder / "evaluator/queries.jsonl") if row["audit"]][:args.limit]
    sources = {row["source_id"]: row["text"] for row in read_jsonl(folder / "writer/sources.jsonl")}
    judge = Judge()
    output = Records(RUN / "evaluator_only/fq_item_audit.sqlite")
    fixture = dict(source="The station name is Delona.", question="What is the station name?",
                   reference=["Delona"], choices=["Delona","West","Central","East"])
    for gold, expected in (("Delona", True), ("West", False)):
        row = judge.adjudicate("FQ_ITEM_AUDIT", dict(fixture, gold=gold))
        if row["status"] != "COMPLETE" or row["conservative"] != expected:
            raise RuntimeError("FQ GPT-6 correct/incorrect fixture disagreed")
    print("FQ GPT-6 audit fixtures passed", flush=True)
    for row in selected:
        key = digest({"question": row, "judge": judge.version})
        if output.get(key):
            continue
        data = dict(source=sources[row["source_id"]], question=row["question"], reference=row["answers"],
                    choices=row["options"], gold=row["options"][row["label"]])
        evaluated = judge.adjudicate("FQ_ITEM_AUDIT", data)
        output.add(key, dict(evaluated, question_id=row["question_id"]))
        print(canonical(dict(question_id=row["question_id"], status=evaluated["status"],
                             passed=evaluated["conservative"])), flush=True)


if __name__ == "__main__":
    main()
