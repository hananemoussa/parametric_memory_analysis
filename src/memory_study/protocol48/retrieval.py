"""Deterministic, known-source BM25 and E5 retrieval at 1024 Mistral tokens."""
import re
from pathlib import Path

import torch

from .store import CONFIG, ROOT, RUN, Records, digest, sha, snapshot


class Retrieval:
    def __init__(self, tokenizer):
        import sys
        sys.path.insert(0, str(ROOT / "third_party/rank_bm25"))
        try:
            from rank_bm25 import BM25Okapi
        finally:
            sys.path.pop(0)
        from transformers import AutoModel, AutoTokenizer
        self.bm25_class = BM25Okapi
        self.tok = tokenizer
        path = snapshot("e5")
        self.e5_tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.e5 = AutoModel.from_pretrained(path, torch_dtype=torch.float32, local_files_only=True).cuda().eval()
        self.state = Records(RUN / "retrieval/cache.sqlite")
        self.code = sha(Path(__file__).read_bytes())
        self.index = None

    def pieces(self, text):
        ids = self.tok.encode(text, add_special_tokens=False)
        def passed(start, end):
            payload = self.tok.decode(ids[start:end], skip_special_tokens=False)
            if len(self.e5_tok.encode("passage: " + payload)) <= 512:
                yield dict(id=f"{start}:{end}", start=start, end=end, text=payload)
            else:
                middle = start + (end - start)//2
                if middle == start:
                    raise ValueError("Single token exceeds E5 passage limit")
                yield from passed(start, middle)
                yield from passed(middle, end)
        return [chunk for start in range(0, len(ids), 256)
                for chunk in passed(start, min(start+256, len(ids)))]

    @torch.inference_mode()
    def embeddings(self, strings):
        result = []
        for start in range(0, len(strings), 16):
            pieces = strings[start:start+16]
            inputs = self.e5_tok(pieces, padding=True, return_tensors="pt", truncation=False).to("cuda")
            if inputs.input_ids.shape[-1] > 512:
                raise ValueError("E5 serialized input exceeds 512")
            output = self.e5(**inputs).last_hidden_state
            mask = inputs.attention_mask
            pooled = (output * mask[..., None]).sum(1) / mask.sum(1)[..., None]
            result.append(torch.nn.functional.normalize(pooled, dim=-1))
        return torch.cat(result)

    @staticmethod
    def words(text):
        return re.findall(r"\w+", text.casefold())

    def set_source(self, source):
        source_hash = sha(source.encode())
        pieces = self.pieces(source)
        if not pieces:
            raise ValueError("Empty retrieval source")
        key = digest(dict(source=source_hash, code=self.code, e5=CONFIG["e5"]))
        cached = self.state.get(key)
        if cached is None:
            encoded = self.embeddings(["passage: " + p["text"] for p in pieces]).cpu()
            self.state.add(key, dict(index_key=key, source_hash=source_hash, pieces=pieces, embeddings=encoded.tolist()))
        else:
            encoded = torch.tensor(cached["embeddings"], dtype=torch.float32)
        bm25 = self.bm25_class([self.words(p["text"]) for p in pieces], k1=1.5, b=.75, epsilon=.25)
        self.index = (key, pieces, bm25, encoded.cuda())

    def get(self, query, retriever):
        key, pieces, bm25, encoded = self.index
        k = digest(dict(index=key, budget=1024, query=query, retriever=retriever, code=self.code))
        found = self.state.get(k)
        if found is not None:
            return found
        if retriever == "BM25":
            similarities = bm25.get_scores(self.words(query)).tolist()
        else:
            if len(self.e5_tok.encode("query: " + query)) > 512:
                return dict(status="BLOCKED", key=k, reason="E5 query exceeds 512 tokens")
            similarities = (encoded @ self.embeddings(["query: " + query])[0]).cpu().tolist()
        ranks = sorted(range(len(pieces)), key=lambda i: (-similarities[i], pieces[i]["start"]))
        selected = []
        def serialize(items):
            text = "\n\n".join(chunk["text"] for chunk in sorted(items, key=lambda part: part["start"]))
            return text, len(self.tok.encode(text, add_special_tokens=False))
        for i in ranks:
            item = dict(pieces[i], score=similarities[i])
            if serialize(selected + [item])[1] <= 1024:
                selected.append(item)
                continue
            ids = self.tok.encode(item["text"], add_special_tokens=False)
            for keep in range(min(1024 - serialize(selected)[1], len(ids) - 1), 0, -1):
                shortened = dict(item, text=self.tok.decode(ids[:keep], skip_special_tokens=False),
                                   trimmed_to_tokens=keep)
                if serialize(selected + [shortened])[1] <= 1024:
                    selected.append(shortened)
                    break
            break
        text, tokens = serialize(selected)
        return self.state.add(k, dict(key=k, status="COMPLETE", index=key, chunks=selected,
                                     supplied=text, supplied_tokens=tokens))


def read(reader, rows, sources, method):
    from collections import defaultdict
    from .run import jobs
    retrieval = Retrieval(reader.tok)
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["source_id"]].append(row)
    for sid, group in grouped.items():
        retrieval.set_source(sources[sid])
        state = reader.write(sources[sid]) if method == "ga" else None
        prefix = "GA" if method == "ga" else "Base"
        pending = []
        for row in group:
            for name in ("BM25", "E5"):
                result = retrieval.get(row["question"], name)
                if result["status"] == "COMPLETE":
                    pending.extend(jobs([dict(row,retrieval_key=result["key"])], f"{prefix}+{name}", result["supplied"]))
        reader.read(pending, state)
