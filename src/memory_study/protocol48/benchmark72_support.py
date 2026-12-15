"""Check cached Qasper retrieval against the original annotated evidence."""
import json
import sqlite3
from collections import defaultdict

from .benchmark72 import STUDY, official_qasper
from .benchmark72_run import load
from .report import records
from .store import RUN, freeze


def normalized(text):
    return " ".join(text.casefold().split())


def main():
    sources, questions = load("qasper")
    identities = json.loads((STUDY / "manifests/qasper/design.json").read_text())["titles"]
    papers = official_qasper()
    evidence = {}
    for question in questions:
        sid, qid = question["source_id"], question["question_id"]
        original = papers[identities[sid]["paper_id"]]
        matches = [q for q in original["qas"] if normalized(q["question"]) == normalized(question["question"])]
        paragraphs = []
        source = normalized(sources[sid]["text"])
        for matched in matches:
            for annotation in matched["answers"]:
                snippets = [normalized(text) for text in annotation["answer"].get("evidence", []) if text.strip()]
                if snippets and all(text in source for text in snippets):
                    paragraphs.append(snippets)
        evidence[qid] = paragraphs
    links = defaultdict(dict)
    for path in (RUN / "observations").glob("*qasper*retrieval*.sqlite"):
        for row in records(path).values():
            key = row.get("retrieval_key")
            if key and row["benchmark"] == "qasper" and row["condition"].startswith("Base+"):
                links[row["question_id"]][row["condition"].removeprefix("Base+")] = key
    database = RUN / "retrieval/cache.sqlite"
    results = []
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as connection:
        for qid, by_method in sorted(links.items()):
            annotations = evidence[qid]
            for method, key in sorted(by_method.items()):
                row = connection.execute("select payload from records where key=?", (key,)).fetchone()
                if row is None:
                    continue
                supplied = normalized(json.loads(row[0])["supplied"])
                aligned = ("full-evidence" if any(all(span in supplied for span in group) for group in annotations)
                           else "partial-evidence" if any(span in supplied for group in annotations for span in group)
                           else "no-annotated-evidence" if annotations else "unverified")
                results.append(dict(question_id=qid, retriever=method, retrieval_key=key,
                                    evidence_status=aligned, reference_sets=len(annotations)))
    if not results:
        raise ValueError("Expected saved official Qasper retrieval results")
    freeze(STUDY / "manifests/qasper/evaluator/retrieval_support.jsonl", results)
    print(len(results), "cached retrieval cases checked", flush=True)


if __name__ == "__main__":
    main()
