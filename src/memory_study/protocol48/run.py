"""Resume a frozen cohort or produce an incremental report."""
import argparse
import json
import os
from collections import defaultdict
from functools import lru_cache

from .store import RUN, Records, canonical, read_jsonl, sha


@lru_cache(maxsize=1)
def quality_metadata():
    result = {}
    for source in read_jsonl(RUN / "manifests/quality/writer/sources.jsonl"):
        title, author, _ = source["text"].split("\n", 2)
        result[source["source_id"]] = dict(title=title, author=author,
                                           prompt_protocol="quality-v1.0.1-title-author")
    return result


def jobs(rows, condition, evidence=None):
    result = []
    for row in rows:
        if row["benchmark"] == "quality":
            row = dict(row, **quality_metadata()[row["source_id"]])
            formats = (True,)
        else:
            formats = (False, True) if row.get("options") else (False,)
        result.extend((row, condition, evidence, mc) for mc in formats)
    return result


def read_natural(reader, rows, sources, method):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["source_id"]].append(row)
    if method == "base":
        suffix = "-neutral" if rows and rows[0].get("neutral_audit") else ""
        reader.read(jobs(rows, "Base"+suffix))
        pending = [job for sid, group in grouped.items() for job in jobs(group, "ICL"+suffix, sources[sid])]
        for start in range(0, len(pending), 24):
            reader.read(pending[start:start + 24])
    else:
        for sid, group in grouped.items():
            state = reader.write(sources[sid])
            suffix = "-neutral" if group[0].get("neutral_audit") else ""
            reader.read(jobs(group, "GA"+suffix), state)


def read_c1(reader, rows, sources, method):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["source_id"]].append(row)
    if method == "base":
        reader.read(jobs(rows, "Base"))
        pending = [job for sid, group in grouped.items() for job in jobs(group, "ICL", sources[sid])]
        reader.read(pending)
        return
    cache = {}
    for sid, group in sorted(grouped.items()):
        if sid not in cache:
            cache[sid] = reader.write(sources[sid])
        reader.read(jobs(group, "GA"), cache[sid])
        wrong = group[0]["mismatch"]
        if wrong not in cache:
            cache[wrong] = reader.write(sources[wrong])
        reader.read(jobs(group, "GA-mismatch"), cache[wrong])
        # During counterfactual runs, keep only this iteration's state in RAM.
        cache.clear()


def load_entigraph_checkpoint(reader, state):
    from pathlib import Path

    import torch

    checkpoint = Path(state["path"])
    if state["serialized_dtype"] != "float32" or checkpoint.stat().st_size != state["disk_bytes"]:
        raise ValueError("EntiGraph checkpoint differs from its write record")
    weights = torch.load(checkpoint, map_location="cpu", weights_only=True, mmap=True)
    if any(value.is_floating_point() and value.dtype != torch.float32 for value in weights.values()):
        raise ValueError("EntiGraph checkpoint lost FP32 precision")
    reader.model.load_state_dict(weights, strict=True)
    return {"key": state["key"]}


def read_entigraph_c2(reader, rows, sources, source_id, parent_source_id=None):
    source_hash = sha(sources[source_id].encode("utf-8"))
    writes = Records(RUN / "writes/entigraph.sqlite")
    try:
        records = [record for record in writes.rows() if record["status"] == "COMPLETE"]
    finally:
        writes.db.close()

    parent_key = None
    if parent_source_id is not None:
        parent_hash = sha(sources[parent_source_id].encode("utf-8"))
        parents = [record["key"] for record in records if record["source_hashes"] == [parent_hash]
                   and record.get("parent_sha256", "unknown") is None]
        if len(parents) != 1:
            raise ValueError(f"Expected one completed EntiGraph parent for {parent_source_id}")
        parent_key = parents[0]
    candidates = [record for record in records if record["source_hashes"] == [source_hash]]
    if parent_key is None:
        candidates = [record for record in candidates if record.get("parent_sha256", "unknown") is None]
    else:
        candidates = [record for record in candidates if record.get("parent_key") == parent_key]
    if len(candidates) != 1:
        raise ValueError(f"Expected one completed EntiGraph state for {source_id} with parent {parent_source_id}")
    state = candidates[0]
    active = load_entigraph_checkpoint(reader, state)

    groups = defaultdict(list)
    for row in rows:
        parts = row["parts"]
        if parent_source_id is not None:
            if row["arrival"] == 2 and parts == [parent_source_id, source_id]:
                groups["EntiGraph-sequential"].append(row)
        elif row["arrival"] == 1 and parts[0] == source_id:
            groups["EntiGraph-sequential"].append(row)
        elif row["arrival"] == 2:
            if parts[0] == source_id:
                groups["EntiGraph-standalone-first"].append(row)
            if parts[1] == source_id:
                groups["EntiGraph-standalone-last"].append(row)
    if not groups:
        raise ValueError(f"No frozen C2 readouts for {source_id}")
    for condition, group in groups.items():
        reader.read(jobs(group, condition), active)


def read_entigraph_c3(reader, rows, sources, episode):
    selected = [row for row in rows if row["episode"] == episode]
    if not selected:
        raise ValueError(f"No frozen questions for C3 episode {episode}")
    a, b = selected[0]["parts"]
    if any(row["parts"] != [a, b] for row in selected):
        raise ValueError("C3 episode spans more than one source pair")
    left, right = (sha(sources[source].encode("utf-8")) for source in (a, b))
    writes = Records(RUN / "writes/entigraph.sqlite")
    try:
        states = [row for row in writes.rows() if row["status"] == "COMPLETE"
                  and row.get("parent_sha256", "unknown") is None]
    finally:
        writes.db.close()
    for name, hashes in (("A", [left]), ("B", [right]), ("pooled", [left, right])):
        candidates = [row for row in states if row["source_hashes"] == hashes]
        if len(candidates) != 1:
            raise ValueError(f"Expected one verified EntiGraph C3 checkpoint for {name}")
        active = load_entigraph_checkpoint(reader, candidates[0])
        condition = f"EntiGraph-{name}"
        reader.read(jobs(selected, condition), active)
        if name == "pooled":
            evidence = sources[a] + "\n\n" + sources[b]
            reader.read(jobs(selected, condition + "+A+B", evidence), active)


def read_lift_preservation(reader, rows, anchor_id):
    from pathlib import Path

    from .lift_train import LiftTrainer

    anchors = read_jsonl(RUN / "manifests/quality/writer/sources.jsonl")
    anchor, = [row for row in anchors if row["source_id"] == f"quality/{anchor_id}"]
    source_hash = anchor["source_hash"]
    trainer = LiftTrainer(reader)
    corpus = trainer.corpus(source_hash)
    if not corpus:
        raise ValueError(f"Missing LIFT corpus for preservation anchor {anchor_id}")
    writes = Records(RUN / "writes/lift-first-wave.sqlite")
    try:
        matches = [record for record in writes.rows() if record["status"] == "COMPLETE"
                   and record.get("source_hashes") == [source_hash]
                   and record.get("syntheses") == [corpus["key"]]
                   and not record.get("fixture") and record.get("parent") is None
                   and record.get("rank") == trainer.rank]
    finally:
        writes.db.close()
    if len(matches) != 1:
        raise ValueError(f"Expected one verified LIFT checkpoint for preservation anchor {anchor_id}")
    record = matches[0]
    if Path(record["path"]).stat().st_size != record["disk_bytes"]:
        raise ValueError("LIFT checkpoint differs from its write record")
    state = trainer.load(record)
    for start in range(0, len(rows), 64):
        reader.read(jobs(rows[start:start + 64], f"LIFT@{anchor_id}"), state)


def read_c4(reader, rows, sources, method):
    from .composition import merge_ga
    groups = defaultdict(list)
    for row in rows:
        groups[(row["world"], row["block"])].append(row)
    for world in sorted({world for world, _ in groups}):
        member_ids = [groups[(world, block)][0]["source_id"] for block in range(16)]
        by_block = [groups[(world, block)] for block in range(16)]
        selected = [row for group in by_block for row in group]
        if method == "base":
            reader.read(jobs(selected, "Base"))
            reader.read([job for row in selected for job in jobs([row], "record-oracle", row["evidence"])])
            for n in (1, 4, 16):
                text = "\n\n".join(sources[sid] for sid in member_ids[:n])
                cohort = [row for group in by_block[:n] for row in group]
                reader.read(jobs(cohort, f"ICL@{8*n}", text))
            for n in (1, 4, 16):
                for i in range(n):
                    support = [row for row in by_block[i] if row["index"] % 8 == 0 and row["wording"] == 0]
                    reader.read([(row, f"Base-block@{8*n}", sources[member_ids[i]], False) for row in support])
            continue
        current = frozen = None
        isolates = []
        for n, (sid, group) in enumerate(zip(member_ids, by_block), start=1):
            current = reader.write(sources[sid], current)
            frozen = reader.write(sources[sid], frozen, frozen=True)
            standalone = current if n == 1 else reader.write(sources[sid])
            isolates.append(standalone)
            reader.read(jobs(group, "GA-standalone"), standalone)
            cohort = [row for seen in by_block[:n] for row in seen]
            reader.read(jobs(cohort, f"GA-current@{8*n}"), current)
            reader.read(jobs(cohort, f"GA-frozen@{8*n}"), frozen)
            if n in (1, 2, 4, 8, 16):
                for rule in ("sum", "mean", "TIES"):
                    with merge_ga(reader, isolates, rule) as state:
                        reader.read(jobs(cohort, f"GA-{rule}@{8*n}"), state)
            if n in (1, 4, 16):
                for i in range(n):
                    support = [row for row in by_block[i] if row["index"] % 8 == 0 and row["wording"] == 0]
                    reader.read([(row, f"GA-block@{8*n}", sources[member_ids[i]], False) for row in support], current)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    read = sub.add_parser("read")
    read.add_argument("method", choices=("base", "ga", "entigraph", "lift"))
    read.add_argument("cohort", choices=("quality", "multifieldqa_en", "qasper", "fictionalqa", "c1", "c2", "c3", "c4", "preservation"))
    read.add_argument("--priority-only", action="store_true")
    read.add_argument("--retrieval", action="store_true")
    read.add_argument("--with-retrieval", action="store_true")
    read.add_argument("--neutral-only", action="store_true")
    read.add_argument("--benchmark", choices=("mmlu_pro", "platinum", "ifeval"))
    read.add_argument("--anchor", help="Resume one QuALITY anchor in its existing preservation shard")
    read.add_argument("--world", type=int, choices=(0, 1))
    read.add_argument("--source-id", help="EntiGraph C2 source written in the current checkpoint")
    read.add_argument("--parent-source-id", help="First C2 source of a sequential EntiGraph checkpoint")
    read.add_argument("--episode", type=int, choices=range(4), help="EntiGraph C3 episode in the selected world")
    sub.add_parser("report")
    args = parser.parse_args()
    if args.action == "report":
        from .report import report
        report()
        return
    if args.method == "entigraph":
        if args.cohort == "c2":
            if not args.source_id or args.episode is not None:
                parser.error("EntiGraph C2 readouts require --source-id")
            if args.parent_source_id == args.source_id:
                parser.error("Sequential C2 readouts require distinct source IDs")
        elif args.cohort == "c3":
            if args.world is None or args.episode is None or args.source_id or args.parent_source_id:
                parser.error("EntiGraph C3 readouts require --world and --episode")
        else:
            parser.error("EntiGraph readouts support c2 and c3")
        if args.retrieval or args.with_retrieval or args.neutral_only or args.priority_only or args.benchmark:
            parser.error("EntiGraph readouts use the frozen controlled prompts")
    elif args.source_id or args.parent_source_id or args.episode is not None:
        parser.error("Source and episode selection require an EntiGraph readout")
    if args.method == "lift":
        if args.cohort != "preservation" or not args.anchor or not args.benchmark:
            parser.error("LIFT preservation requires --anchor and --benchmark")
        if args.retrieval or args.with_retrieval or args.neutral_only or args.priority_only or args.world is not None:
            parser.error("LIFT preservation uses the frozen memory-only prompts")
    if args.anchor is not None:
        if args.cohort != "preservation" or args.benchmark is None:
            parser.error("--anchor requires preservation and --benchmark")
        anchors = read_jsonl(RUN / "manifests/quality/writer/sources.jsonl")
        if args.anchor not in {row["source_id"].rsplit("/", 1)[-1] for row in anchors}:
            parser.error(f"Unknown preservation anchor {args.anchor}")
    from .reader import Reader
    cohort = "controlled" if args.cohort in ("c1", "c4") else args.cohort
    directory = RUN / "manifests" / cohort
    manifest = json.loads((directory / "manifest.json").read_text())
    sources = {row["source_id"]: row["text"] for row in read_jsonl(directory / "writer/sources.jsonl")}
    rows = read_jsonl(directory / "evaluator/queries.jsonl")
    if cohort == "controlled":
        worlds = (args.world,) if args.world is not None else (0, 1)
        rows = [row for row in rows if row["benchmark"] == args.cohort and row["world"] in worlds
                and (args.cohort != "c4" or row["block"] < 16)]
    if args.cohort in ("c2", "c3"):
        worlds = (args.world,) if args.world is not None else (0, 1)
        rows = [row for row in rows if row["world"] in worlds]
    if args.benchmark:
        if args.cohort != "preservation":
            parser.error("--benchmark applies to preservation")
        rows = [row for row in rows if row["benchmark"] == args.benchmark]
    if args.priority_only:
        if args.cohort != "quality":
            parser.error("--priority-only applies to QuALITY")
        rows = [row for row in rows if row["source_id"].split("/")[-1] in manifest["priority_anchors"]]
    if args.neutral_only:
        if args.cohort not in ("qasper","multifieldqa_en"):
            parser.error("--neutral-only applies to the LongBench language audit")
        rows = [row for row in rows if row.get("audit")]
        for row in rows:
            row.pop("original_template")
            row.pop("closed_template")
            row["neutral_audit"] = True
    shard = f"{args.method}-{args.cohort}"
    if args.cohort == "quality":
        shard += "-title-author"
    if args.neutral_only:
        shard += "-neutral"
    if args.retrieval:
        shard += "-retrieval"
    if args.benchmark:
        shard += f"-{args.benchmark}"
    if args.world is not None:
        shard += f"-w{args.world}"
    for source_id in (args.source_id, args.parent_source_id):
        if source_id and source_id not in sources:
            parser.error(f"Unknown C2 source {source_id}")
    print(canonical(dict(job_id=os.getenv("SLURM_JOB_ID"), cohort=args.cohort, method=args.method,
                         shard=shard, questions=len(rows), manifest=manifest["query_manifest"])), flush=True)
    reader = Reader(shard, ga=args.method == "ga")
    reader.fixture()
    from .composition import read_c2, read_c3
    action = {"c1": read_c1, "c2": read_c2, "c3": read_c3, "c4": read_c4}.get(args.cohort, read_natural)
    if args.method == "entigraph":
        if args.cohort == "c2":
            read_entigraph_c2(reader, rows, sources, args.source_id, args.parent_source_id)
        else:
            read_entigraph_c3(reader, rows, sources, args.episode)
    elif args.method == "lift":
        read_lift_preservation(reader, rows, args.anchor)
    elif args.retrieval:
        from .retrieval import read as retrieve
        retrieve(reader, rows, sources, args.method)
    elif args.cohort == "fictionalqa":
        from .likelihood import read_fq
        read_fq(reader, rows, sources, args.method)
    elif args.cohort == "preservation":
        from .preservation import read as preserve
        preserve(reader, rows, args.method, anchor_id=args.anchor)
    else:
        action(reader, rows, sources, args.method)
    if args.with_retrieval:
        from .retrieval import read as retrieve
        retrieve(reader, rows, sources, args.method)
    print(canonical({"shard": shard, "status": "FINISHED"}), flush=True)


if __name__ == "__main__":
    main()
