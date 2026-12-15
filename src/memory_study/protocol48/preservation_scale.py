"""Run the frozen D5 half-strength diagnostic with ephemeral adapter scaling."""
import argparse
from collections import defaultdict
from math import sqrt
from pathlib import Path

from .quality_choices import ANCHOR, SHARDS, generation_reads
from .report import records
from .run import jobs
from .store import RUN, Records, digest, read_jsonl, seed_hash, sha


def cohort():
    rows = read_jsonl(RUN / "manifests/preservation/evaluator/queries.jsonl")
    groups = defaultdict(list)
    for row in rows:
        groups[row["benchmark"], row.get("category")].append(row)
    selected = []
    for (benchmark, _), group in sorted(groups.items()):
        ordered = sorted(group, key=lambda r: seed_hash("preservation-scale", benchmark, r["question_id"]))
        selected.extend(ordered[:10 if benchmark == "mmlu_pro" else 50])
    if len(selected) != 240:
        raise ValueError("Unexpected D5 preservation cohort size")
    quality = [row for row in read_jsonl(RUN / "manifests/quality/evaluator/queries.jsonl")
               if row["source_id"] == ANCHOR]
    if len(quality) != 19:
        raise ValueError("Unexpected D5 QuALITY cohort size")
    return selected + quality


def state_and_layers(reader, method, source):
    if method == "ga":
        from memory_study.writers.ga import move

        state = reader.write(source, cached_only=True)
        if not state:
            raise ValueError("Missing the saved GA state")
        weights = move(state["weights"], reader.model.device)
        layers = [
            (reader.model.base_model.model.get_submodule(name), pair["lora_a"][0], pair["lora_b"][0],
             reader.scaling[name])
            for name, pair in weights.items()
        ]
        return state["key"], weights, layers

    from .lift_train import LiftTrainer

    trainer = LiftTrainer(reader)
    state_key, = {r["state"] for r in generation_reads("lift").values()}
    checkpoint = records(RUN / "writes/lift-first-wave.sqlite")[state_key]
    if (checkpoint["status"] != "COMPLETE" or checkpoint.get("fixture")
            or checkpoint.get("parent") is not None
            or checkpoint.get("source_hashes") != [sha(source.encode())]
            or Path(checkpoint["path"]).stat().st_size != checkpoint["disk_bytes"]):
        raise ValueError("Saved LIFT state differs from the QuALITY write record")
    trainer.load(checkpoint)
    layers = [(layer, layer.lora_A["default"].weight, layer.lora_B["default"].weight,
               layer.scaling["default"])
              for layer in reader.model.modules() if hasattr(layer, "lora_A") and "default" in layer.lora_A]
    if len(layers) * 2 != len(trainer.parameters):
        raise ValueError("D5 did not find the full LIFT adapter")
    return state_key, None, layers


def score_method(method):
    import torch

    from .reader import Reader

    sources = read_jsonl(RUN / "manifests/quality/writer/sources.jsonl")
    anchor, = [row for row in sources if row["source_id"] == ANCHOR]
    reader = Reader(SHARDS[method], ga=method == "ga")
    state, weights, layers = state_and_layers(reader, method, anchor["text"])
    condition = {"ga": "GA", "lift": "LIFT"}[method]
    version = sha(Path(__file__).read_bytes())
    subset = cohort()
    quality_questions = {row["question_id"] for row in subset if row["benchmark"] == "quality"}
    saved = generation_reads(method)
    if any(saved[condition, qid]["state"] != state for qid in quality_questions):
        raise ValueError("D5 state differs from the full-strength QuALITY readout")

    def set_gain(gain):
        for layer, _, _, native_gain in layers:
            if method == "ga":
                layer.fastlora_scaling = native_gain * gain
            else:
                layer.set_scale("default", gain)

    @torch.inference_mode()
    def logits(ids, factors=weights):
        inputs = torch.tensor([ids], device=reader.model.device)
        kwargs = {"fastlora_weights": factors} if method == "ga" else {}
        return reader.model(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                            use_cache=False, **kwargs).logits[0, -1].float()

    canary = subset[-1]
    job, = jobs([canary], condition)
    ids, _, _ = reader.serialize(job[0], None, True)
    native = logits(ids)
    set_gain(1)
    torch.testing.assert_close(logits(ids), native, rtol=0, atol=0)
    if method == "ga":
        zero = logits(ids, reader.zeros)
    else:
        with reader.model.disable_adapter():
            zero = logits(ids)
    set_gain(0)
    torch.testing.assert_close(logits(ids), zero, rtol=0, atol=0)

    @torch.inference_mode()
    def norm(gain):
        total = 0.0
        for _, a, b, native_gain in layers:
            aa, bb = a.double(), b.double()
            total += ((aa @ aa.T) * (bb.T @ bb)).sum().item() * (native_gain * gain) ** 2
        return sqrt(total)

    output = Records(RUN / "diagnostics" / f"d5-{method}.sqlite")
    fraction = 0.5
    native_norm, half_norm = norm(1), norm(fraction)
    metadata = dict(version=version, state=state, condition=condition,
                    cohort=digest(sorted(r["question_id"] for r in subset)),
                    scale=fraction, native_norm=native_norm, scaled_norm=half_norm,
                    alpha_zero_and_one_logit_parity=True)
    output.add(digest(metadata), dict(metadata, kind="metadata"))
    set_gain(fraction)

    pending = defaultdict(list)
    for row, _, evidence, multiple_choice in jobs(subset, condition):
        ids, limit, _ = reader.serialize(row, evidence, multiple_choice)
        if ids is None:
            raise ValueError(f"D5 prompt overflows context: {row['question_id']}")
        qid = row["question_id"]
        prompt_hash = digest(ids)
        key = digest([metadata, qid, prompt_hash, limit])
        if output.get(key) is None:
            pending[limit].append((ids, key, qid, prompt_hash))
    eos = reader.tok.eos_token_id
    for limit, pool in sorted(pending.items()):
        pool.sort(key=lambda item: (len(item[0]), item[1]))
        while pool:
            batch = pool[:8]
            while len(batch) > 1 and len(batch) * (len(batch[-1][0]) + limit) > 16000:
                batch.pop()
            del pool[:len(batch)]
            generations = reader._generate([(ids, key) for ids, key, _, _ in batch], weights, limit)
            for (_, key, qid, prompt_hash), tokens in zip(batch, generations):
                stop = "length"
                if eos in tokens:
                    tokens = tokens[:tokens.index(eos) + 1]
                    stop = "eos"
                output.add(key, dict(metadata, kind="prediction", question_id=qid,
                                     prompt_hash=prompt_hash, stop=stop, completion_ids=tokens,
                                     raw=reader.tok.decode(tokens, skip_special_tokens=True)))
    output.db.close()
    set_gain(1)
    print(f"D5 {method} complete: {len(subset)} readouts, update norm {native_norm:.4f} → {half_norm:.4f}",
          flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=("ga", "lift"))
    score_method(parser.parse_args().method)
