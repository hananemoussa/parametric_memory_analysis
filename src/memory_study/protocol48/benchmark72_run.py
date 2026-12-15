"""GPU read phases for the December benchmark study."""
import argparse
import json
import os
import time
from collections import defaultdict
from pathlib import Path

from .benchmark72 import CAPABILITY, STUDY
from .report import records
from .store import RUN, read_jsonl


def load(name):
    folder = STUDY / "manifests" / name
    sources = {r["source_id"]: r for r in read_jsonl(folder / "writer/sources.jsonl")}
    return sources, read_jsonl(folder / "evaluator/queries.jsonl")


class CachedPredictions:
    """Reuse prior generations by their exact prompt, state, and decoding key."""

    def __init__(self, fresh, prior):
        self.fresh = fresh
        self.prior = prior

    def add(self, key, record):
        return self.fresh.add(key, record)

    def get(self, key):
        current = self.fresh.get(key)
        if current is not None:
            return current
        previous = self.prior.get(key)
        return self.fresh.add(key, previous) if previous is not None else None


def group(items, key):
    groups = defaultdict(list)
    for row in items:
        groups[row[key]].append(row)
    return groups


class StudyReader:
    def __init__(self, method, shard, corpus, training=False):
        from . import likelihood, reader

        reader.RUN = STUDY
        likelihood.RUN = STUDY
        self.model = reader.Reader(shard, ga=method == "ga")
        self.method = method
        self.name = {"base": "Base", "ga": "GA", "lift": "LIFT", "pd": "PD", "entigraph": "EntiGraph"}[method]
        self.training = training
        self.previous = {}
        prefixes = (corpus, *CAPABILITY) if corpus == "preservation" else (corpus,)
        for path in sorted((RUN / "predictions").glob("*.sqlite")):
            if any(prefix in path.name for prefix in prefixes):
                self.previous.update(records(path))
        self.model.store = CachedPredictions(self.model.store, self.previous)
        serialize = self.model.serialize

        def complete_context(row, evidence, mc=False):
            ids, limit, metadata = serialize(row, evidence, mc)
            if metadata.get("icl_truncated"):
                return None, limit, dict(status="BLOCKED", reason="full_context_unavailable",
                                         prompt_length=metadata["prompt_length"])
            return ids, limit, metadata

        self.model.serialize = complete_context
        self.lift = None
        if method == "lift":
            from .lift_train import LiftTrainer

            self.lift = LiftTrainer(self.model)
        elif method == "pd":
            from .prompt_distill import PromptDistiller

            self.lift = PromptDistiller(self.model)
        self.rank = None
        self.retrieval = None
        if corpus == "fictionalqa":
            self.rank = likelihood.Likelihood(self.model)
            self.old_options = {row["question_id"]: row["options"] for row in
                                read_jsonl(RUN / "manifests/fictionalqa/evaluator/queries.jsonl")}
            old = {}
            for path in (RUN / "likelihood").glob("*fictionalqa.sqlite"):
                old.update(records(path))
            self.rank.cache = CachedPredictions(self.rank.cache, old)
        self.writes = {}
        self.refresh()

    def refresh(self):
        if self.method in ("lift", "pd", "entigraph"):
            for directory in (RUN, STUDY):
                for path in sorted((directory / "writes").glob("*.sqlite")):
                    if self.method in path.name:
                        self.writes.update(records(path))

    def state(self, sources, parent=None):
        hashes = [r["source_hash"] for r in sources]
        if self.method == "ga":
            if len(sources) != 1:
                raise ValueError("GA state construction takes one full text per call")
            return self.model.write(sources[0]["text"], parent)
        if self.method in ("lift", "pd"):
            corpora = [self.lift.corpus(key) for key in hashes]
            if not all(corpora):
                return None
            synthesis = [r["key"] for r in corpora]
            expected_parent = parent["key"] if parent else None
            for record in self.writes.values():
                if (record.get("status") == "COMPLETE" and record.get("method") == self.method
                        and record.get("syntheses") == synthesis and record.get("parent") == expected_parent
                        and record.get("rank") == self.lift.rank and not record.get("fixture")
                        and Path(record["path"]).is_file()):
                    self.lift.load(record)
                    return record
            if self.training:
                state = (self.lift.train_docs(sources, parent) if self.method == "pd"
                         else self.lift.train(corpora, parent))
                self.writes.update(records(STUDY / "writes" / f"{self.model.shard}.sqlite"))
                self.lift.load(state)
                return state
            return None
        if self.method == "entigraph":
            from .run import load_entigraph_checkpoint

            expected_parent = parent["key"] if parent else None
            matches = [r for r in self.writes.values()
                       if r.get("status") == "COMPLETE" and r.get("source_hashes") == hashes
                       and r.get("parent_key") == expected_parent and not r.get("fixture")
                       and r.get("path") and Path(r["path"]).is_file()]
            if len(matches) > 1:
                raise ValueError("Conflicting EntiGraph states for one source order")
            if matches:
                load_entigraph_checkpoint(self.model, matches[0])
                return matches[0]
            return None
        return None

    def read(self, rows, condition, state=None, evidence=None):
        self.model.read([(row, condition, evidence, False) for row in rows], state)
        if self.rank is None:
            return
        for row in rows:
            options = row["options"]
            # Scoring each option independently is invariant to display order. Use
            # a compatible cached order when it contains precisely the same options.
            old = self.old_options.get(row["question_id"], [])
            scoring_order = old if set(old) == set(options) else options
            label = scoring_order.index(options[row["label"]])
            self.rank.score(row, f'Question: {row["question"]}\n\nAnswer:',
                            [" " + option for option in scoring_order], label,
                            condition, state=state, source=evidence)

    def check_batching(self, rows):
        prompts = [self.model.serialize(row, None)[0] for row in rows[:2]]
        if len(prompts) != 2 or any(tokens is None for tokens in prompts):
            return
        eos = self.model.tok.eos_token_id
        candidate = [(ids, "") for ids in prompts]
        serial = [self.model._generate([item], None, 8)[0] for item in candidate]
        batch = self.model._generate(candidate, None, 8)
        def trim(ids):
            return ids[:ids.index(eos) + 1] if eos in ids else ids
        if [trim(ids) for ids in serial] != [trim(ids) for ids in batch]:
            self.model.batch_size = 1
        print("Real benchmark readout parity, batch size", self.model.batch_size, flush=True)


def retrieval(reader, rows, source, state):
    from .retrieval import Retrieval

    if reader.retrieval is None:
        reader.retrieval = Retrieval(reader.model.tok)
    engine = reader.retrieval
    engine.set_source(source)
    for row in rows:
        for name in ("BM25", "E5"):
            result = engine.get(row["question"], name)
            if result["status"] == "COMPLETE":
                reader.read([dict(row, retrieval_key=result["key"])], f"{reader.name}+{name}",
                            state, result["supplied"])


def acquisition(reader, corpus, sources, queries, pilot_only=False):
    if corpus in ("qasper", "multifieldqa_en") and reader.method in ("base", "ga"):
        return
    pilot = (STUDY / "manifests/fictionalqa/entigraph_pilot_mismatch.json")
    pairings = json.loads(pilot.read_text()) if corpus == "fictionalqa" and pilot.exists() else {}
    for sid, rows in sorted(group(queries, "source_id").items()):
        if pilot_only and sid not in pairings:
            continue
        source = sources[sid]
        if reader.method == "base":
            reader.read(rows, "Base")
            reader.read(rows, "ICL", evidence=source["text"])
            continue
        if not pilot_only:
            memory = reader.state([source])
            if memory is None:
                continue
            reader.read(rows, reader.name, memory)
            if corpus in ("qasper", "multifieldqa_en"):
                retrieval(reader, rows, source["text"], memory)
            elif reader.method != "entigraph":
                wrong = reader.state([sources[rows[0]["mismatch"]]])
                if wrong is not None:
                    reader.read(rows, reader.name + "-mismatch", wrong)
        if sid in pairings:
            wrong = reader.state([sources[pairings[sid]]])
            if wrong is not None:
                reader.read(rows, reader.name + "-mismatch-pilot", wrong)


def transfer(reader, sources, queries):
    for sid, rows in sorted(group(queries, "source_id").items()):
        source = sources[sid]
        if reader.method == "base":
            reader.read(rows, "Base")
            reader.read(rows, "ICL", evidence=source["text"])
        else:
            memory = reader.state([source])
            if memory is None:
                continue
            reader.read(rows, reader.name, memory)
            reader.read(rows, reader.name + "+evidence", memory, rows[0]["evidence"])


def preservation(reader, rows, anchors, standalone):
    if reader.method == "base":
        if standalone:
            reader.read(rows, "Base")
        for sid in anchors:
            reader.read(rows, "Base+article@" + sid, evidence=anchors[sid]["text"])
        return
    for sid, source in anchors.items():
        memory = reader.state([source])
        if memory is not None:
            reader.read(rows, reader.name + "@" + sid, memory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=("base", "ga", "lift", "pd"))
    parser.add_argument("phase", choices=("fictionalqa", "qasper", "multifieldqa_en", "musique", "preservation",
                                         "qasper_composition", "musique_composition", "detail", "counterfactual",
                                         "revision", "rulearena", "rulearena_recall",
                                         "rulearena_recall_aligned"))
    parser.add_argument("--benchmark", choices=CAPABILITY)
    parser.add_argument("--cohort", choices=("musique_extra", "counterfactual_extra", "qasper_composition_extra", "qasper_composition_matched"),
                        help="Read a separately frozen sample expansion with the same protocol")
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--shards", type=int, default=1)
    parser.add_argument("--query-splits", type=int, default=1,
                        help="Split each capability anchor shard further by query")
    parser.add_argument("--rulearena-resume", action="store_true",
                        help="Split queries while keeping the original RuleArena result databases")
    parser.add_argument("--rulearena-max-new-tokens", type=int,
                        help="Run the same RuleArena application prompts at a new output budget")
    parser.add_argument("--rulearena-storage-shards", type=int,
                        help="Keep the original output database when splitting a slow application shard")
    parser.add_argument("--merge-rules", nargs="+", choices=("sum", "TIES"), default=(),
                        help="Evaluate additional merges of existing independent memories")
    parser.add_argument("--qasper-skip-joint", action="store_true",
                        help="Reuse the independently scheduled joint Qasper adapter results")
    parser.add_argument("--qasper-joint-load", type=int, choices=(2,4,8),
                        help="Train and read only the joint adapter at this Qasper load")
    parser.add_argument("--arrival-checkpoints", action="store_true",
                        help="Read each paper at its existing sequential arrival checkpoint")
    parser.add_argument("--ready-limit", type=int,
                        help="For follow-up QA, process at most this many source corpora already ready at launch")
    parser.add_argument("--train-ready", action="store_true")
    parser.add_argument("--pilot-mismatch-only", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.shard < args.shards or (args.phase == "preservation") != bool(args.benchmark):
        parser.error("Invalid shard or capability benchmark")
    if (args.query_splits < 1 or args.shards % args.query_splits
            or (args.query_splits != 1 and args.phase != "preservation")):
        parser.error("Query splits must divide the capability shard count")
    if args.rulearena_resume and (args.phase != "rulearena" or args.method not in ("lift", "pd")):
        parser.error("RuleArena resume requires the original LIFT or PD result databases")
    budget = args.rulearena_max_new_tokens
    if budget is not None and (args.phase != "rulearena" or args.rulearena_resume or budget < 1):
        parser.error("A new RuleArena application budget requires its own run and must be positive")
    if args.merge_rules and (args.method == "base" or args.phase not in ("qasper_composition", "musique_composition")):
        parser.error("Additional merges require an adapted composition phase")
    storage_shard = 0 if args.rulearena_resume else args.shard
    if args.rulearena_storage_shards is not None:
        if budget is None or args.rulearena_storage_shards < 1 or args.shards % args.rulearena_storage_shards:
            parser.error("RuleArena storage shards require a new budget and must divide the evaluation shard count")
        storage_shard = args.shard % args.rulearena_storage_shards
    variant = f"{budget}tokens" if budget is not None else "-".join(args.merge_rules)
    shard = "-".join(filter(None, ("b72", args.method, args.phase, args.benchmark, variant, str(storage_shard))))
    corpus = "musique" if args.phase == "musique_composition" else args.phase
    if args.cohort is not None and args.cohort not in (args.phase + "_extra", args.phase + "_matched"):
        parser.error("The expansion cohort must match its evaluation phase")
    if args.cohort:
        shard += "-" + args.cohort
    if args.qasper_joint_load:
        if args.phase != "qasper_composition" or args.method == "base" or args.merge_rules or args.arrival_checkpoints:
            parser.error("A joint-only pass requires an adapted Qasper composition phase")
        shard += f"-joint{args.qasper_joint_load}"
    if args.qasper_skip_joint and (args.phase != "qasper_composition" or args.method == "base"
                                  or args.merge_rules or args.arrival_checkpoints or args.qasper_joint_load):
        parser.error("Skipping joint adaptation requires a standard adapted Qasper composition pass")
    if args.arrival_checkpoints:
        if args.phase != "qasper_composition" or args.merge_rules:
            parser.error("Arrival checkpoints require the Qasper composition phase")
        shard += "-arrival"
    if args.ready_limit is not None and (args.ready_limit < 1 or not args.cohort or not args.train_ready
                                         or args.method not in ("lift","pd")
                                         or args.phase not in ("musique","counterfactual")):
        parser.error("A ready limit requires a positive count for an adapted QA expansion")
    sources, queries = load(args.cohort or corpus)
    if args.phase == "rulearena_recall_aligned":
        queries = [row for row in queries if not row["reused"]]
    reader = StudyReader(args.method, shard, args.phase, args.train_ready)
    start = time.monotonic()
    if args.phase == "preservation":
        qasper, _ = load("qasper")
        design = json.loads((STUDY / "manifests/qasper/design.json").read_text())
        anchor_shard, query_shard = divmod(args.shard, args.query_splits)
        anchor_shards = args.shards // args.query_splits
        anchors = {sid: qasper[sid] for sid in design["anchors"][anchor_shard::anchor_shards]}
        rows = [r for r in queries if r["benchmark"] == args.benchmark]
        reader.check_batching(rows)
        preservation(reader, rows[query_shard::args.query_splits], anchors, anchor_shard == 0)
    elif args.phase == "qasper_composition":
        from .benchmark72_composition import qasper

        reader.check_batching(queries)
        collections = None if not args.cohort else json.loads(
            (STUDY / "manifests" / args.cohort / "design.json").read_text())["collections"]
        qasper(reader, sources, queries, args.shard, args.shards, merge_rules=args.merge_rules,
               collections=collections, arrivals_only=args.arrival_checkpoints, joint_load=args.qasper_joint_load,
               skip_joint=args.qasper_skip_joint)
    else:
        key = ("pair" if args.phase == "revision" else "question_id"
               if args.phase.startswith("rulearena") else "source_id")
        assigned = sorted({row[key] for row in queries})[args.shard::args.shards]
        if args.ready_limit is not None:
            assigned = [sid for sid in assigned if reader.lift.corpus(sources[sid]["source_hash"])][:args.ready_limit]
        ids = set(assigned)
        queries = [r for r in queries if r[key] in ids]
        reader.check_batching(queries)
        if args.phase == "musique_composition":
            from .benchmark72_composition import musique

            musique(reader, sources, queries, merge_rules=args.merge_rules)
        elif args.phase == "musique":
            transfer(reader, sources, queries)
        elif args.phase.startswith("rulearena"):
            from .benchmark72_rulearena import read_nba

            read_nba(reader, sources, queries, budget=budget,
                     aligned=args.phase == "rulearena_recall_aligned")
        elif args.phase in ("counterfactual", "detail", "revision"):
            from .benchmark72_composition import derived

            derived(reader, args.phase, sources, queries)
        else:
            acquisition(reader, args.phase, sources, queries, args.pilot_mismatch_only)
    print(f"{shard} finished in {time.monotonic() - start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
