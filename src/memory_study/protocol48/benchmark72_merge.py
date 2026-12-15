"""Merge cached document adapters as scaled, effective weight updates."""
from contextlib import contextmanager, nullcontext

import torch

from memory_study.composition.official_ties import load_reference

from .store import ROOT, code_key, digest


TIES_DENSITY = 0.2


def global_cutoff(deltas, parameter_count, active_count, density):
    """Find the authors' global inclusive cutoff without allocating untouched zeros.

    A radix histogram selects the exact FP32 magnitude at the kth position.
    Nonnegative IEEE-754 encodings have the same order as their magnitudes.
    """
    rank = parameter_count - int(parameter_count * density) - (parameter_count - active_count)
    if rank <= 0:
        return 0.0

    def select_bucket(bucket_count, position, upper=None):
        counts = None
        for delta in deltas():
            for chunk in delta.reshape(-1).split(4_194_304):
                bits = chunk.abs().view(torch.int32)
                if upper is None:
                    values = bits >> 16
                else:
                    values = bits[(bits >> 16) == upper] & 0xffff
                # Counts are exact in FP32 for these chunk sizes. Accumulate in int64.
                bins = torch.histc(values.float(), bins=bucket_count, min=0, max=bucket_count).long()
                counts = bins if counts is None else counts.add_(bins)
        cumulative = counts.cpu().cumsum(0)
        bucket = int(torch.searchsorted(cumulative, position))
        before = int(cumulative[bucket - 1]) if bucket else 0
        return bucket, position - before

    upper, rank = select_bucket(32768, rank)
    lower, _ = select_bucket(65536, rank, upper)
    return torch.tensor([(upper << 16) | lower], dtype=torch.int32).view(torch.float32).item()


def ties_layer(native, deltas, cutoffs):
    """Apply the authors' disjoint mean, keeping the global zero-sign tie pending."""
    for delta, cutoff in zip(deltas, cutoffs):
        if cutoff:
            delta.masked_fill_(delta.abs() < cutoff, 0)
    votes = deltas.sum(dim=0).sign()
    merged = native["disjoint_merge"](deltas, "dis-mean", votes)
    # With votes == 0 upstream picks the negative side until the global majority is known.
    indices = ((votes == 0) & (merged < 0)).flatten().nonzero().flatten()
    tied = deltas.flatten(1)[:, indices]
    positive = native["disjoint_merge"](tied, "dis-mean", torch.ones_like(tied[0]))
    balance = int((votes > 0).sum() - (votes < 0).sum())
    return merged, indices, positive, balance


@contextmanager
def merged_state(reader, parents, rule, cutoff_cache):
    if len(parents) == 1:
        yield parents[0] if reader.method == "ga" else reader.lift.load(parents[0])
        return
    if rule == "sum":
        if reader.method == "ga":
            from .composition import merge_ga

            with merge_ga(reader.model, parents, "sum") as state:
                yield state
        else:
            from .lift_controlled import merge

            with merge(reader.lift, parents, "sum", method=reader.method) as state:
                yield state
        return
    if rule != "TIES":
        raise ValueError(f"Unknown merge rule {rule}")

    parents = sorted(parents, key=lambda item: item["key"])
    model = reader.model.model
    backbone = model.base_model.model
    if reader.method == "ga":
        factors = [parent["weights"] for parent in parents]
        names = sorted(reader.model.scaling)
        layers = [(backbone.get_submodule(name).base_layer.weight, reader.model.scaling[name],
                   [(entry[name]["lora_a"][0], entry[name]["lora_b"][0]) for entry in factors])
                  for name in names]
    else:
        factors = [torch.load(parent["path"], map_location="cpu", weights_only=True, mmap=True)
                   for parent in parents]
        layers = [(mod.base_layer.weight, mod.scaling["default"],
                   [(entry[name + ".lora_A.weight"], entry[name + ".lora_B.weight"]) for entry in factors])
                  for name, mod in sorted(model.named_modules()) if hasattr(mod, "lora_A") and "default" in mod.lora_A]
    if not layers:
        raise ValueError("No adapter-targeted parameters for TIES")

    parameter_count = sum(weight.numel() for name, weight in backbone.named_parameters()
                          if ".lora_" not in name and ".fastlora_" not in name)
    active_count = sum(weight.numel() for weight, _, _ in layers)
    if parameter_count < active_count:
        raise ValueError("TIES parameter layout is inconsistent")

    def dense(layer, index):
        weight, scale, pairs = layer
        a, b = pairs[index]
        return (b.to(weight.device, torch.float32) @ a.to(weight.device, torch.float32)).mul_(scale)

    native, reference = load_reference(ROOT)
    keys = [item["key"] for item in parents]
    key = digest(["official-global-ties", reader.method, keys, TIES_DENSITY, reference["sha256"],
                  code_key("src/memory_study/protocol48/benchmark72_merge.py")])
    saved = []
    ties = []
    balance = 0
    try:
        with torch.no_grad():
            for index, parent_key in enumerate(keys):
                if parent_key not in cutoff_cache:
                    cutoff_cache[parent_key] = global_cutoff(
                        lambda: (dense(layer, index) for layer in layers), parameter_count, active_count, TIES_DENSITY)
            cutoffs = [cutoff_cache[parent_key] for parent_key in keys]
            for layer in layers:
                weight = layer[0]
                original = weight.detach().cpu().clone()
                saved.append((weight, original))
                deltas = torch.stack([dense(layer, index) for index in range(len(parents))])
                merged, indices, positive, votes = ties_layer(native, deltas, cutoffs)
                weight.copy_(weight.float().add_(merged))
                if indices.numel():
                    indices = indices.cpu()
                    ties.append((weight, indices, original.flatten()[indices], positive.cpu()))
                balance += votes
                del deltas, merged
            if balance > 0:
                for weight, indices, original_values, positive in ties:
                    updated = (original_values.float() + positive).to(weight.device, weight.dtype)
                    weight.view(-1).index_copy_(0, indices.to(weight.device), updated)
        reader.model.write_log.add(key, dict(key=key, method=reader.method, status="COMPLETE", rule="TIES",
                                             parent_keys=keys, density=TIES_DENSITY, cutoffs=cutoffs,
                                             parameter_count=parameter_count, active_count=active_count,
                                             upstream_sha=reference["sha256"]))
        context = nullcontext() if reader.method == "ga" else model.disable_adapter()
        with context:
            yield {"key": key}
    finally:
        with torch.no_grad():
            for weight, original in saved:
                weight.copy_(original)
