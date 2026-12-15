"""Tensorwise merge controls and two-source experiment readouts."""
from collections import defaultdict
from contextlib import contextmanager
from math import ceil

import torch

from .store import code_key, digest


def trim(delta):
    """Trim to ceil(20%) and choose earlier flat indices for magnitude ties."""
    flat = delta.flatten()
    magnitude = flat.abs()
    retain = ceil(.2 * flat.numel())
    cutoff = magnitude.kthvalue(flat.numel() - retain + 1).values
    strict = magnitude > cutoff
    tied = magnitude == cutoff
    needed = retain - strict.sum()
    return (flat * (strict | (tied & (tied.cumsum(0) <= needed)))).reshape_as(delta)


def combine(deltas, rule):
    if rule in ("sum", "mean"):
        total = next(deltas).clone()
        count = 1
        for delta in deltas:
            total.add_(delta)
            count += 1
        return total.div_(count) if rule == "mean" else total
    if rule != "TIES":
        raise ValueError("Unknown merge rule")
    positive = negative = positive_n = negative_n = None
    for delta in deltas:
        kept = trim(delta)
        if positive is None:
            positive = torch.zeros_like(kept)
            negative = torch.zeros_like(kept)
            positive_n = torch.zeros_like(kept, dtype=torch.int16)
            negative_n = torch.zeros_like(kept, dtype=torch.int16)
        positive.add_(kept.clamp_min(0))
        negative.add_(kept.clamp_max(0))
        positive_n.add_(kept > 0)
        negative_n.add_(kept < 0)
    sign = (positive + negative).sign()
    return torch.where(sign > 0, positive / positive_n.clamp_min(1),
                       torch.where(sign < 0, negative / negative_n.clamp_min(1), 0.0))


@contextmanager
def merge_ga(reader, parents, rule):
    """Install effective dense updates transiently and restore exact base bytes."""
    if len(parents) == 1:
        yield parents[0]
        return
    parents = sorted(parents, key=lambda state: state["key"])
    key = digest(dict(rule=rule, parents=[state["key"] for state in parents],
                      code=code_key("src/memory_study/protocol48/composition.py"), dtype="float32"))
    saved = {}
    norms = {}
    try:
        with torch.no_grad():
            for name, scale in reader.scaling.items():
                layer = reader.model.base_model.model.get_submodule(name).base_layer
                weight = layer.weight
                if id(weight) in saved:
                    raise ValueError("GA targets unexpectedly share a tensor")
                saved[id(weight)] = (weight, weight.detach().cpu().clone())
                def deltas():
                    for parent in parents:
                        factor = parent["weights"][name]
                        a = factor["lora_a"][0].to(weight.device, torch.float32)
                        b = factor["lora_b"][0].to(weight.device, torch.float32)
                        yield (b @ a).mul_(scale)
                delta = combine(deltas(), rule)
                norms[name] = torch.linalg.vector_norm(delta).item()
                weight.copy_(weight.to(torch.float32) + delta)
        payload = dict(key=key, method="ga", status="COMPLETE", rule=rule, parent_keys=[p["key"] for p in parents],
                       layer_norms=norms)
        reader.write_log.add(key, payload)
        yield {"key": key}
    finally:
        with torch.no_grad():
            for weight, original in saved.values():
                weight.copy_(original)


def read_c2(reader, rows, sources, method):
    from .run import jobs
    groups = defaultdict(list)
    for row in rows:
        groups[(row["world"], row["episode"], row["variant"], row["direction"], row["arrival"])].append(row)
    for labels, group in sorted(groups.items()):
        *_, arrival = labels
        ids = group[0]["parts"]
        text = [sources[sid] for sid in ids]
        if method == "base":
            reader.read(jobs(group, "Base"))
            reader.read(jobs(group, "ICL", "\n\n".join(text[:arrival])))
            continue
        first = reader.write(text[0])
        if arrival == 1:
            reader.read(jobs(group, "GA-current"), first)
            reader.read(jobs(group, "GA-frozen"), first)
            continue
        second = reader.write(text[1])
        current = reader.write(text[1], first)
        frozen = reader.write(text[1], first, frozen=True)
        for condition, state in (("GA-current", current), ("GA-frozen", frozen),
                                 ("GA-standalone-first", first), ("GA-standalone-last", second),
                                 ("GA-joint-text", reader.write("\n\n".join(text)))):
            reader.read(jobs(group, condition), state)
        for rule in ("sum", "mean", "TIES"):
            with merge_ga(reader, [first, second], rule) as state:
                reader.read(jobs(group, f"GA-{rule}"), state)


def read_c3(reader, rows, sources, method):
    from .run import jobs
    episodes = defaultdict(list)
    for row in rows:
        episodes[(row["world"], row["episode"])].append(row)
    for _, group in sorted(episodes.items()):
        a, b = [sources[sid] for sid in group[0]["parts"]]
        both = f"{a}\n\n{b}"
        if method == "base":
            for condition, text in (("Base", None), ("Base+A", a), ("Base+B", b), ("Base+A+B", both)):
                reader.read(jobs(group, condition, text))
            for row in group:
                if row["role"] == "joint" and row["family"] == "chain":
                    reader.read(jobs([row], "two-fact-oracle", row["evidence"]))
            continue
        left, right = reader.write(a), reader.write(b)
        for condition, state in (("GA-A", left), ("GA-B", right),
                                 ("GA-current", reader.write(b, left)),
                                 ("GA-frozen", reader.write(b, left, frozen=True)),
                                 ("GA-joint-text", reader.write(both))):
            reader.read(jobs(group, condition), state)
            if condition not in ("GA-A", "GA-B"):
                reader.read(jobs(group, f"{condition}+A+B", both), state)
        for rule in ("sum", "mean", "TIES"):
            with merge_ga(reader, [left, right], rule) as state:
                reader.read(jobs(group, f"GA-{rule}"), state)
                reader.read(jobs(group, f"GA-{rule}+A+B", both), state)
