"""Train only completed, source-only synthesis requests."""
import argparse
import os
import time
from pathlib import Path

from .benchmark72 import STUDY
from .report import records
from .store import RUN, Records


def index(method):
    merged = {}
    for directory in (RUN, STUDY):
        for path in sorted((directory / "writes").glob("*.sqlite")):
            if method not in path.name:
                continue
            for row in records(path).values():
                if (row.get("status") == "COMPLETE" and row.get("method") == method
                        and row.get("source_hashes") and not row.get("fixture")
                        and row.get("path") and Path(row["path"]).is_file()):
                    parent = row.get("parent") if method in ("lift", "pd") else row.get("parent_key")
                    merged[tuple(row["source_hashes"]), parent] = row
    return merged


def request(key):
    index = Records(STUDY / "queue.sqlite")
    value = index.get(key)
    index.db.close()
    if value is None:
        raise ValueError("Unknown frozen training request")
    return value


def adapter_write(method, shard, plan):
    from . import reader

    reader.RUN = STUDY
    if method == "pd":
        from .prompt_distill import PromptDistiller, source_catalog

        trainer = PromptDistiller(reader.Reader(shard))
        sources = source_catalog()
    else:
        from .lift_train import LiftTrainer

        trainer = LiftTrainer(reader.Reader(shard))
    written = index(method)
    for item in plan:
        hashes, parent = tuple(item["source_hashes"]), item["parent"]
        if (hashes, parent) in written:
            continue
        prior = next((r for r in written.values() if r["key"] == parent), None)
        if parent and prior is None:
            raise ValueError(f"Sequential {method} parent is unavailable")
        if method == "pd":
            state = trainer.train_docs([sources[h] for h in hashes], prior)
        else:
            corpora = [trainer.corpus(h) for h in hashes]
            if not all(corpora):
                raise ValueError("Training request published before corpus completion")
            state = trainer.train(corpora, prior)
        written.update(index(method))
        print(method.upper(), "trained", state["key"], len(hashes), flush=True)


def entigraph(plan):
    from .entigraph_train import train

    item, = plan
    hashes, parent = tuple(item["source_hashes"]), item["parent"]
    written = index("entigraph")
    if (hashes, parent) in written:
        return
    previous = next((r for r in written.values() if r["key"] == parent), None)
    if parent and previous is None:
        raise ValueError("Sequential EntiGraph parent is unavailable")
    started = time.perf_counter()
    train(list(hashes), previous["path"] if previous else None)
    if os.environ.get("RANK") == "0":
        state = index("entigraph")[hashes, parent]
        expenses = Records(STUDY / "metrics/native_write_costs.sqlite")
        expenses.add(state["key"], dict(state=state["key"], seconds=time.perf_counter() - started,
                                         training_gpus=4, disk_bytes=state["disk_bytes"]))
        expenses.db.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("key")
    args = cli.parse_args()
    task = request(args.key)
    if task["method"] in ("lift", "pd"):
        method = task["method"]
        shard = "b72-pd-write" if method == "pd" else "b72-lift-write-" + args.key[:12]
        adapter_write(method, shard, task["plan"])
    else:
        entigraph(task["plan"])
