"""Score the four QuALITY answer letters using the saved generation prompts."""
import argparse
from collections import Counter
from pathlib import Path

from .report import records
from .run import jobs
from .store import RUN, Records, digest, read_jsonl, sha


SHARDS = {"base": "base-quality-title-author", "ga": "ga-quality-title-author",
          "lift": "lift-first-wave"}
CONDITIONS = {"base": ("Base", "ICL"), "ga": ("GA",), "lift": ("LIFT",)}
ANCHOR = "quality/20007"
CHOICES = "ABCD"
SCORES = RUN / "likelihood/quality-choice-scores.sqlite"


def generation_reads(method):
    shard = SHARDS[method] + ".sqlite"
    predictions = records(RUN / "predictions" / shard)
    return {
        (link["condition"], link["question_id"]): predictions[link["prediction_key"]]
        for link in records(RUN / "observations" / shard).values()
        if link["benchmark"] == "quality" and link["mc"]
        and link.get("prompt_protocol") == "quality-v1.0.1-title-author"
        and link["condition"] in CONDITIONS[method]
        and link["prediction_key"] in predictions
        and predictions[link["prediction_key"]]["status"] == "COMPLETE"
    }


def score_method(method):
    import torch

    from memory_study.writers.ga import move

    from .reader import BASE_STATE, Reader

    reads = generation_reads(method)
    queries = read_jsonl(RUN / "manifests/quality/evaluator/queries.jsonl")
    sources = {row["source_id"]: row["text"] for row in
               read_jsonl(RUN / "manifests/quality/writer/sources.jsonl")}
    selected = [(row, condition, reads[condition, row["question_id"]])
                for row in queries for condition in CONDITIONS[method]
                if (condition, row["question_id"]) in reads]
    expected = 19 if method == "lift" else 105
    if Counter(condition for _, condition, _ in selected) != dict.fromkeys(CONDITIONS[method], expected):
        raise ValueError(f"Unexpected corrected QuALITY coverage for {method}")
    if method == "lift" and {row["source_id"] for row, _, _ in selected} != {ANCHOR}:
        raise ValueError("LIFT coverage differs from the frozen shortest-article cohort")

    reader = Reader(SHARDS[method], ga=method == "ga")
    token_ids = [reader.tok.convert_tokens_to_ids("▁" + choice) for choice in CHOICES]
    if len(set(token_ids)) != 4 or reader.tok.unk_token_id in token_ids:
        raise ValueError("Expected four distinct, valid standalone answer-letter tokens")
    reader.model.eval()
    lift_state = None
    if method == "lift":
        from .lift_train import LiftTrainer

        trainer = LiftTrainer(reader)
        state_keys = {pred["state"] for _, _, pred in selected}
        state_key, = state_keys
        checkpoint = records(RUN / "writes/lift-first-wave.sqlite")[state_key]
        if (checkpoint["status"] != "COMPLETE" or checkpoint.get("fixture")
                or checkpoint.get("parent") is not None
                or checkpoint.get("source_hashes") != [sha(sources[ANCHOR].encode())]
                or Path(checkpoint["path"]).stat().st_size != checkpoint["disk_bytes"]):
            raise ValueError("Saved LIFT state differs from the QuALITY write record")
        lift_state = trainer.load(checkpoint)

    output = Records(SCORES)
    version = sha(Path(__file__).read_bytes())
    state = None
    last_source = None
    with torch.inference_mode():
        for row, condition, prediction in selected:
            source_id = row["source_id"]
            source = sources[source_id]
            if method == "ga" and source_id != last_source:
                cached = reader.write(source, cached_only=True)
                if not cached:
                    raise ValueError(f"Missing the saved GA state for {source_id}")
                state = {"key": cached["key"], "weights": move(cached["weights"], reader.model.device)}
                last_source = source_id
            active = lift_state if method == "lift" else state
            evidence = source if condition == "ICL" else None
            serialized, _, _, _ = jobs([row], condition, evidence)[0]
            ids, _, _ = reader.serialize(serialized, evidence, True)
            state_key = active["key"] if active else BASE_STATE
            if ids is None or digest(ids) != prediction["prompt_hash"] or state_key != prediction["state"]:
                raise ValueError(f"Prompt or model state disagrees with the original {condition} read")
            if any(reader.tok.decode(ids[-8:] + [token]) != reader.tok.decode(ids[-8:]) + " " + choice
                   for token, choice in zip(token_ids, CHOICES)):
                raise ValueError("Answer-letter candidate does not extend the prompt cleanly")
            key = digest([version, condition, prediction["key"], token_ids])
            if output.get(key) is not None:
                continue
            inputs = torch.tensor([ids], device=reader.model.device)
            extra = {"fastlora_weights": active["weights"]} if method == "ga" else {}
            logits = reader.model(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                                  use_cache=False, **extra).logits[0, -1].float()
            values = logits.log_softmax(dim=0)[token_ids].tolist()
            output.add(key, dict(question_id=row["question_id"], source_id=source_id,
                                  condition=condition, prediction_key=prediction["key"],
                                  prompt_hash=prediction["prompt_hash"], state=state_key,
                                  version=version, gold=row["label"], token_ids=token_ids,
                                  letter_logp=values, predicted=max(range(4), key=values.__getitem__)))
    output.db.close()
    print(f"QuALITY choice scoring complete for {method}: {len(selected)} prompts.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=tuple(SHARDS))
    score_method(parser.parse_args().method)
