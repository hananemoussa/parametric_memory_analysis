"""Additional frozen protocol cohorts."""
import argparse
import json
import re
from collections import Counter, defaultdict

from .data import Cohort, World, choose_options
from .store import CONFIG, RUN, digest, seed_hash, sha, snapshot


def table(path):
    import pyarrow.parquet as pq
    return pq.read_table(path).to_pylist()


def unique(rows, key):
    output = {row[key]: row for row in rows}
    if len(output) != len(rows):
        raise ValueError(f"Duplicate {key}")
    return output


def fictionalqa(cohort):
    from transformers import AutoTokenizer
    path = snapshot("fictionalqa", "datasets")
    groups = {name: table(next((path / name).glob("*.parquet"))) for name in
              ("fict_qa", "fictions", "joined_qa", "gend_mcq_w_grades_03-01-26")}
    fictions = unique(groups["fictions"], "fiction_id")
    grades = unique(groups["joined_qa"], "question_id")
    revised = unique(groups["gend_mcq_w_grades_03-01-26"], "question_id")
    questions = unique(groups["fict_qa"], "question_id")
    if (len(fictions), len(questions), len({r["event_id"] for r in fictions.values()})) != (1500, 7500, 100):
        raise ValueError("Unexpected FictionalQA counts")
    stages = Counter()
    eligible = []
    for qid, question in questions.items():
        fiction = fictions[question["fiction_id"]]
        grade = grades[qid]
        for row in (fiction, grade):
            if any(row[field] != question[field] for field in ("event_id", "fiction_id")):
                raise ValueError(f"FictionalQA failed join: {qid}")
        if grade["question"] != question["question"] or grade["fiction"] != fiction["fiction"]:
            raise ValueError(f"FictionalQA text differs in joined data: {qid}")
        stages["joined"] += 1
        if question["duplicate_root"] != qid:
            continue
        stages["unique"] += 1
        if grade["grade_blind"] != 0:
            continue
        stages["blind_zero"] += 1
        if grade["grade_informed"] != 1:
            continue
        stages["recall"] += 1
        mc = revised.get(qid)
        options = []
        label = None
        prefix = None
        if mc:
            if any(mc[field] != question[field] for field in ("event_id", "fiction_id")):
                raise ValueError(f"Revised MC failed join: {qid}")
            choice = mc["topk_choices"]
            index = mc["target_idx"]
            if (len(choice) == 4 and all(isinstance(v, str) and v.strip() for v in choice)
                    and len({v.strip() for v in choice}) == 4 and isinstance(index, int) and 0 <= index < 4
                    and choice[index] == mc["target"] and mc["blind_grade_avg"] <= .25
                    and mc["informed_grade_avg"] >= .75):
                if mc["input"] != f'Question: {question["question"]}\n\nAnswer: ':
                    raise ValueError(f"Revised MC question text differs: {qid}")
                options, label, prefix = choice, index, mc["input"]
                stages["paired"] += 1
        sid = cohort.source("fictionalqa/" + fiction["fiction_id"], fiction["fiction"])
        eligible.append((sid, qid, fiction, question, options, label, prefix))
    tokenizer = AutoTokenizer.from_pretrained(snapshot("base"), local_files_only=True)
    lengths = {sid: len(tokenizer.encode(text, add_special_tokens=False)) for sid, text in cohort.sources.items()}
    event_from_source = {sid: fiction["event_id"] for sid, _, fiction, *_ in eligible}
    mismatches = {}
    for sid, length in lengths.items():
        different = (s for s in lengths if event_from_source[s] != event_from_source[sid])
        mismatches[sid] = min(different, key=lambda s: (abs(lengths[s] - length), seed_hash("fq-mismatch", sid, s), s))
    audit = sorted((qid for _, qid, _, _, options, _, _ in eligible if options),
                   key=lambda qid: (seed_hash("fq-item-audit", qid), qid))[:100]
    for sid, qid, fiction, question, options, label, prefix in eligible:
        cohort.add(sid, qid, question["question"], [question["natural_answer"]], 128, benchmark="fictionalqa",
                   event=fiction["event_id"], style=fiction["style"], span_answer=question["span_answer"],
                   label=label, options=options, rank_prefix=prefix, audit=qid in audit, mismatch=mismatches[sid])
    return dict(benchmark="fictionalqa", counts=dict(stages), revision=CONFIG["fictionalqa"]["revision"],
                author_rank_yaml="absent in pinned harness", audit_ids=audit,
                mismatch_sha=digest(mismatches))


def order(cohort, world):
    for episode in range(4):
        root = f"c2/{world.number}/{episode}"
        projects = [world.name("c2-project", f"{episode}/{i}") for i in range(8)]
        places = [world.name("c2-location", f"{episode}/{i}") for i in range(8)]
        def text(project_id, value_id):
            return f"Project {projects[project_id]} currently operates in {places[value_id]}."
        for conflict in (True, False):
            variant = "conflict" if conflict else "nonconflict"
            sides = [dict(zip((0, 1, 2, 3), (0, 1, 2, 3))),
                     dict(zip((0 if conflict else 7, 4, 5, 6), (4, 5, 6, 7)))]
            sid_a = cohort.source(f"{root}/A", "\n".join(text(i, j) for i, j in sides[0].items()))
            sid_b = cohort.source(f"{root}/B-{variant}", "\n".join(text(i, j) for i, j in sides[1].items()))
            for sequence in ((0, 1), (1, 0)):
                direction = "AB" if sequence[0] == 0 else "BA"
                parts = [sid_a, sid_b]
                first, last = [parts[i] for i in sequence]
                for arrival in (1, 2):
                    first_values = sides[sequence[0]]
                    current = {**first_values, **sides[sequence[1]]} if arrival == 2 else first_values
                    for project, index in sorted(current.items()):
                        question = (
                            "The most recently received statement about a project is authoritative. "
                            f"Where does Project {projects[project]} currently operate? Give only the location name."
                        )
                        qid = f"{root}/{variant}/{direction}/{arrival}/{project}"
                        qseed = f"{root}/{variant}/{project}"
                        required = (places[4],) if project == 0 and conflict else ()
                        options = choose_options(qseed, places[0] if required else places[index], places, required)
                        cohort.add(first if arrival == 1 else last, qid, question, [places[index]], 32,
                                   benchmark="c2", world=world.number, episode=episode, variant=variant,
                                   direction=direction, arrival=arrival, index=project, parts=[first, last],
                                   first_answer=places[first_values[project]] if project in first_values else None,
                                   source_a=sid_a, source_b=sid_b, options=options)


def integration(cohort, world):
    for episode in range(4):
        root = f"c3/{world.number}/{episode}"
        chain = episode % 2 == 0
        projects = [world.name("c3-project", f"{episode}/{i}") for i in range(4)]
        left = [world.name("c3-component" if chain else "c3-station", f"{episode}/{i}") for i in range(4 if chain else 2)]
        vendors = [world.name("c3-vendor", f"{episode}/{i}") for i in range(4 if chain else 2)]
        if chain:
            a = [f"Project {p} uses component {c}." for p, c in zip(projects, left)]
            b = [f"Component {c} is supplied by vendor {v}." for c, v in zip(left, vendors)]
            joins = [(projects[i], left[i], vendors[i]) for i in range(4)]
        else:
            a = [f"Project {p} operates at station {left[i // 2]}." for i, p in enumerate(projects)]
            b = [f"Project {p} is supplied by vendor {vendors[i % 2]}." for i, p in enumerate(projects)]
            joins = [(p, left[i // 2], vendors[i % 2]) for i, p in enumerate(projects)]
        if len({(left_value, vendor) for _, left_value, vendor in joins}) != 4:
            raise ValueError("C3 nonunique join")
        def records(side, values):
            sid = f"{root}/{side}"
            ordered = sorted(enumerate(values), key=lambda row: seed_hash("c3-record-order", sid, row[0]))
            return cohort.source(sid, "\n".join(value for _, value in ordered))
        sid_a, sid_b = records("A", a), records("B", b)
        for i, (project, one, vendor) in enumerate(joins):
            if chain:
                queries = [
                    (f"Which component does Project {project} use?", one, left),
                    (f"Which vendor supplies component {one}?", vendor, vendors),
                    (f"Which vendor supplies the component used by Project {project}?", vendor, vendors),
                ]
            else:
                queries = [
                    (f"Which station does Project {project} operate at?", one, left),
                    (f"Which vendor supplies Project {project}?", vendor, vendors),
                    (f"Which project operates at station {one} and is supplied by vendor {vendor}?", project, projects),
                ]
            for role, (question, answer, pool) in zip(("atomic_A", "atomic_B", "joint"), queries):
                qid = f"{root}/{i}/{role}"
                cohort.add(sid_a, qid, question + " Give only the name.", [answer], 32,
                           benchmark="c3", world=world.number, episode=episode, index=i,
                           role=role, family="chain" if chain else "intersection", parts=[sid_a, sid_b],
                           options=choose_options(qid, answer, pool), evidence="\n".join((a[i], b[i])))


def preservation_mmlu(cohort):
    dataset = snapshot("mmlu_pro", "datasets") / "data"
    test = table(next(dataset.glob("test-*.parquet")))
    validation = table(next(dataset.glob("validation-*.parquet")))
    grouped = defaultdict(list)
    demos = defaultdict(list)
    for row in test:
        grouped[row["category"]].append(row)
    for row in validation:
        demos[row["category"]].append(row)
    if (len(test), len(grouped)) != (12032, 14):
        raise ValueError("MMLU-Pro count drift")
    for category, rows in sorted(grouped.items()):
        unique(rows, "question_id")
        if len(rows) < 100 or len(demos[category]) != 5:
            raise ValueError("Invalid MMLU-Pro subject schema")
        subset = sorted(rows, key=lambda r: (seed_hash("MMLU-Pro", category, r["question_id"]), r["question_id"]))[:100]
        def format_row(item, answer=False):
            options = "\n".join(f"{chr(65+i)}. {text}" for i, text in enumerate(item["options"]))
            prefix = f'Question: {item["question"]}\nOptions:\n{options}\n'
            if answer:
                return prefix + re.sub(r"^A:\s*", "Answer: ", item["cot_content"], count=1) + "\n\n"
            return prefix + "Answer: Let's think step by step."
        for row in subset:
            qid = f'{category}/{row["question_id"]}'
            context = f"The following are multiple choice questions (with answers) about {category}.\n\n"
            prompt = context + "".join(format_row(d, True) for d in demos[category]) + format_row(row)
            cohort.add(None, qid, prompt, [row["answer"]], 1024, benchmark="mmlu_pro", category=category,
                       original_id=row["question_id"])
    return dict(benchmark="mmlu_pro", revision=CONFIG["mmlu_pro"]["revision"],
                official_questions=len(test), subject_counts={c: len(v) for c, v in grouped.items()},
                prompt_status="verify upstream formatter before inference")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cohort", choices=("fictionalqa", "c2", "c3", "mmlu_pro"))
    name = parser.parse_args().cohort
    cohort = Cohort()
    if name in ("c2", "c3"):
        generator = order if name == "c2" else integration
        for number in range(8):
            generator(cohort, World(number))
        metadata = dict(benchmark=name, initial_worlds=[0, 1])
    else:
        generator = fictionalqa if name == "fictionalqa" else preservation_mmlu
        metadata = generator(cohort)
    from pathlib import Path
    metadata["generator_sha"] = sha(Path(__file__).read_bytes())
    manifest = cohort.save(name, metadata)
    print(json.dumps({k: manifest[k] for k in ("cohort", "source_count", "question_count", "query_manifest")}))
    if name == "mmlu_pro":
        from .store import freeze, ROOT
        ids = [{"id": row["original_id"], "category": row["category"],
                "full_subject_count": metadata["subject_counts"][row["category"]],
                "revision": metadata["revision"]} for row in sorted(cohort.queries, key=lambda row: row["question_id"])]
        freeze(ROOT / "protocol/mmlu_pro_1400.jsonl", ids)


if __name__ == "__main__":
    main()
