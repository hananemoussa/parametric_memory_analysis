"""Apply the LIFT training recipe to matched controlled states and prefixes."""
import argparse
from collections import defaultdict
from contextlib import contextmanager

import torch

from .composition import combine
from .lift_train import LiftTrainer
from .reader import Reader
from .run import jobs
from .store import RUN, digest, read_jsonl, sha


@contextmanager
def merge(trainer, parents, rule, *, method="lift"):
    if len(parents) == 1:
        yield trainer.load(parents[0])
        return
    parents = sorted(parents, key=lambda p: p["key"])
    loaded = [torch.load(p["path"], map_location="cpu", weights_only=True) for p in parents]
    key = digest(dict(method=method, rule=rule, parents=[p["key"] for p in parents], arithmetic="fp32"))
    stored = {}
    try:
        with torch.no_grad():
            for name, module in trainer.model.named_modules():
                if not hasattr(module, "lora_A") or "default" not in module.lora_A:
                    continue
                base = module.base_layer.weight
                stored[name] = (base, base.detach().cpu().clone())
                a, b = name + ".lora_A.weight", name + ".lora_B.weight"
                def delta():
                    for tensors in loaded:
                        yield (tensors[b].to(base.device) @ tensors[a].to(base.device)) * module.scaling["default"]
                update = combine(delta(), rule)
                base.copy_(base.float() + update)
        trainer.reader.write_log.add(key, dict(key=key, method=method, status="COMPLETE", rule=rule,
                                               parent_keys=[p["key"] for p in parents]))
        with trainer.model.disable_adapter():
            yield dict(key=key)
    finally:
        with torch.no_grad():
            for weight, original in stored.values():
                weight.copy_(original)


class Controlled:
    def __init__(self, trainer, sources):
        self.trainer = trainer
        self.reader = trainer.reader
        self.sources = sources

    def corpus(self, sid):
        return self.trainer.corpus(sha(self.sources[sid].encode()))

    def read(self, rows, condition, state, source=None):
        self.reader.read(jobs(rows, condition, source), self.trainer.load(state))

    def merges(self, rows, states, suffix="", evidence=None):
        for rule in ("sum","mean","TIES"):
            with merge(self.trainer, states, rule) as state:
                condition = f"LIFT-{rule}{suffix}"
                self.reader.read(jobs(rows, condition), state)
                if evidence is not None:
                    self.reader.read(jobs(rows, condition+"+A+B", evidence), state)

    def capacity(self, rows):
        groups = defaultdict(list)
        for item in rows:
            groups[item["world"], item["block"]].append(item)
        for world in sorted({w for w, _ in groups}):
            seen, corpora, standalone = [], [], []
            sequential = None
            for block in range(16):
                group = groups[world, block]
                sid = group[0]["source_id"]
                item = self.corpus(sid)
                if item is None:
                    print(f"{sid} pending source-only synthesis", flush=True)
                    break
                seen.extend(group)
                corpora.append(item)
                first = self.trainer.train([item])
                standalone.append(first)
                sequential = first if block == 0 else self.trainer.train([item], sequential)
                self.read(group, "LIFT-standalone", first)
                load = 8*(block+1)
                self.read(seen, f"LIFT-sequential@{load}", sequential)
                if load in (8,16,32,64,128):
                    self.merges(seen, standalone, f"@{load}")
                if load in (8,32,128):
                    pooled = first if block == 0 else self.trainer.train(corpora)
                    self.read(seen, f"LIFT-pooled@{load}", pooled)
                    for row in seen:
                        if row["index"] % 8 == 0 and row["wording"] == 0:
                            self.reader.read([(row, f"LIFT-block@{load}", self.sources[row["source_id"]], False)],
                                             self.trainer.load(pooled))

    def order(self, rows):
        episodes = defaultdict(list)
        for row in rows:
            episodes[row["world"],row["episode"],row["variant"],row["direction"],row["arrival"]].append(row)
        for labels, group in sorted(episodes.items()):
            *_, arrival = labels
            first, second = [self.corpus(sid) for sid in group[0]["parts"]]
            if not first:
                continue
            state = self.trainer.train([first])
            if arrival == 1:
                self.read(group, "LIFT-sequential", state)
                continue
            if not second:
                continue
            other = self.trainer.train([second])
            states = [("LIFT-standalone-first",state),("LIFT-standalone-last",other),
                      ("LIFT-sequential",self.trainer.train([second],state)),
                      ("LIFT-pooled",self.trainer.train([first,second]))]
            for condition, memory in states:
                self.read(group, condition, memory)
            self.merges(group,[state,other])

    def integration(self, rows):
        episodes = defaultdict(list)
        for row in rows:
            episodes[row["world"],row["episode"]].append(row)
        for group in episodes.values():
            sides = group[0]["parts"]
            left, right = [self.corpus(sid) for sid in sides]
            if not (left and right):
                continue
            a, b = [self.trainer.train([data]) for data in (left,right)]
            self.read(group,"LIFT-A",a)
            self.read(group,"LIFT-B",b)
            both = "\n\n".join(self.sources[sid] for sid in sides)
            joint_text = self.trainer.corpus(sha(both.encode()))
            states = [("LIFT-sequential",self.trainer.train([right],a)),
                      ("LIFT-pooled",self.trainer.train([left,right]))]
            if joint_text:
                states.append(("LIFT-joint-text",self.trainer.train([joint_text])))
            for condition, state in states:
                self.read(group,condition,state)
                self.read(group,condition+"+A+B",state,both)
            self.merges(group,[a,b],evidence=both)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cohort", choices=("c2","c3","c4"))
    parser.add_argument("--world", type=int, choices=(0, 1))
    args=parser.parse_args()
    worlds = (0, 1) if args.world is None else (args.world,)
    cohort="controlled" if args.cohort=="c4" else args.cohort
    directory=RUN/"manifests"/cohort
    sources={r["source_id"]:r["text"] for r in read_jsonl(directory/"writer/sources.jsonl")}
    queries=[r for r in read_jsonl(directory/"evaluator/queries.jsonl") if
             r["benchmark"]==args.cohort and r["world"] in worlds and r.get("block",0)<16]
    trainer=LiftTrainer(Reader("lift-"+args.cohort))
    trainer.fixture()
    runner=Controlled(trainer,sources)
    {"c2":runner.order,"c3":runner.integration,"c4":runner.capacity}[args.cohort](queries)
