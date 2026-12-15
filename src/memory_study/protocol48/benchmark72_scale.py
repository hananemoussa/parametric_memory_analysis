"""Test fixed update strengths while keeping the model, source, and probes paired."""
import argparse
import random
from contextlib import contextmanager

from .benchmark72 import CAPABILITY, SEED
from .benchmark72_run import StudyReader, load
from .store import digest, snapshot


LEVELS = (0, .25, .5, .75, 1)


@contextmanager
def install(worker, state, gain):
    import torch

    model = worker.model.model
    if worker.method == "ga":
        layers = [(model.base_model.model.get_submodule(name), factor)
                  for name, factor in worker.model.scaling.items()]
        try:
            for layer, scale in layers:
                layer.fastlora_scaling = scale * gain
            yield
        finally:
            for layer, scale in layers:
                layer.fastlora_scaling = scale
    elif worker.method in ("lift", "pd"):
        layers = [m for m in model.modules() if hasattr(m, "lora_A") and "default" in m.lora_A]
        try:
            for layer in layers:
                layer.set_scale("default", gain)
            yield
        finally:
            for layer in layers:
                layer.set_scale("default", 1)
    else:
        from safetensors.torch import safe_open
        from .run import load_entigraph_checkpoint

        adapted = torch.load(state["path"], map_location="cpu", weights_only=True, mmap=True)
        target = model.state_dict()
        try:
            with torch.no_grad():
                for path in sorted(snapshot("base").glob("model-*.safetensors")):
                    with safe_open(path, framework="pt", device="cpu") as handle:
                        for name in handle.keys():
                            if name not in target or name not in adapted:
                                raise ValueError(f"Missing Mistral parameter for interpolation: {name}")
                            base = handle.get_tensor(name).to(device=target[name].device, dtype=torch.float32)
                            value = adapted[name].to(device=target[name].device, dtype=torch.bfloat16).float()
                            target[name].copy_(base + (value - base) * gain)
            yield
        finally:
            load_entigraph_checkpoint(worker.model, state)


def probes():
    _, rows = load("preservation")
    keep = []
    for benchmark, size in zip(CAPABILITY, (50, 50, 70)):
        eligible = sorted((r for r in rows if r["benchmark"] == benchmark), key=lambda r: r["question_id"])
        if benchmark != "mmlu_pro":
            keep.extend(random.Random(SEED).sample(eligible, size))
        else:
            for subject in sorted({r["category"] for r in eligible}):
                keep.extend(random.Random(SEED).sample([r for r in eligible if r["category"] == subject], 5))
    return keep


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("method", choices=("ga", "lift", "pd"))
    cli.add_argument("source_id")
    args = cli.parse_args()
    sources, qa = load("qasper")
    source = sources[args.source_id]
    selected = [r for r in qa if r["source_id"] == args.source_id]
    capability = probes()
    worker = StudyReader(args.method, f"b72-{args.method}-scale-{source['source_hash'][:12]}", "preservation")
    state = worker.state([source])
    if state is None:
        raise ValueError("Selected update strength source is not trained")
    for gain in LEVELS:
        key = state["key"] if gain == 1 else digest([state["key"], "effective-delta", gain])
        label = f"{worker.name}@{args.source_id}:scale-{gain:g}"
        with install(worker, state, gain):
            worker.read(capability, label, dict(state, key=key))
            worker.read(selected, label, dict(state, key=key))
        print(args.method, args.source_id, gain, len(capability), len(selected), flush=True)


if __name__ == "__main__":
    main()
