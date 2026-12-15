"""Bounded forward-only old/new preference comparisons."""
import argparse
from collections import defaultdict

from .composition import merge_ga
from .likelihood import Likelihood
from .reader import Reader
from .store import RUN, Records, read_jsonl


def run(method, study):
    folder = RUN / "manifests" / ("controlled" if study == "c1" else "c2")
    sources = {row["source_id"]: row["text"] for row in read_jsonl(folder / "writer/sources.jsonl")}
    records = [row for row in read_jsonl(folder / "evaluator/queries.jsonl")
               if row["benchmark"] == study and row["world"] < 2]
    reader = Reader(f"d1-{method}-{study}", ga=method == "ga")
    engine = Likelihood(reader)

    if method == "lift":
        from .lift_train import LiftTrainer

        trainer = LiftTrainer(reader)
        shard = "lift-first-wave" if study == "c1" else "lift-c2"
        observations = Records(RUN / "observations" / f"{shard}.sqlite")
        writes = Records(RUN / "writes" / f"{shard}.sqlite")
        try:
            observed_states = {(link["question_id"], link["condition"]): link["state"]
                               for link in observations.rows() if not link["mc"]}
            checkpoints = {record["key"]: record for record in writes.rows()
                           if record.get("path") and record["status"] == "COMPLETE"}
        finally:
            observations.db.close()
            writes.db.close()

        def score_lift(row, candidates, conditions):
            for condition in conditions:
                key = observed_states.get((row["question_id"], condition))
                if key in checkpoints:
                    engine.score(row, row["question"], candidates, 1, condition,
                                 state=trainer.load(checkpoints[key]), task="D1")

    groups = defaultdict(dict)
    if study == "c1":
        for row in records:
            target = (row["index"], row["field"])
            if row["wording"] != 0 or target not in ((0,"location"),(1,"date")):
                continue
            editor = "location_edit" if target[0] == 0 else "year_edit"
            if row["variant"] in ("original", editor):
                groups[row["world"],row["episode"],editor][row["variant"]] = row
        for (_,_,editor), group in sorted(groups.items()):
            original, edited = group["original"], group[editor]
            candidates = [original["answers"][0], edited["answers"][0]]
            for row in (original, edited):
                source = sources[row["source_id"]]
                if method == "base":
                    engine.score(row, row["question"], candidates, 1, "Base", task="D1")
                    engine.score(row, row["question"], candidates, 1, "ICL", source=source, task="D1")
                elif method == "lift":
                    score_lift(row, candidates, ("LIFT", "LIFT-mismatch"))
                else:
                    engine.score(row, row["question"], candidates, 1, "GA",
                                 state=reader.write(source), task="D1")
    else:
        for row in records:
            if row["variant"] == "conflict" and row["arrival"] == 2 and row["index"] == 0:
                groups[row["world"],row["episode"]][row["direction"]] = row
        for episodes in groups.values():
            candidates = [episodes[key]["answers"][0] for key in ("BA","AB")]
            for direction, row in episodes.items():
                left, right = [sources[sid] for sid in row["parts"]]
                evidence = "\n\n".join((left,right))
                if method == "base":
                    engine.score(row, row["question"], candidates, 1, "Base", task="D1")
                    engine.score(row, row["question"], candidates, 1, "ICL", source=evidence, task="D1")
                    continue
                if method == "lift":
                    score_lift(row, candidates, ("LIFT-sequential", "LIFT-pooled",
                                                  "LIFT-standalone-first", "LIFT-standalone-last"))
                    continue
                a, b = [reader.write(text) for text in (left,right)]
                states = {"GA-current":reader.write(right,a),
                          "GA-frozen":reader.write(right,a,frozen=True),
                          "GA-standalone-first":a,"GA-standalone-last":b,
                          "GA-joint-text":reader.write(evidence)}
                for condition, state in states.items():
                    engine.score(row,row["question"],candidates,1,condition,state=state,task="D1")
                for rule in ("sum","mean","TIES"):
                    with merge_ga(reader,[a,b],rule) as state:
                        engine.score(row,row["question"],candidates,1,f"GA-{rule}",state=state,task="D1")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("method", choices=("base","ga","lift"))
    parser.add_argument("study", choices=("c1","c2"))
    args=parser.parse_args()
    run(args.method,args.study)
