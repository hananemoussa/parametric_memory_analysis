"""Freeze source-only documents and separate evaluation manifests."""
import argparse
import json
import zipfile
from collections import defaultdict

from .store import (CONFIG, ROOT, RUN, atomic, canonical, digest, freeze, read_jsonl,
                    seed_hash, sha, snapshot)


class Cohort:
    def __init__(self):
        self.sources = {}
        self.queries = []

    def source(self, source_id, text):
        if "\r" in text or not text.strip():
            raise ValueError(f"Invalid LF source {source_id}")
        previous = self.sources.setdefault(source_id, text)
        if previous != text:
            raise ValueError(f"Conflicting bytes for source {source_id}")
        return source_id

    def add(self, source_id, question_id, question, answers, limit, **metadata):
        self.queries.append(dict(source_id=source_id, question_id=question_id,
                                 question=question, answers=answers, limit=limit, **metadata))

    def save(self, name, metadata):
        directory = RUN / "manifests" / name
        queries = sorted(self.queries, key=lambda row: (row.get("priority", 0), row["question_id"]))
        if len({row["question_id"] for row in queries}) != len(queries):
            raise ValueError("Duplicate question ID")
        sources = [{"source_id": key, "source_hash": sha(text.encode()), "text": text}
                   for key, text in sorted(self.sources.items())]
        freeze(directory / "writer/sources.jsonl", sources)
        freeze(directory / "evaluator/queries.jsonl", queries)
        record = dict(metadata, cohort=name, source_count=len(sources), question_count=len(queries),
                      source_manifest=digest(sources), query_manifest=digest(queries))
        atomic(directory / "manifest.json", (canonical(record) + "\n").encode(), immutable=True)
        return record


def choose_options(question_id, answer, alternatives, mandatory=()):
    mandatory = tuple(dict.fromkeys(mandatory))
    others = set(alternatives) - {answer, *mandatory}
    others = sorted(others, key=lambda name: (seed_hash("controlled-mc-choose", question_id, name), name))
    values = [answer, *mandatory, *others[:3 - len(mandatory)]]
    if len(set(values)) != 4:
        return []
    return sorted(values, key=lambda name: (seed_hash("controlled-mc-order", question_id, name), name))


class World:
    def __init__(self, number):
        self.number = number
        self.names = {}

    def name(self, namespace, key):
        key = f"{self.number}/{key}"
        identity = (namespace, key)
        if identity in self.names:
            return self.names[identity]
        attempt = 0
        while True:
            suffix = f"|retry{attempt}" if attempt else ""
            data = seed_hash(namespace, key + suffix)
            syllables = ("bdfghjklmnprstvz", "aeiou")
            name = "".join(syllables[i % 2][b % len(syllables[i % 2])]
                           for i, b in enumerate(data[:12])).capitalize()
            if name not in self.names.values():
                self.names[identity] = name
                return name
            attempt += 1


def c1(cohort, world):
    from datetime import date
    for episode in range(4):
        prefix = f"c1/{world.number}/{episode}"
        names, places, dates = [], [], []
        for i in range(8):
            key = f"{episode}/{i}"
            names.append(world.name("c1-project", key))
            places.append(world.name("c1-location", key))
            identity = f"{world.number}/{key}"
            values = [offset + int.from_bytes(seed_hash(f"date-{field}", identity), "big") % modulus
                      for field, offset, modulus in [("year", 2040, 30), ("month", 1, 12), ("day", 1, 28)]]
            dates.append(date(*values).isoformat())
        new_place = world.name("edit-location", episode)
        new_date = date.fromisoformat(dates[1]).replace(year=int(dates[1][:4]) + 1).isoformat()
        for variant in ("original", "location_edit", "year_edit"):
            loc = list(places)
            launch = list(dates)
            if variant == "location_edit":
                loc[0] = new_place
            if variant == "year_edit":
                launch[1] = new_date
            records = [f"Project {p} is headquartered in {l}. Its launch date is {d}."
                       for p, l, d in zip(names, loc, launch)]
            sid = cohort.source(f"{prefix}/{variant}", "\n".join(records))
            for i, project in enumerate(names):
                metadata = dict(world=world.number, episode=episode, variant=variant, index=i,
                                benchmark="c1", mismatch=f"c1/{world.number}/{(episode + 1) % 4}/original")
                types = [
                    ("location", loc[i], f"Where is Project {project} headquartered?",
                     f"What location serves as the headquarters of Project {project}?",
                     "Give only the location name.", places, (places[0], new_place) if i == 0 else ()),
                    ("date", launch[i], f"What is the exact launch date of Project {project}?",
                     f"On what date did Project {project} launch?", "Give only YYYY-MM-DD.", dates,
                     (dates[1], new_date) if i == 1 else ()),
                ]
                for field, answer, first, second, instruction, pool, pair in types:
                    shared = f"{prefix}/{i}/{field}"
                    for wording, question in enumerate((first, second)):
                        options = []
                        if pair:
                            options = choose_options(f"{shared}/{wording}", pair[0], pool, pair[1:])
                        cohort.add(sid, f"{sid}/{i}/{field}/{wording}", f"{question} {instruction}",
                                   [answer], 32, field=field, wording=wording, options=options,
                                   evidence=records[i], **metadata)
                if variant == "original":
                    cohort.add(sid, f"{sid}/{i}/year", f"In what year did Project {project} launch? Give only the four-digit year.",
                               [launch[i][:4]], 32, field="year", wording=0, **metadata)


def c4(cohort, world):
    for block in range(64):
        sid = f"c4/{world.number}/{block:02d}"
        indices = range(8 * block, 8 * block + 8)
        projects = [world.name("c4-project", i) for i in indices]
        stations = [world.name("c4-station", i) for i in indices]
        records = [f"Project {p} is assigned to station {s}." for p, s in zip(projects, stations)]
        cohort.source(sid, "\n".join(records))
        for i, project, station, record in zip(indices, projects, stations, records):
            for wording, question in enumerate((
                f"Which station is Project {project} assigned to?",
                f"What is the assigned station of Project {project}?",
            )):
                qid = f"c4/{world.number}/{i:03d}/{wording}"
                cohort.add(sid, qid, f"{question} Give only the station name.", [station], 32,
                           benchmark="c4", world=world.number, block=block, index=i, wording=wording,
                           options=choose_options(f"c4/{world.number}/{i:03d}", station, stations),
                           evidence=record)


def quality(cohort, tokenizer):
    path = ROOT / "third_party/quality/data/v1.0.1/QuALITY.v1.0.1.htmlstripped.dev"
    articles = {}
    questions = defaultdict(list)
    raw = read_jsonl(path)
    for row in raw:
        article_id = str(row["article_id"])
        source = f'{row["title"]}\n{row["author"]}\n\n{row["article"]}'
        if articles.setdefault(article_id, source) != source:
            raise ValueError("QuALITY article ID maps to different content")
        questions[article_id].extend(row["questions"])
    if sum(map(len, questions.values())) != 2086:
        raise ValueError("Unexpected QuALITY question count")
    lengths = {key: len(tokenizer.encode(text, add_special_tokens=False)) for key, text in articles.items()}
    ordered = sorted(articles, key=lambda key: (lengths[key], key))
    size, remainder = divmod(len(ordered), 3)
    anchors, shorter = [], []
    start = 0
    for group in range(3):
        stop = start + size + (group < remainder)
        band = ordered[start:stop]
        a, b = band[(len(band) - 1) // 3], band[2 * (len(band) - 1) // 3]
        if a == b:
            raise ValueError("QuALITY anchors collide")
        anchors.extend((a, b))
        shorter.append(a)
        start = stop
    order_audit = sorted((q["question_unique_id"] for group in questions.values() for q in group),
                         key=lambda qid: (seed_hash("quality-order-audit", qid), qid))[:100]
    for article_id in anchors:
        sid = cohort.source(f"quality/{article_id}", articles[article_id])
        for q in questions[article_id]:
            options = q["options"]
            label = int(q["gold_label"]) - 1
            if len(options) != 4 or label not in range(4):
                raise ValueError("Invalid QuALITY question")
            cohort.add(sid, q["question_unique_id"], q["question"], [options[label]], 8, options=options,
                       label=label, hard=bool(q["difficult"]), benchmark="quality",
                       priority=(article_id not in shorter) * 32768 + lengths[article_id],
                       rotation_audit=q["question_unique_id"] in order_audit)
    return dict(benchmark="quality", official_questions=2086, raw_articles=len(articles),
                source_data_sha=sha(path.read_bytes()), anchor_lengths={a: lengths[a] for a in anchors},
                priority_anchors=shorter, all_dev_rotation_audit_ids=order_audit)


def longbench(cohort, name):
    upstream = ROOT / "third_party/longbench/LongBench"
    paths = [upstream / p for p in ("config/dataset2prompt.json", "config/dataset2maxlen.json", "eval.py", "metrics.py")]
    template = json.loads(paths[0].read_text())[name]
    limit = json.loads(paths[1].read_text())[name]
    if template.count("{context}") != 1 or template.count("{input}") != 1:
        raise ValueError("Unexpected official template")
    if name == "qasper":
        closed = template.replace("Article: {context}\n\n ", "")
        closed = closed.replace("You are given a scientific article and a question.", "You are given a question about a scientific article.")
        closed = closed.replace("based on the information in the article", "based on what you know about the article")
        closed = closed.replace("based on the above article", "based on what you know about the article")
    else:
        closed = template.replace("Read the following text and answer briefly.\n\n{context}\n\n", "")
        closed = closed.replace("Now, answer", "Answer").replace("based on the above text", "based on what you know about the document")
    with zipfile.ZipFile(snapshot("longbench", "datasets") / "data.zip") as archive:
        rows = [json.loads(line) for line in archive.read(f"data/{name}.jsonl").splitlines()]
    if len(rows) != CONFIG["longbench"]["counts"][name]:
        raise ValueError(f"Unexpected {name} count")
    audit = sorted((str(row["_id"]) for row in rows), key=lambda qid: (seed_hash(name, qid), qid))[:50]
    for row in rows:
        context = row["context"].replace("\r\n", "\n").replace("\r", "\n")
        sid = cohort.source(f'{name}/{sha(context.encode())}', context)
        qid = str(row["_id"])
        cohort.add(sid, qid, row["input"], row["answers"], limit, benchmark=name, audit=qid in audit,
                   original_template=template, closed_template=closed)
    return dict(benchmark=name, official_questions=len(rows), revision=CONFIG["longbench"]["revision"],
                upstream_files={str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in paths},
                audit_ids=audit)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cohort", choices=("quality", "multifieldqa_en", "qasper", "controlled"))
    args = parser.parse_args()
    cohort = Cohort()
    if args.cohort == "quality":
        from transformers import AutoTokenizer
        metadata = quality(cohort, AutoTokenizer.from_pretrained(snapshot("base"), local_files_only=True))
    elif args.cohort == "controlled":
        for number in range(8):
            world = World(number)
            c1(cohort, world)
            c4(cohort, world)
        metadata = dict(benchmark="controlled", initial_worlds=[0, 1], initial_capacity=[8, 32, 128])
    else:
        metadata = longbench(cohort, args.cohort)
    metadata["generator_sha"] = sha(__import__("pathlib").Path(__file__).read_bytes())
    print(canonical(cohort.save(args.cohort, metadata)), flush=True)


if __name__ == "__main__":
    main()
