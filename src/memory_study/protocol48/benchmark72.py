"""Freeze seed-42, released-benchmark cohorts for the December study."""
import argparse
import json
import random
import re
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

from .cohorts import table, unique
from .store import CONFIG, ROOT, RUN, canonical, digest, freeze, read_jsonl, sha, snapshot


STUDY = ROOT / "runs/benchmark72"
SEED = 42
RELEASED = ("qasper", "multifieldqa_en", "fictionalqa")
CAPABILITY = ("platinum", "ifeval", "mmlu_pro")


def write_json(path, value):
    from .store import atomic

    atomic(path, (canonical(value) + "\n").encode(), immutable=True)


def source(source_id, text):
    return dict(source_id=source_id, source_hash=sha(text.encode()), text=text)


def save(name, sources, queries, **provenance):
    sources = sorted(sources, key=lambda r: r["source_id"])
    queries = sorted(queries, key=lambda r: r["question_id"])
    unique(sources, "source_id")
    unique(queries, "question_id")
    folder = STUDY / "manifests" / name
    freeze(folder / "writer/sources.jsonl", sources)
    freeze(folder / "evaluator/queries.jsonl", queries)
    write_json(folder / "manifest.json", dict(
        seed=SEED, cohort=name, source_count=len(sources), question_count=len(queries),
        source_hash=digest(sources), query_hash=digest(queries),
        selected_ids=[r["question_id"] for r in queries], **provenance))
    print(name, len(sources), len(queries), flush=True)


def official_qasper():
    location = ROOT / ".cache/study_data/natural"
    files = ("qasper-test-and-evaluator-v0.3.tgz", "qasper-train-dev-v0.3.tgz")
    papers = {}
    for filename in files:
        with tarfile.open(location / filename) as archive:
            for member in archive.getmembers():
                if member.name.endswith("-v0.3.json"):
                    papers.update(json.load(archive.extractfile(member)))
    return papers


def qasper_titles(sources):
    papers = official_qasper()
    paragraphs = defaultdict(set)
    norm = lambda text: " ".join(text.split())
    for key, paper in papers.items():
        for section in paper["full_text"]:
            for text in section["paragraphs"]:
                flat = norm(text)
                if len(flat) >= 100:
                    paragraphs[flat[:100]].add(key)
    metadata = {}
    for item in sources:
        matches = Counter()
        for paragraph in item["text"].splitlines():
            for key in paragraphs.get(norm(paragraph)[:100], ()):
                matches[key] += 1
        if not matches:
            raise ValueError(f"No official Qasper paper match for {item['source_id']}")
        (key, count), *rest = matches.most_common(2)
        if rest and rest[0][1] == count:
            raise ValueError(f"Ambiguous original Qasper paper: {item['source_id']}")
        metadata[item["source_id"]] = {"title": papers[key]["title"], "paper_id": key}
    return metadata


def longbench():
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(snapshot("base"), local_files_only=True)
    for name in RELEASED[:2]:
        folder = RUN / "manifests" / name
        sources = read_jsonl(folder / "writer/sources.jsonl")
        rows = read_jsonl(folder / "evaluator/queries.jsonl")
        save(name, sources, rows, revision=CONFIG["longbench"]["revision"], split="test",
             configuration=name, selection="all official LongBench v1 examples")
        sizes = {r["source_id"]: len(tokenizer.encode(r["text"], add_special_tokens=False)) for r in sources}
        if name == "qasper":
            titles = qasper_titles(sources)
            ordered = sorted(sizes, key=lambda k: (sizes[k], k))
            by_paper = {}
            for sid in sorted(sizes):
                by_paper.setdefault(titles[sid]["paper_id"], sid)
            chosen = random.Random(SEED).sample(sorted(by_paper), 32)
            groups = [[by_paper[k] for k in chosen[i:i + 4]] for i in range(0, 32, 4)]
            anchor_ids = [ordered[round(i * (len(ordered) - 1) / 5)] for i in range(6)]
            write_json(STUDY / "manifests/qasper/design.json", dict(
                titles=titles, source_tokens=sizes, collections=groups, anchors=anchor_ids,
                entigraph_anchors=[anchor_ids[0], anchor_ids[2]], seed=SEED,
                entropy="Seeded collections and six evenly spaced source-length quantiles"))
        else:
            write_json(STUDY / "manifests/multifieldqa_en/source_tokens.json", sizes)


def fictionalqa():
    sources, queries, events, sizes = fictionalqa_rows()
    save("fictionalqa", sources, queries, revision=CONFIG["fictionalqa"]["revision"], split="train",
         configuration="gend_mcq_w_grades_03-01-26", events=events,
         source_tokens={"fictionalqa/" + d: n for d, n in sizes.items()},
         selection="released dedup roots, blind <=0.25, informed ==1; prioritize events with >=2 eligible questions in one document")


def fictionalqa_rows(excluded_events=(), count=64):
    from transformers import AutoTokenizer

    bank = snapshot("fictionalqa", "datasets")
    def component(name):
        return table(next((bank / name).glob("*.parquet")))

    documents = unique(component("fictions"), "fiction_id")
    qa = unique(component("fict_qa"), "question_id")
    eligible = defaultdict(lambda: defaultdict(list))
    for released in component("gend_mcq_w_grades_03-01-26"):
        qid = released["question_id"]
        q = qa[qid]
        if q["duplicate_root"] != qid or released["blind_grade_avg"] > .25 or released["informed_grade_avg"] != 1:
            continue
        doc = documents[released["fiction_id"]]
        if any(q[key] != doc[key] or q[key] != released[key] for key in ("event_id", "fiction_id")):
            raise ValueError("FictionalQA release join mismatch")
        options = released["topk_choices"]
        if len(options) != 4 or len({x.strip() for x in options}) != 4 or options[released["target_idx"]] != released["target"]:
            raise ValueError(f"Invalid released choice set {qid}")
        eligible[doc["event_id"]][doc["fiction_id"]].append((qid, q, released))
    rng = random.Random(SEED)
    rich = sorted(e for e, docs in eligible.items() if any(len(q) >= 2 for q in docs.values()))
    other = sorted(set(eligible) - set(rich))
    rng.shuffle(rich)
    rng.shuffle(other)
    events = [event for event in rich + other if event not in excluded_events][:count]
    chosen = {}
    for event in events:
        candidates = eligible[event]
        pool = sorted(d for d, q in candidates.items() if len(q) >= 2) or sorted(candidates)
        chosen[event] = rng.choice(pool)
    tokenizer = AutoTokenizer.from_pretrained(snapshot("base"), local_files_only=True)
    sizes = {d: len(tokenizer.encode(documents[d]["fiction"], add_special_tokens=False))
             for d in chosen.values()}
    sources = [source("fictionalqa/" + d, documents[d]["fiction"]) for d in chosen.values()]
    queries = []
    by_event = {e: sorted(eligible[e][d]) for e, d in chosen.items()}
    for offset in range(max(map(len, by_event.values()))):
        for event in events:
            if offset >= len(by_event[event]) or len(queries) >= 300:
                continue
            qid, question, released = by_event[event][offset]
            d = chosen[event]
            mismatch = min((o for o in sizes if o != d), key=lambda o: (abs(sizes[o] - sizes[d]), o))
            opts = list(released["topk_choices"])
            rng.shuffle(opts)
            queries.append(dict(source_id="fictionalqa/" + d, question_id=qid, event=event,
                                benchmark="fictionalqa", question=question["question"], limit=128,
                                answers=list(dict.fromkeys((question["natural_answer"], question["span_answer"], released["target"]))),
                                options=opts, label=opts.index(released["target"]),
                                mismatch="fictionalqa/" + mismatch))
    return sources, queries, events, sizes


def musique():
    path = ROOT / ".cache/study_data/natural/musique/musique_ans_v1.0_dev.jsonl"
    eligible = sorted((r for r in read_jsonl(path) if r["id"].startswith("2hop") and r["answerable"]),
                      key=lambda r: r["id"])
    source_rows, queries = musique_rows(random.Random(SEED).sample(eligible, 64))
    save("musique", source_rows, queries, revision=sha(path.read_bytes()), split="dev",
         configuration="MuSiQue-Ans v1.0", selection="64 original answerable two-hop dev instances; seeded article-title partition")


def musique_rows(selected):
    source_rows, queries = [], []
    for row in selected:
        item = "musique/" + row["id"]
        paragraphs = row["paragraphs"]
        groups = defaultdict(list)
        for part in paragraphs:
            groups[part["title"]].append(part)
        order = sorted(groups)
        random.Random(f"{SEED}:{item}").shuffle(order)
        a, b = [], []
        for name in order:
            target = a if len(a) <= len(b) else b
            target.extend(groups[name])
        def passage(p):
            return p["title"] + "\n" + p["paragraph_text"]
        def render(ps):
            return "\n\n".join(passage(p) for p in sorted(ps, key=lambda p: p["idx"]))
        for suffix, parts in (("", paragraphs), ("/A", a), ("/B", b)):
            source_rows.append(source(item + suffix, render(parts)))
        a_ids = {p["idx"] for p in a}
        decomp = row["question_decomposition"]
        support_ids = {hop["paragraph_support_idx"] for hop in decomp}
        evidence = render([p for p in paragraphs if p["idx"] in support_ids])
        metadata = dict(benchmark="musique", episode=item, source_id=item, evidence=evidence,
                        cross_group=bool(support_ids & a_ids) and not support_ids <= a_ids, limit=128)
        queries.append(dict(metadata, question_id=item + "/joint", role="joint",
                            question=row["question"], answers=[row["answer"], *row["answer_aliases"]]))
        for index, hop in enumerate(decomp):
            question = re.sub(r"#(\d+)", lambda m: decomp[int(m[1])-1]["answer"], hop["question"])
            queries.append(dict(metadata, question_id=f"{item}/hop{index+1}", role=f"hop{index+1}",
                                question=question, answers=[hop["answer"]]))
    return source_rows, queries


def preservation():
    from .preservation import load_functions

    prior = read_jsonl(RUN / "manifests/preservation/evaluator/queries.jsonl")
    selected = []
    for bench in CAPABILITY[:2]:
        eligible = sorted((r for r in prior if r["benchmark"] == bench), key=lambda r: r["question_id"])
        selected.extend(random.Random(SEED).sample(eligible, 300))
    root = ROOT / "third_party/mmlu_pro"
    fmt = load_functions(root / "evaluate_from_local.py", ("format_cot_example",))["format_cot_example"]
    fmt.__globals__["choices"] = "ABCDEFGHIJ"
    initial = (root / "cot_prompt_lib/initial_prompt.txt").read_text()
    files = snapshot("mmlu_pro", "datasets") / "data"
    validation = defaultdict(list)
    tests = defaultdict(list)
    for row in table(next(files.glob("validation-*.parquet"))):
        validation[row["category"]].append(row)
    for row in table(next(files.glob("test-*.parquet"))):
        tests[row["category"]].append(row)
    rng = random.Random(SEED)
    for subject, group in sorted(tests.items()):
        demos = validation[subject]
        if len(demos) != 5:
            raise ValueError(f"MMLU-Pro expected five validation demonstrations for {subject}")
        prefix = initial.replace("{$}", subject) + "\n" + "".join(fmt(r, True) for r in demos)
        for row in rng.sample(sorted(group, key=lambda r: r["question_id"]), 21):
            number = row["question_id"]
            selected.append(dict(source_id=None, question_id=f"mmlu_pro/{subject}/{number}",
                                 question=prefix + fmt(row, False), official_id=number, category=subject,
                                 benchmark="mmlu_pro", answers=[row["answer"]], limit=1024))
    if Counter(r["benchmark"] for r in selected) != {"mmlu_pro": 294, "ifeval": 300, "platinum": 300}:
        raise ValueError("Unexpected capability sample counts")
    save("preservation", [], selected,
         revision={k: CONFIG.get(k, {}).get("revision") for k in CAPABILITY},
         split="original evaluation splits", configuration="official pinned prompts and scoring",
         selection="seed 42 after sorting stable IDs; MMLU-Pro stratified 21 per subject",
         original_prompt_manifest=json.loads((RUN / "manifests/preservation/manifest.json").read_text())["query_manifest"])


def inventories():
    root = STUDY / "manifests"
    sources = {name: read_jsonl(root / name / "writer/sources.jsonl")
               for name in (*RELEASED, "musique")}
    by_id = {r["source_id"]: r for cohort in sources.values() for r in cohort}
    design = json.loads((root / "qasper/design.json").read_text())
    order = list(dict.fromkeys(design["anchors"] + sum(design["collections"][:2], [])))
    queues = {k: sorted(values, key=lambda r: (len(r["text"]), r["source_id"]))
              for k, values in sources.items()}
    for batch in range(max(map(len, queues.values()))):
        for name in ("fictionalqa", "multifieldqa_en", "musique", "qasper"):
            if batch < len(queues[name]):
                order.append(queues[name][batch]["source_id"])
    lift = list(dict.fromkeys(order))
    entigraph_episodes = [r["source_id"] for r in queues["musique"] if r["source_id"].count("/") == 1][:4]
    # Length-defined pilot cohorts are frozen without reading model scores.
    entigraph = list(dict.fromkeys(
        [r["source_id"] for k in RELEASED for r in queues[k][:4]]
        + design["entigraph_anchors"] + design["collections"][0]
        + [eid + suffix for eid in entigraph_episodes for suffix in ("", "/A", "/B")]
    ))
    for method, items in (("lift", lift), ("entigraph", entigraph)):
        freeze(root / f"{method}_sources.jsonl", [by_id[sid] for sid in items])
        print(method, "teacher sources", len(items), flush=True)
    freeze_pilot_mismatch()


def freeze_pilot_mismatch():
    root = STUDY / "manifests"
    pilot = sorted(r["source_id"] for r in read_jsonl(root / "entigraph_sources.jsonl")
                   if r["source_id"].startswith("fictionalqa/"))
    meta = json.loads((root / "fictionalqa/manifest.json").read_text())
    sizes = meta["source_tokens"]
    links = {key: min((other for other in pilot if other != key),
                      key=lambda other: (abs(sizes[other] - sizes[key]), other)) for key in pilot}
    write_json(root / "fictionalqa/entigraph_pilot_mismatch.json", links)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohorts", choices=("longbench", "fictionalqa", "musique", "preservation",
                                           "inventories", "freeze_pilot_mismatch"), nargs="+")
    for name in parser.parse_args().cohorts:
        globals()[name]()
