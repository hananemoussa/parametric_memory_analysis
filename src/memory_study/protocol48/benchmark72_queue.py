"""Release source-ready training and evaluation jobs without whole-cohort barriers."""
import argparse
import csv
import fcntl
import json
import os
import subprocess
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .benchmark72 import CAPABILITY, STUDY
from . import lift_reuse
from .benchmark72_run import load
from .benchmark72_rulearena import authorized as rulearena_authorized
from .benchmark72_write import index
from .report import records
from .store import ROOT, RUN, Records, atomic, canonical, digest, freeze, read_jsonl


ET = ZoneInfo("America/New_York")
TRAIN_END = datetime(2026, 12, 10, 20, tzinfo=ET)
READ_END = datetime(2026, 12, 10, 23, 53, tzinfo=ET)
_LAST_REUSE_COUNT = -1


def query(command):
    return subprocess.run(command, cwd=ROOT, check=True, text=True, capture_output=True, timeout=45).stdout


def live_jobs():
    rows = query(["squeue", "-h", "--me", "-o", "%A|%j|%T"]).splitlines()
    return {parts[0]: parts[1:] for row in rows if len(parts := row.split("|")) == 3}


def online_manifests():
    available = {}
    for path in (STUDY / "manifests").iterdir():
        if path.is_dir() and (path / "manifest.json").is_file():
            available[path.name] = load(path.name)
    return available


def walltime(seconds, floor=15, ceiling=360):
    minutes = min(ceiling, max(floor, int((seconds + 59) // 60)))
    return f"{minutes//60:02d}:{minutes%60:02d}:00"


def nextgen_partitions(wall, debug_jobs):
    standard = "preemptible-nextgen,nextgen"
    # Keep two running jobs and up to two pending for the debug QoS.
    return "debug-nextgen," + standard if wall <= "01:00:00" and debug_jobs < 4 else standard


def read_state_keys(phase, sources, written):
    """Return only states the requested evaluation can actually read."""
    keys = set()

    def add(doc, parent=None):
        state = written.get(((doc["source_hash"],), parent))
        if state is not None:
            keys.add(state["key"])
            return state["key"]
        return None

    if phase == "musique_composition":
        for sid in sources:
            if sid.count("/") != 1:
                continue
            a, b = sources[sid + "/A"], sources[sid + "/B"]
            parent = add(a)
            if add(b) is not None and parent is not None:
                add(b, parent)
    elif phase == "musique":
        for sid, doc in sources.items():
            if sid.count("/") == 1:
                add(doc)
    elif phase == "revision":
        for sid, initial in sources.items():
            if not sid.endswith("/dated") or sid.endswith("/revised/dated"):
                continue
            latest = sources[sid.removesuffix("/dated") + "/revised/dated"]
            for first, second in ((initial, latest), (latest, initial)):
                parent = add(first)
                if parent is not None:
                    add(second, parent)
    elif phase == "qasper_composition":
        layout = json.loads((STUDY / "manifests/qasper/design.json").read_text())
        for collection in layout["collections"]:
            docs = [sources[sid] for sid in collection]
            hashes = [doc["source_hash"] for doc in docs]
            for count in (2, 4):
                state = written.get((tuple(hashes[:count]), None))
                if state is not None:
                    keys.add(state["key"])
            for doc in docs:
                add(doc)
            parent = add(docs[0])
            for doc in docs[1:]:
                if parent is None:
                    break
                parent = add(doc, parent)
    else:
        for doc in sources.values():
            add(doc)
    return sorted(keys)


def read_walltime(phase, states):
    if phase == "rulearena":
        return "03:45:00"
    if phase == "ifeval":
        return "04:30:00"
    if phase in CAPABILITY:
        return "01:45:00"
    if phase == "rulearena_recall":
        return "00:40:00"
    return walltime(480 + states * 35, floor=18, ceiling=105)


def lift_write_walltime(pairs):
    # Replayed against 198 completed writes with at least 9 minutes of headroom.
    return walltime(480 + pairs * 2.15, floor=19)


def pd_write_walltime(work, source_lengths):
    # Small-source production writes typically use 3–12 minutes. Reserve more for
    # long teacher prompts and plans that include several independent contexts.
    seconds = sum(min(item["pairs"], 128) * (6 + source_lengths[item["source_hash"]] / 4000)
                  for item in work)
    return walltime(420 + seconds, floor=24, ceiling=240)


def matrix(method, manifests, written, ready):
    inventory = read_jsonl(STUDY / "manifests/lift_sources.jsonl")
    independent = [doc["source_hash"] for doc in inventory]
    allowed = set(independent)
    designs = json.loads((STUDY / "manifests/qasper/design.json").read_text())
    qs = manifests["qasper"][0]
    mu = manifests["musique"][0]
    qasp = [[qs[sid]["source_hash"] for sid in collection] for collection in designs["collections"]
            if all(qs[sid]["source_hash"] in allowed for sid in collection)]
    two_parts = [[mu[sid + suffix]["source_hash"] for suffix in ("/A", "/B")]
                 for sid in sorted(mu) if sid.count("/") == 1
                 and all(mu[sid + suffix]["source_hash"] in allowed for suffix in ("/A", "/B"))]
    dated = []
    kinds = ("counterfactual", "revision")
    for kind in kinds:
        if kind not in manifests:
            continue
        docs, rows = manifests[kind]
        ids = sorted({r["pair"] for r in rows})
        for sid in ids:
            pair = [sid, sid + "/revised"]
            if kind == "revision":
                pair = [key + "/dated" for key in pair]
                dated.append([docs[key]["source_hash"] for key in pair])
            independent.extend(docs[key]["source_hash"] for key in pair)
    requests = []
    def add(hashes, parent):
        item = tuple(hashes), parent
        if all(h in ready for h in hashes) and item not in written:
            requests.append(item)

    if "rulearena" in manifests:
        rules = manifests["rulearena"][0]["rulearena/nba"]
        if rulearena_authorized(rules):
            add([rules["source_hash"]], None)
    for sid in designs["anchors"]:
        add([qs[sid]["source_hash"]], None)

    if method == "lift" and dated:
        lengths = {doc["source_hash"]: len(doc["text"]) for doc in manifests["revision"][0].values()}
        remaining = []
        for left, right in dated:
            if left not in ready or right not in ready:
                continue
            work = []
            for first, second in ((left, right), (right, left)):
                initial = written.get(((first,), None))
                if initial is None:
                    work.append((first, None))
                elif ((second,), initial["key"]) not in written:
                    work.append((second, initial["key"]))
            if work:
                standalone = sum(parent is None for _, parent in work)
                remaining.append((standalone, len(work), lengths[left] + lengths[right], left, work))
        # Complete the training dependencies of several paired revision tests at a time.
        for _, _, _, _, work in sorted(remaining)[:6]:
            for key, parent in work:
                add([key], parent)

    # Release new joint-context comparisons and finish counterfactual pairs with
    # an existing counterpart before filling the remaining standalone jobs.
    joint = [doc["source_hash"] for sid, doc in sorted(mu.items())
             if sid.count("/") == 1 and doc["source_hash"] in ready
             and ((doc["source_hash"],), None) not in written]
    edited = []
    if "counterfactual" in manifests:
        docs, rows = manifests["counterfactual"]
        for sid in sorted({r["pair"] for r in rows}):
            a, b = (docs[key]["source_hash"] for key in (sid, sid + "/revised"))
            if ((a,), None) in written and ((b,), None) not in written and b in ready:
                edited.append(b)
            if ((b,), None) in written and ((a,), None) not in written and a in ready:
                edited.append(a)
    for key in joint[:6] + edited[:12]:
        add([key], None)
    for members in qasp:
        # The first standalone state unlocks every sequential write in its collection.
        add(members[:1], None)
    for members in qasp:
        for load_size in (2, 4):
            add(members[:load_size], None)
    for members in qasp + two_parts + dated + [list(reversed(p)) for p in dated]:
        old = written.get(((members[0],), None))
        for key in members[1:]:
            if old is None:
                break
            add([key], old["key"])
            old = written.get(((key,), old["key"]))
    # Start both versions for an initial group while other source-only jobs run.
    for pair in dated[:8]:
        for key in pair:
            add([key], None)
    for key in dict.fromkeys(independent):
        add([key], None)
    return list(dict.fromkeys(requests))


class Queue:
    def __init__(self):
        self.db = Records(STUDY / "queue.sqlite")
        self.live = live_jobs()
        self.debug_jobs = sum("debug-" in row for row in query(["squeue", "-h", "--me", "-o", "%P"]).splitlines())
        self.events = list(self.db.rows())
        self.now = datetime.now(ET)
        self.manifests = online_manifests()
        self.indices = {}

    def publish(self, key, marker, options, script, script_args, limit=2):
        old = [r for r in self.events if r.get("request") == key and r.get("job")]
        if any(r["job"] in self.live for r in old) or len(old) >= limit:
            return None
        if old:
            reported = query(["sacct", "-n", "-P", "-X", "-j", old[-1]["job"], "-o", "State"])
            states = reported.split()
            if not states or any(s.startswith(("PENDING", "RUNNING", "COMPLETED")) for s in states):
                return None
        arguments = ["env", "-u", "OPENAI_API_KEY", "sbatch", "--parsable", "--account=PAS2836",
                     "--job-name=" + marker, "--output=logs/pma72-%x-%j.log",
                     *options, script, *script_args]
        jid = query(arguments).strip().split(";", 1)[0]
        if not jid.isdecimal():
            raise ValueError("Slurm did not return a job number")
        event = dict(request=key, job=jid, name=marker, submitted_at=self.now.isoformat())
        self.db.add(digest([key, jid]), event)
        self.events.append(event)
        self.live[jid] = [marker, "PENDING"]
        self.debug_jobs += any(option.startswith("--partition=debug-") for option in options)
        print("Submitted", jid, marker, flush=True)
        return jid

    def writes(self, method, plans, limit):
        name = f"pma72-{method}-write"
        live = sum(r[0] == name for r in self.live.values())
        active = {r["request"] for r in self.events if r.get("job") in self.live}
        already = {(tuple(item["source_hashes"]), item["parent"]) for task in self.events
                   if task.get("key") in active and task.get("method") == method
                   for item in task.get("plan", [])}
        plans = [item for item in plans if item not in already]
        corpora = records(RUN / "synthesis/lift.sqlite")
        corpus_keys = {r["source_hash"]: r["key"] for r in
                       records(RUN / "synthesis/lift_index.sqlite").values()}
        source_lengths = {doc["source_hash"]: len(doc["text"])
                          for sources, _ in self.manifests.values() for doc in sources.values()}
        while plans and live < limit and self.now < TRAIN_END:
            # Start immediately with ready documents. Several tiny QAs can share an allocation.
            width = 2 if method == "lift" and len(plans) > 4 else 1
            batch, plans = plans[:width], plans[width:]
            plan = [dict(source_hashes=list(hashes), parent=parent) for hashes, parent in batch]
            key = digest(["train", method, plan])
            record = dict(key=key, method=method, plan=plan)
            self.db.add(key, record)
            self.events.append(record)
            work = [corpora[corpus_keys[h]] for hashes, _ in batch for h in hashes]
            if method == "lift":
                pairs = sum(item["pairs"] for item in work)
                wall = lift_write_walltime(pairs)
                memory = "48G" if pairs <= 750 else "72G"
                resources = ["--partition=" + nextgen_partitions(wall, self.debug_jobs), "--gres=gpu:1", "--mem=" + memory,
                             "--cpus-per-task=4", "--time=" + wall]
            else:
                wall = pd_write_walltime(work, source_lengths)
                partitions = nextgen_partitions(wall, self.debug_jobs) + ",preemptible-quad"
                resources = ["--partition=" + partitions, "--gres=gpu:1", "--mem=52G",
                             "--cpus-per-task=4", "--time=" + wall]
            resources.append("--deadline=2026-12-10T21:45:00")
            if self.publish(key, name, resources, "slurm/benchmark72-write.sbatch", [method, key]):
                live += 1

    def reads(self, method, write_index):
        if self.now >= datetime(2026, 12, 10, 22, 15, tzinfo=ET):
            return
        phases = ["qasper", "multifieldqa_en", "fictionalqa", "musique", "musique_composition",
                  "qasper_composition", "detail", "counterfactual", "revision", *CAPABILITY,
                  "rulearena", "rulearena_recall"]
        for phase in phases:
            corpus = "musique" if phase == "musique_composition" else phase
            if phase in CAPABILITY:
                corpus = "preservation"
            if corpus not in self.manifests:
                continue
            if phase.startswith("rulearena") and not rulearena_authorized(self.manifests[corpus][0]["rulearena/nba"]):
                continue
            names = {"pma72-" + method + "-" + phase}
            if method == "lift" and phase == "multifieldqa_en":
                names.add("pma72-lift-ready-mf")
            if any(item[0] in names for item in self.live.values()):
                continue
            sources = self.manifests[corpus][0]
            if corpus == "preservation":
                layout = json.loads((STUDY / "manifests/qasper/design.json").read_text())
                ids = layout["anchors"]
                sources = {sid: self.manifests["qasper"][0][sid] for sid in ids}
            keys = read_state_keys(phase, sources, write_index)
            if not keys:
                continue
            args = [method, corpus if phase in CAPABILITY else phase]
            if phase in CAPABILITY:
                args += ["--benchmark", phase]
            name = f"pma72-{method}-{phase}"
            wall = read_walltime(phase, len(keys))
            resources = ["--partition=" + nextgen_partitions(wall, self.debug_jobs), "--time=" + wall,
                         "--deadline=2026-12-10T23:45:00"]
            self.publish(digest(["read", method, phase, keys]), name, resources,
                         "slurm/benchmark72-read.sbatch", args)

    def teachers(self, ready):
        if self.now >= datetime(2026, 12, 10, 12, tzinfo=ET):
            return
        method = "lift"
        if "rulearena" in self.manifests:
            rules = self.manifests["rulearena"][0]["rulearena/nba"]
            marker = f"pma72-{method}-rulearena-synth"
            if (rulearena_authorized(rules) and rules["source_hash"] not in ready
                    and not any(item[0] == marker for item in self.live.values())):
                args = [method, str(STUDY / "manifests/rulearena/writer/sources.jsonl")]
                cycle = int(self.now.timestamp()) // (6 * 3600)
                self.publish(digest(["rulearena-corpus", method, rules["source_hash"], cycle]), marker,
                             ["--partition=preemptible-quad,quad", "--gres=gpu:1", "--mem=88G", "--cpus-per-task=8",
                              "--time=06:00:00", "--deadline=2026-12-10T18:00:00",
                              "--array=0-0",
                              "--output=logs/pma72-%x-%A_%a.log"],
                             "slurm/benchmark72-teacher.sbatch", args)
        base = STUDY / "manifests" / f"{method}_sources.jsonl"
        jobs = [(base, f"pma72-{method}-synth", 12, 8)]
        for kind in ("counterfactual", "revision"):
            if kind in self.manifests:
                docs, queries = self.manifests[kind]
                original = sorted({r["pair"] for r in queries})
                suffixes = ("/revised",) if kind == "counterfactual" else ("/dated", "/revised/dated")
                derived = [docs[pair + suffix] for pair in original for suffix in suffixes]
                file = "revision" if kind == "counterfactual" else "dated"
                stage = "edit" if kind == "counterfactual" else "dated"
                path = STUDY / "manifests" / f"{method}_{file}_sources.jsonl"
                freeze(path, derived)
                jobs.append((path, f"pma72-{method}-{stage}-synth", 6, 4))
        for path, name, shards, limit in jobs:
            if any(row[0] == name for row in self.live.values()):
                continue
            missing = sorted(doc["source_hash"] for doc in read_jsonl(path) if doc["source_hash"] not in ready)
            if not missing:
                continue
            if path == base:
                layout = json.loads((STUDY / "manifests/qasper/design.json").read_text())
                work = lift_reuse.pending_inventory(read_jsonl(base), ready, set(layout["anchors"]))
                path = STUDY / "manifests" / ("lift_remaining_" + digest(work)[:14] + ".jsonl")
                freeze(path, work)
                missing = [doc["source_hash"] for doc in work]
                shards = min(len(work), shards)
                limit = min(shards, 10)
            resources = ["--partition=preemptible-quad,quad", "--gres=gpu:1", "--mem=88G", "--cpus-per-task=8",
                         "--time=06:00:00", "--deadline=2026-12-10T18:00:00", f"--array=0-{shards-1}%{limit}",
                         "--output=logs/pma72-%x-%A_%a.log"]
            self.publish(digest(["synthesis", method, str(path), missing]), name, resources,
                         "slurm/benchmark72-teacher.sbatch", [method, str(path)], limit=3)

    def special_reads(self, method, write_index):
        from .benchmark72_cost import choose

        if self.now >= datetime(2026, 12, 10, 18, tzinfo=ET):
            return
        if method != "ga":
            for name in ("qasper", "multifieldqa_en"):
                doc, _ = choose(name)
                record = write_index.get(((doc["source_hash"],), None))
                if not record:
                    continue
                marker = f"pma72-{method}-cost-{name}"
                self.publish(digest(["cost", method, name, record["key"]]), marker,
                             ["--partition=preemptible-nextgen,nextgen", "--time=02:40:00",
                              "--deadline=2026-12-10T23:45:00"],
                             "slurm/benchmark72-special.sbatch", ["cost", method, name])
        scores = STUDY / "scores.csv"
        if not scores.is_file():
            return
        design = json.loads((STUDY / "manifests/qasper/design.json").read_text())
        anchors = [design["anchors"][0], design["anchors"][3]]
        score_index = defaultdict(dict)
        capability = dict(platinum="flexible", ifeval="prompt_strict", mmlu_pro="accuracy")
        with scores.open() as handle:
            for row in csv.DictReader(handle):
                if capability.get(row["benchmark"]) == row["metric"]:
                    score_index[row["benchmark"], row["condition"]][row["question_id"]] = float(row["score"])
        label = {"ga": "GA", "lift": "LIFT", "pd": "PD"}[method]
        for sid in anchors:
            condition = label + "@" + sid
            for bench in capability:
                base, adapted = score_index[bench, "Base"], score_index[bench, condition]
                ids = set(base) & set(adapted)
                if (len(ids) >= 265
                        and sum(base[q] - adapted[q] for q in ids) / len(ids) >= .10):
                    key = digest(["update-strength", method, sid])
                    self.publish(key, f"pma72-{method}-scale",
                                 ["--partition=preemptible-nextgen,nextgen", "--time=03:40:00",
                                  "--deadline=2026-12-10T23:45:00"],
                                 "slurm/benchmark72-special.sbatch", ["scale", method, sid])
                    break

    def recover_reads(self):
        registry = STUDY / "jobs.csv"
        if not registry.is_file() or self.now >= datetime(2026, 12, 10, 20, tzinfo=ET):
            return
        rows = {}
        with registry.open() as handle:
            for job, method, phase, *layout in csv.reader(handle):
                if method in ("base", "ga"):
                    rows[job.split(";", 1)[0]] = method, phase, layout
        if not rows:
            return
        result = query(["sacct", "-j", ",".join(rows), "-n", "-P", "-X", "-o", "JobID,State"])
        for row in result.splitlines():
            tag, state = row.split("|", 1)
            parent, separator, shard = tag.partition("_")
            if parent not in rows or state.split()[:1] not in (["NODE_FAIL"], ["PREEMPTED"], ["TIMEOUT"]):
                continue
            method, phase, layout = rows[parent]
            args = [method, phase]
            resources = ["--partition=preemptible-nextgen,nextgen", "--time=03:30:00",
                         "--deadline=2026-12-10T23:00:00"]
            if phase in CAPABILITY:
                args = [method, "preservation", "--benchmark", phase]
                if layout:
                    args += ["--query-splits", layout[1]]
            if separator and shard.isdecimal():
                total = layout[0] if layout else "3" if phase in CAPABILITY else "2"
                resources.extend(("--array=" + shard, "--export=ALL,PMA72_TOTAL_SHARDS=" + total))
            self.publish(digest(["recover", tag, state]), f"pma72-resume-{method}-{phase}", resources,
                         "slurm/benchmark72-read.sbatch", args, limit=1)

    def tick(self):
        global _LAST_REUSE_COUNT
        self.recover_reads()
        if "rulearena_recall" in self.manifests:
            rules = self.manifests["rulearena_recall"][0]["rulearena/nba"]
            if rulearena_authorized(rules):
                for method in ("base", "ga"):
                    if method == "ga" and not any(
                            record.get("source_hash") == rules["source_hash"]
                            for path in (STUDY / "writes").glob("*ga*rulearena*.sqlite")
                            for record in records(path).values()):
                        continue
                    self.publish(digest(["rulearena-recall", method, rules["source_hash"]]),
                                 f"pma72-{method}-rulearena_recall",
                                 ["--partition=" + nextgen_partitions("00:40:00", self.debug_jobs), "--time=00:40:00",
                                  "--deadline=2026-12-10T23:45:00"],
                                 "slurm/benchmark72-read.sbatch", [method, "rulearena_recall"])
        stats = {}
        ready = {r["source_hash"] for r in records(RUN / "synthesis/lift_index.sqlite").values()}
        if len(ready) != _LAST_REUSE_COUNT:
            reused = lift_reuse.reuse(allow_write=True)
            if reused:
                print("Reused LIFT source corpora", dict(reused), flush=True)
                ready = {r["source_hash"] for r in records(RUN / "synthesis/lift_index.sqlite").values()}
            _LAST_REUSE_COUNT = len(ready)
        self.teachers(ready)
        pd_smoke = STUDY / "pd_smoke.json"
        pd_ready = pd_smoke.is_file() and json.loads(pd_smoke.read_text()).get("status") == "COMPLETE"
        inv = read_jsonl(STUDY / "manifests/lift_sources.jsonl")
        for method, concurrency in (("lift", 18), ("pd", 18)):
            written = index(method)
            plans = matrix(method, self.manifests, written, ready)
            if method == "lift" or pd_ready:
                self.writes(method, plans, concurrency)
                self.reads(method, written)
                self.special_reads(method, written)
            n_ready = sum(r["source_hash"] in ready for r in inv)
            n_written = sum(((r["source_hash"],), None) in written for r in inv)
            stats[method] = dict(primary_sources=len(inv), corpus_ready=n_ready, standalone_written=n_written,
                                 ready_training_requests=len(plans))
        self.special_reads("ga", {})
        atomic(STUDY / "live.json", (canonical(dict(checked_at=self.now.isoformat(), methods=stats,
                                                    jobs=self.live)) + "\n").encode())
        self.db.db.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--monitor", action="store_true")
    args = cli.parse_args()
    with (STUDY / "queue.lock").open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        while datetime.now(ET) < READ_END:
            try:
                Queue().tick()
            except (ValueError, subprocess.SubprocessError) as error:
                print(datetime.now(ET).isoformat(), type(error).__name__, str(error)[:220], flush=True)
                if not args.monitor:
                    raise
            if not args.monitor:
                break
            time.sleep(300)
