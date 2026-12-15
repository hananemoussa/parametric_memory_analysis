"""Matched source-only Copper Finch training in weights or frozen Theta latents."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time

import numpy as np
import torch
import torch.nn.functional as F
from safetensors import safe_open
from transformers import AutoModelForCausalLM, AutoTokenizer


TENSOR = "model.language_model.layers.23.mlp.down_proj.weight"
THETA_REVISION = "1ca50ef01360affdefa2f704371f9d51ba7291d8"
BACKBONE_REVISION = "d1671a178705bcab7644806d23c535517f35723b"
THETA_CODE = "7953fb4206bb00522661e397c56a4da22c9bd74d"


def sha_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_backbone(story_root):
    root = story_root / "artifacts"
    checkpoint = root / "model"
    provenance = json.loads((root / "starting-checkpoint.json").read_text())
    if provenance["revision"] != BACKBONE_REVISION:
        raise ValueError("Wrong Copper Finch revision")
    with safe_open(checkpoint / "model.safetensors", framework="pt") as handle:
        for key, expected in provenance["verified_hashes"].items():
            value = handle.get_tensor(key).contiguous().view(torch.uint8).numpy()
            if hashlib.sha256(value).hexdigest() != expected:
                raise ValueError(f"Copper Finch weight mismatch: {key}")
        original = handle.get_tensor(TENSOR)
    model, info = AutoModelForCausalLM.from_pretrained(
        checkpoint, dtype=torch.bfloat16, local_files_only=True, output_loading_info=True,
    )
    if info["missing_keys"] or info.get("mismatched_keys") or info["unexpected_keys"]:
        raise ValueError(f"Starting checkpoint did not load exactly: {info}")
    model.eval().requires_grad_(False).to("cuda")
    base = getattr(model.model, "language_model", model.model)
    layer = base.layers[23].mlp.down_proj
    if not torch.equal(layer.weight.detach().cpu(), original):
        raise ValueError("Training tensor differs from the sealed starting checkpoint")
    return checkpoint, model, layer, original


class FrozenTheta:
    """The released decoder, applied to the seven windows of the selected tensor."""

    def __init__(self, checkpoint, original):
        from theta import LAPEStore, ThetaModel
        from theta.lape import layer_string
        from theta.prompt import attach_signals
        from theta.tokenizer import ThetaTokenizer
        from theta.windowing import make_windows

        from theta.configuration import ThetaConfig

        # Transformers 5 assumes model configs can be constructed without arguments
        # when logging them, unless this flag is set.
        ThetaConfig.has_no_defaults_at_init = True
        configuration = ThetaConfig(**json.loads((checkpoint / "model/config.json").read_text()))
        self.model, info = ThetaModel.from_pretrained(
            checkpoint, config=configuration, local_files_only=True, dtype=torch.bfloat16,
            output_loading_info=True,
        )
        if info["missing_keys"] or info.get("mismatched_keys") or info["unexpected_keys"]:
            raise ValueError(f"Theta checkpoint did not load exactly: {info}")
        self.model.eval().requires_grad_(False).to("cuda")
        reference = {TENSOR: original}
        self.shape = original.shape
        tokenizer = ThetaTokenizer()
        windows = make_windows(reference, tokenizer, window_size=2048)
        if not all(window.mask.all() for window in windows):
            raise ValueError("Pilot expected full windows with no token padding")
        key = layer_string(TENSOR, tuple(original.shape))
        store = LAPEStore(checkpoint / "preprocessing")
        index = store.index[key]
        # Memory map only the single required layer embedding.
        with safe_open(checkpoint / "preprocessing/lape.safetensors", framework="pt") as data:
            embedding = data.get_slice("embeddings")[index:index + 1][0].clone()
        attach_signals(windows, {"lape": {TENSOR: embedding}, "description": torch.zeros(512)},
                       reference, tokenizer, self.model.config.signal_dims)
        self.positions = torch.stack([w.pos for w in windows]).cuda()
        ae = self.model.autoencoder
        encoded = self.model.encode([w.tokens for w in windows], [w.pos for w in windows],
                                    signals=[w.signals for w in windows], batch_size=1)
        self.start = torch.stack(encoded).cuda().float().clone()
        self.conditions = []
        with torch.no_grad():
            for w in windows:
                signals = {k: v[None].cuda().bfloat16() for k, v in w.signals.items()}
                self.conditions.append(ae._conditions("decoder", ae._prepare_signals(signals, "decoder", 1)))

    def decode(self, latents):
        from torch.utils.checkpoint import checkpoint

        decoder = self.model.autoencoder.decoder
        output = []
        for z, pos, conditions in zip(latents, self.positions, self.conditions, strict=True):
            # Positions and frozen conditioning have the exact released tensor metadata.
            out = checkpoint(decoder, z[None].bfloat16(), pos[None], conditions,
                             use_reentrant=False) if z.requires_grad else decoder(
                                 z[None].bfloat16(), pos[None], conditions)
            output.append(out.float())
        return torch.cat(output).reshape(self.shape)


def make_loss(model, layer, weight, ids, start):
    # This bias-free linear projection is the only trainable operation in the backbone.
    original_forward = layer.forward
    layer.forward = lambda x: F.linear(x, weight.to(x.dtype))
    try:
        out = model(input_ids=ids, use_cache=False).logits
        return F.cross_entropy(out[0, start - 1:-1].float(), ids[0, start:])
    finally:
        layer.forward = original_forward


def measure(arm, story_root, theta_checkpoint, out, steps):
    from common import write_json

    torch.manual_seed(42)
    torch.cuda.synchronize()
    began = time.monotonic()
    checkpoint, model, layer, original = load_backbone(story_root)
    tok = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True)
    source = story_root / "data/copper_finch/public/context.txt"
    title = tok.encode("The Copper Finch\n\n", add_special_tokens=False)
    text = tok.encode(source.read_text().strip(), add_special_tokens=False)
    ids = torch.tensor([title + text], device="cuda")
    w0 = original.cuda().float()
    if arm == "theta":
        theta = FrozenTheta(theta_checkpoint, original)
        param = torch.nn.Parameter(theta.start.clone())
        with torch.no_grad():
            unedited = theta.decode(theta.start)

        def weight():
            return w0 + (theta.decode(param) - unedited)

    else:
        param = torch.nn.Parameter(torch.zeros_like(w0))

        def weight():
            return w0 + param

    with torch.no_grad():
        if not torch.equal(weight(), w0):
            raise ValueError("Residual parameterization did not start exactly at base weights")
    torch.cuda.synchronize()
    setup_seconds = time.monotonic() - began
    torch.cuda.reset_peak_memory_stats()
    began = time.monotonic()

    # Calibrate each arm with the same source-only one-step loss on a fixed grid.
    # No evaluation questions, sampled answers or scores enter calibration or writing.
    start_param = param.detach().clone()
    grid = (0.001, 0.003, 0.01) if arm == "theta" else (0.0001, 0.0003, 0.001)
    initial = make_loss(model, layer, weight(), ids, len(title))
    baseline = initial.detach().item()
    initial.backward()
    gradient = param.grad.detach().clone()
    if not torch.isfinite(gradient).all() or not gradient.any():
        raise ValueError("Pilot gradient is zero or nonfinite")
    trials = []
    for lr in grid:
        with torch.no_grad():
            param.copy_(start_param)
        calibration = torch.optim.Adam([param], lr=lr)
        param.grad = gradient.clone()
        calibration.step()
        with torch.no_grad():
            loss = make_loss(model, layer, weight(), ids, len(title)).item()
        if np.isfinite(loss):
            trials.append((loss, lr))
    if not trials:
        raise ValueError("All source-only learning rate calibration trials diverged")
    lr = min(trials)[1]
    with torch.no_grad():
        param.copy_(start_param)
    opt = torch.optim.Adam([param], lr=lr)
    curve = [baseline]
    for step in range(steps):
        opt.zero_grad(set_to_none=True)
        loss = make_loss(model, layer, weight(), ids, len(title))
        if not torch.isfinite(loss):
            raise ValueError(f"Nonfinite training loss at step {step + 1}")
        loss.backward()
        opt.step()
        curve.append(loss.detach().item())
        if (step + 1) % 4 == 0:
            print(f"{arm} {step + 1}/{steps}: source loss {curve[-1]:.4f}", flush=True)
    with torch.no_grad():
        updated = weight().bfloat16().float()
        final_loss = make_loss(model, layer, updated, ids, len(title)).item()
        relative_delta = ((updated - w0).norm() / w0.norm()).item()
        if not relative_delta or not torch.isfinite(updated).all():
            raise ValueError("The deployed BF16 tensor did not receive a finite update")
    torch.cuda.synchronize()
    elapsed = time.monotonic() - began
    meta = dict(arm=arm, steps=steps, seed=42, lr=lr, calibration=trials, target=TENSOR,
                starting_revision=BACKBONE_REVISION, starting_tensor_sha256=hashlib.sha256(
                    original.contiguous().view(torch.uint8).numpy()).hexdigest(),
                theta_revision=THETA_REVISION if arm == "theta" else None,
                theta_code=THETA_CODE if arm == "theta" else None, source_sha256=sha_file(source),
                objective="teacher-forced story tokens following title; same for both arms",
                source_tokens=len(text), source_loss=curve, final_source_loss=final_loss,
                gpu=torch.cuda.get_device_name(), setup_seconds=setup_seconds,
                optimize_seconds=elapsed, peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                peak_reserved_bytes=torch.cuda.max_memory_reserved(), relative_delta=relative_delta)
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / (TENSOR + ".npy"), updated.cpu().numpy())
    write_json(out / "training.json", meta)
    print(json.dumps({k: v for k, v in meta.items() if k != "source_loss"}), flush=True)


def evaluate(story_root, train, out, checkpoints):
    from common import read_jsonl
    from worker import export_edits, generate

    frozen = story_root / "artifacts/sealed-evaluation/copper_finch/base"
    request = json.loads((frozen / "request.json").read_text())
    inventory = frozen / "items.jsonl"
    provenance = json.loads((frozen / "manifest.json").read_text())
    if sha_file(inventory) != provenance["inventory_sha256"] or request != provenance["request"]:
        raise ValueError("Sealed evaluation inputs differ from the original")
    with tempfile.TemporaryDirectory(prefix="theta-copper-finch-", dir=checkpoints) as d:
        export_edits(story_root / "artifacts/model", train, Path(d))
        rows = generate(Path(d), request, out, read_jsonl(inventory))
    expected = {(key, i) for key in request["problems"] for i in range(request["n"])}
    if len(rows) != len(expected) or {(r["id"], r["sample"]) for r in rows} != expected:
        raise ValueError("Missing or duplicate sealed evaluation responses")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("arm", choices=("direct", "theta", "eval"))
    p.add_argument("--story", required=True, type=Path)
    p.add_argument("--theta", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--checkpoint-scratch", type=Path)
    p.add_argument("--steps", default=24, type=int)
    args = p.parse_args()
    if args.arm == "eval":
        temp = args.out / "generations.pending.jsonl"
        evaluate(args.story, args.out, temp, args.checkpoint_scratch)
        os.replace(temp, args.out / "generations.jsonl")
    else:
        measure(args.arm, args.story, args.theta, args.out, args.steps)


if __name__ == "__main__":
    main()
