"""Freeze the December benchmark cohorts."""
import argparse
import json
import random
from concurrent.futures import ProcessPoolExecutor

from .benchmark72 import SEED, STUDY, fictionalqa_rows, musique_rows, save, write_json
from .benchmark72_composition import design, qasper_cohort
from .benchmark72_write import index
from .benchmark72_derived import assemble, work
from .benchmark72_run import group, load
from .store import ROOT, Records, digest, read_jsonl, sha


def counterfactual(workers):
    _, original = load("fictionalqa")
    exclude = {row["event"] for row in original}
    sources, queries, events, _ = fictionalqa_rows(exclude, count=64)
    if not events or not exclude.isdisjoint(events):
        raise ValueError("Could not identify independent reserve FictionalQA events")
    by_source = group(queries, "source_id")
    jobs = [("counterfactual", doc, by_source[doc["source_id"]]) for doc in sources]
    destination = STUDY / "progress16/counterfactual_construction.sqlite"
    store = Records(destination)

    def key(job):
        return digest([job[1]["source_hash"], [row["question_id"] for row in job[2]]])

    pending = [job for job in jobs if store.get(key(job)) is None]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for job, (_, _, outputs) in zip(pending, pool.map(work, pending)):
            store.add(key(job), {"outputs": outputs})
    done = [(doc, queries, store.get(key(job))["outputs"]) for job in jobs for _, doc, queries in (job,)]
    store.db.close()
    assemble("counterfactual", done, cohort="counterfactual_extra", dated=False)
    print(f"Validated {sum(bool(outputs) for _, _, outputs in done)}/{len(jobs)} reserve events.", flush=True)


def musique():
    _, original = load("musique")
    excluded = {row["episode"] for row in original}
    path = ROOT / ".cache/study_data/natural/musique/musique_ans_v1.0_dev.jsonl"
    eligible = sorted((row for row in read_jsonl(path) if row["id"].startswith("2hop")
                       and row["answerable"] and f'musique/{row["id"]}' not in excluded),
                      key=lambda row: row["id"])
    sources, rows = musique_rows(random.Random(SEED).sample(eligible, 96))
    save("musique_extra", [row for row in sources if row["source_id"].count("/") == 1], rows,
         revision=sha(path.read_bytes()), split="dev", configuration="MuSiQue-Ans v1.0",
         selection="96 additional two-hop dev episodes sampled with seed 42 from the remainder of the frozen cohort")


def qasper():
    sources, rows = load("qasper")
    original = design()
    titles = original["titles"]
    used = {titles[sid]["paper_id"] for collection in original["collections"] for sid in collection}
    path = STUDY / "manifests/qasper_composition_extra/design.json"
    if path.exists():
        layout = json.loads(path.read_text())
        collections = layout["collections"]
    else:
        available = {method: index(method) for method in ("lift", "pd")}
        papers = {}
        for sid in sorted(titles):
            paper = titles[sid]["paper_id"]
            if paper in used or sid not in sources:
                continue
            if all(((sources[sid]["source_hash"],), None) in values for values in available.values()):
                papers.setdefault(paper, sid)
        reserve = random.Random(SEED).sample(sorted(papers.values()), 16)
        four = [reserve[i:i+4] for i in range(0, len(reserve), 4)]
        eight = [original["collections"][i] + original["collections"][i+1] for i in (0, 2)]
        collections = four + eight
        layout = dict(collections=collections, reserve=len(four), pilot=len(eight), seed=SEED)
        write_json(path, layout)
    qasper_cohort("qasper_composition_extra", sources, rows, titles, collections,
                 [(2,4)] * layout["reserve"] + [(8,)] * layout["pilot"])


QASPER_MATCHED = "qasper_composition_matched"


def qasper_matched():
    """Extend each frozen four-paper collection with four distinct distractor papers."""
    sources, rows = load("qasper")
    original = design()
    titles = original["titles"]
    collections = original["collections"]
    queries = group(rows, "source_id")
    excluded = {titles[sid]["paper_id"] for collection in collections for sid in collection}
    old_extra = json.loads((STUDY / "manifests/qasper_composition_extra/design.json").read_text())
    excluded.update(titles[sid]["paper_id"] for collection in old_extra["collections"] for sid in collection)
    ready = [index(method) for method in ("lift", "pd")]
    candidates = {}
    for sid, paper in sorted(titles.items()):
        if paper["paper_id"] not in excluded and sid in queries:
            key = ((sources[sid]["source_hash"],), None)
            if all(key in entries for entries in ready):
                candidates.setdefault(paper["paper_id"], sid)
    selected = random.Random(SEED).sample(sorted(candidates), 4 * len(collections))
    extra = [[candidates[pid] for pid in selected[i:i+4]] for i in range(0, len(selected), 4)]
    expanded = [prefix + suffix for prefix, suffix in zip(collections, extra)]
    source_subset = {sid for collection in expanded for sid in collection}
    _, reference = load("qasper_composition")
    matched = [
        dict(r, question_id=f'qasper-composition-matched/{r["collection"]}/8/{r["source_question"]}',
             load_size=8, role="8-papers")
        for r in reference if r["load_size"] == 4
    ]
    if len(matched) != 42 or len(expanded) != 8 or len(source_subset) != 64:
        raise ValueError("Expected eight disjoint collections and the same 42 questions as at four papers")
    write_json(STUDY / "manifests" / QASPER_MATCHED / "design.json",
               dict(collections=expanded, original_collections=collections, seed=SEED,
                    anchor_questions=len(matched), added_papers=len(selected)))
    save(QASPER_MATCHED, [sources[s] for s in source_subset], matched,
         revision=json.loads((STUDY / "manifests/qasper/manifest.json").read_text())["revision"],
         split="test", configuration="The same 42 original four-paper questions after adding four papers to each collection",
         selection="seed 42 across disjoint released papers with cached LIFT and PD single-paper adapters")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", nargs="?", default="counterfactual", choices=("counterfactual", "musique", "qasper", "qasper-matched"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if args.cohort == "counterfactual":
        counterfactual(args.workers)
    elif args.cohort == "musique":
        musique()
    elif args.cohort == "qasper":
        qasper()
    else:
        qasper_matched()
