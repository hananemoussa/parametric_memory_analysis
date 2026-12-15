"""Assemble source QA from compatible, byte-identical paragraph corpora."""
import argparse
from collections import Counter, defaultdict

from .benchmark72 import STUDY
from .store import RUN, Records, digest, read_jsonl, sha
from .synthesis import lift_paragraphs


def writer_sources():
    manifest = STUDY / "manifests"
    paths = ("lift_sources.jsonl", "lift_revision_sources.jsonl", "lift_dated_sources.jsonl")
    return {row["source_hash"]: row for name in paths if (manifest / name).is_file()
            for row in read_jsonl(manifest / name)}


def reuse(allow_write=False):
    docs = writer_sources()
    index = Records(RUN / "synthesis/lift_index.sqlite")
    corpus = Records(RUN / "synthesis/lift.sqlite")
    try:
        refs = {row["source_hash"]: row["key"] for row in index.rows() if row["source_hash"] in docs}
        selected = set(refs.values())
        saved = {row["key"]: row for row in corpus.rows() if row["key"] in selected and row["status"] == "COMPLETE"}
        recipes = {row.get("base_recipe", row["recipe"]) for row in saved.values()}
        if len(recipes) != 1:
            raise ValueError("The completed source corpora do not share one verified LIFT base recipe")
        base_recipe = recipes.pop()
        donors = {}
        for source_hash, key in sorted(refs.items()):
            record = saved.get(key)
            if not record or record["source_hash"] != source_hash:
                continue
            by_paragraph = defaultdict(list)
            for sentence in record["sentences"]:
                by_paragraph[sentence["paragraph"]].append(sentence)
            for i, paragraph in enumerate(lift_paragraphs(docs[source_hash]["text"])):
                group = by_paragraph.get(i, ())
                if group and all(s["pairs"] and 0 <= s["span"][0] < s["span"][1] <= len(paragraph) for s in group):
                    donors.setdefault(paragraph, (key, group))

        counts = Counter()
        for source_hash, doc in docs.items():
            if source_hash in refs:
                continue
            paragraphs = lift_paragraphs(doc["text"])
            if not paragraphs or any(p not in donors for p in paragraphs):
                continue
            if sha(doc["text"].encode()) != source_hash:
                raise ValueError("Frozen source checksum mismatch")
            keys = [donors[p][0] for p in paragraphs]
            sentences = [dict(row, paragraph=i) for i, paragraph in enumerate(paragraphs)
                         for row in donors[paragraph][1]]
            role = doc["source_id"].split("/", 1)[0]
            if role == "musique" and doc["source_id"].count("/") == 1:
                role += "/joint"
            if allow_write:
                if index.get(source_hash):
                    continue
                recipe = digest([base_recipe, "identical-paragraph-reuse-v1", keys])
                key = digest(dict(source=source_hash, recipe=recipe))
                corpus.add(key, dict(key=key, source_hash=source_hash, recipe=recipe, base_recipe=base_recipe,
                                     status="COMPLETE", pairs=sum(len(row["pairs"]) for row in sentences),
                                     sentences=sentences, missing_sentences=0, reused_paragraph_donors=keys))
                if index.add(source_hash, dict(key=key, source_hash=source_hash, recipe=recipe))["key"] != key:
                    continue
            counts[role] += 1
        return counts
    finally:
        index.db.close()
        corpus.db.close()


def pending_inventory(inventory, ready, anchors):
    """Generate missing MuSiQue partitions first and assemble eligible joints from them."""
    by_id = {doc["source_id"]: doc for doc in inventory}
    deferred, complement = set(), set()
    for sid, joint in by_id.items():
        if not sid.startswith("musique/") or sid.count("/") != 1:
            continue
        a, b = (by_id.get(sid + suffix) for suffix in ("/A", "/B"))
        if not a or not b:
            continue
        parts = lift_paragraphs(a["text"]) + lift_paragraphs(b["text"])
        if Counter(lift_paragraphs(joint["text"])) != Counter(parts):
            continue
        if joint["source_hash"] not in ready:
            deferred.add(joint["source_hash"])
        if (a["source_hash"] in ready) != (b["source_hash"] in ready):
            complement.add(b["source_hash"] if a["source_hash"] in ready else a["source_hash"])
    missing = [doc for doc in inventory if doc["source_hash"] not in ready]
    remaining = [doc for doc in missing if doc["source_hash"] not in deferred] or missing
    return sorted(remaining, key=lambda doc: (doc["source_id"] not in anchors,
                  doc["source_hash"] not in complement, len(doc["text"]), doc["source_id"]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--apply", action="store_true")
    args = cli.parse_args()
    counts = reuse(args.apply)
    print("Published" if args.apply else "Eligible", sum(counts.values()), dict(sorted(counts.items())), flush=True)
