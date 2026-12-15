"""Continuation-only likelihood readouts for FictionalQA and fixed diagnostics."""
from collections import defaultdict
from pathlib import Path

import torch

from memory_study.writers.ga import move
from .reader import BASE_STATE
from .store import CONFIG, RUN, Records, digest, sha


class Likelihood:
    def __init__(self, reader):
        self.reader = reader
        self.cache = Records(RUN / "likelihood" / f"{reader.shard}.sqlite")
        self.links = Records(RUN / "likelihood_links" / f"{reader.shard}.sqlite")
        self.version = sha(Path(__file__).read_bytes())

    def serialize(self, prefix, source=None):
        question = f"Source:\n{source}\n\n{prefix}" if source is not None else prefix
        return self.reader.tok.apply_chat_template([{"role": "user", "content": question}],
                                                   tokenize=False, add_generation_prompt=True)

    def score(self, row, prefix, candidates, label, condition, state=None, source=None, task="fq-rank"):
        tokenizer = self.reader.tok
        state_id = state["key"] if state else BASE_STATE
        prompt = self.serialize(prefix, source)
        prompt_tokens = tokenizer.encode(prompt, add_special_tokens=False)
        encodings = [tokenizer.encode(prompt + candidate, add_special_tokens=False) for candidate in candidates]
        key = digest(dict(version=self.version, state=state_id, prompt=prompt_tokens,
                          candidates=encodings, task=task, precision=CONFIG["read_precision"]))
        result = self.cache.get(key)
        if result is None:
            if any(seq[:len(prompt_tokens)] != prompt_tokens or len(seq) == len(prompt_tokens) for seq in encodings):
                result = dict(key=key, status="BLOCKED", reason="candidate_token_boundary")
            elif any(len(seq) > CONFIG["context"] for seq in encodings):
                result = dict(key=key, status="BLOCKED", reason="context_overflow")
            else:
                sums, tokens = self.forward(encodings, len(prompt_tokens), state)
                result = dict(key=key, status="COMPLETE", prefix_hash=digest(prompt_tokens),
                              sum_logp=sums, tokens=tokens, mean_logp=[a/b for a,b in zip(sums,tokens)])
            self.cache.add(key, result)
        group = dict(benchmark=row["benchmark"], question_id=row["question_id"], source_id=row["source_id"],
                     condition=condition, state=state_id, task=task, key=key, label=label)
        self.links.add(digest(group), group)
        return result

    @torch.inference_mode()
    def forward(self, encodings, boundary, state):
        reader = self.reader
        args = {}
        if reader.ga:
            args["fastlora_weights"] = (move(state["weights"], reader.model.device)
                                        if state and "weights" in state else reader.zeros)
        scores, counts = [], []
        for values in encodings:
            ids = torch.tensor([values], device=reader.model.device)
            logits = reader.model(input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=False, **args).logits
            logits = logits.reshape(1, len(values), -1)[:, boundary-1:-1].float()
            token_logp = logits.log_softmax(-1).gather(-1, ids[:, boundary:, None])
            scores.append(token_logp.sum().item())
            counts.append(len(values)-boundary)
        return scores, counts


def read_fq(reader, rows, sources, method):
    from .run import jobs
    scores = Likelihood(reader)
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["source_id"]].append(row)

    def reads(group, condition, state=None, source=None):
        reader.read([(row, condition, source, False) for row in group], state)
        for row in group:
            if not row.get("options"):
                continue
            # No fictional_qa task YAML is present in the pinned harness. Use explicit
            # likelihoods with the released prefix and candidates, then label them as such.
            candidates = [" " + item for item in row["options"]]
            scores.score(row, row["rank_prefix"].rstrip(), candidates, row["label"], condition,
                         state=state, source=source)
        for rotation in range(4):
            rotated = [(dict(row, options=row["options"][rotation:] + row["options"][:rotation]),
                        f"{condition}:rot{rotation}", source, True)
                       for row in group if row.get("options")]
            reader.read(rotated, state)

    for sid, group in grouped.items():
        if method == "base":
            reads(group, "Base")
            reads(group, "ICL", source=sources[sid])
        else:
            state = reader.write(sources[sid])
            reads(group, "GA", state=state)
            wrong = reader.write(sources[group[0]["mismatch"]])
            reads(group, "GA-mismatch", state=wrong)
