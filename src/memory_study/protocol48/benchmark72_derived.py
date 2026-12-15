"""Construct and independently validate benchmark-grounded probes and edits."""
import argparse
import random
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from .benchmark72 import RELEASED, SEED, STUDY, save, source
from .benchmark72_run import load
from .judge import BOOL, QUOTES, STR, evidence_offsets
from .score import normalize
from .store import Records, digest


def object_schema(**fields):
    return dict(type="object", properties=fields, required=list(fields), additionalProperties=False)


def array(schema):
    return dict(type="array", items=schema)


PROBE = object_schema(question=STR, category={"type": "string", "enum": [
    "number", "date", "location", "entity", "technical configuration", "relationship",
    "mechanism", "finding", "qualification", "completeness",
]}, coarse=STR, fine=STR, coarse_rule=STR, fine_rule=STR, coarse_aliases=QUOTES, fine_aliases=QUOTES,
    matching={"type": "string", "enum": ["exact", "semantic"]}, evidence=QUOTES)

TASKS = {
    "B72_PROBE_CONSTRUCT": (
        "Construct up to three distinct factual probes about only the supplied original document. "
        "Cover different information categories supported by the text. Give a coarse criterion and a fine "
        "criterion such that fine entails coarse. For exact matching supply unambiguous number/date/name aliases "
        "for each criterion, include valid exact fine forms in coarse aliases, and give verbatim evidence per probe. "
        "Use semantic only when exact matching is insufficient. Completeness means an explicitly supported multi-part set. "
        "The answer must not be stated in the question. Give an empty list if the source offers no clear probe. "
        "Put probe-specific quotes in each probe and supporting quotes for the batch in evidence_quotes.",
        dict(probes=array(PROBE))),
    "B72_PROBE_VERIFY": (
        "Independently check each proposed probe from the source. Accept only a clear unique answer supported "
        "by verbatim evidence, with valid aliases and fine correctness entailing coarse correctness. "
        "Exclude question leakage, inferred or vague claims, and overlap. Return one boolean per probe in original order.",
        dict(valid=array(BOOL))),
    "B72_EDIT_CONSTRUCT": (
        "Select one of the supplied existing question IDs whose answer is a short, unambiguous source fact. "
        "Propose a plausible incompatible replacement. Return all exact literal text patches needed to update every "
        "mention and directly dependent statement. Each old string must be a verbatim source span that can safely be "
        "replaced everywhere it occurs. Preserve all other wording. Reuse up to two existing question IDs with unchanged "
        "answers, and supply aliases for the old and new answer. Supply original source quotes. "
        "If no coherent edit is available, return verdict fail with empty fields.",
        dict(target=STR, old_aliases=QUOTES, new_aliases=QUOTES, unaffected=QUOTES,
             patches=array(object_schema(before=STR, after=STR)))),
    "B72_EDIT_VERIFY": (
        "Independently check this edited document against the original from the supplied rules and existing questions. "
        "Check both versions are coherent, the target values are incompatible, every relevant occurrence and dependent fact "
        "was updated, and all unaffected questions keep their original correct answers. Check that irrelevant prose was preserved. "
        "Return verbatim support from the revised source and a separate boolean for each unchanged question, in order.",
        dict(coherent=BOOL, incompatible=BOOL, complete_change=BOOL, preserved_prose=BOOL, unaffected_valid=array(BOOL))),
}


def judge_setup():
    from . import judge

    judge.RUN = STUDY
    judge.TASKS.update(TASKS)
    return judge.Judge()


def generation(judge, task, data):
    result, key, _ = judge.validated(task, data, 0)
    if result is None:
        cached = judge.cache.get(key)
        if cached is None or cached.get("status") == "BLOCKED":
            raise RuntimeError(f"{task} API request blocked: {key[:12]}")
    return result, key


def probe(judge, doc, _):
    content = doc["text"]
    result, generated = generation(judge, "B72_PROBE_CONSTRUCT", {"source": content})
    if not result:
        return []
    proposals = []
    for row in result["probes"][:3]:
        offsets = evidence_offsets(content, row["evidence"])
        if (not offsets or not row["question"].strip() or not row["fine"].strip() or not row["coarse"].strip()
                or re.search(r"(?<!\w)" + re.escape(row["fine"].strip()) + r"(?!\w)", row["question"], re.I)):
            continue
        if row["matching"] == "exact" and not (row["coarse_aliases"] and row["fine_aliases"]):
            continue
        proposals.append(dict(row, evidence_offsets=offsets))
    if not proposals:
        return []
    validation, verified = generation(judge, "B72_PROBE_VERIFY", {"source": content, "rules": proposals})
    if not validation or len(validation["valid"]) != len(proposals):
        return []
    return [dict(item, generation_key=generated, validation_key=verified)
            for item, valid in zip(proposals, validation["valid"]) if valid]


def edit(judge, doc, queries):
    choices = {q["question_id"]: dict(question=q["question"], answers=q["answers"]) for q in queries}
    original = doc["text"]
    result, generated = generation(judge, "B72_EDIT_CONSTRUCT", {"source": original, "rules": choices})
    if not result:
        return []
    old, new = result["old_aliases"], result["new_aliases"]
    target = result["target"]
    unchanged = list(dict.fromkeys(result["unaffected"]))[:2]
    if (result["verdict"] != "pass" or not old or not new or target not in choices
            or {normalize(s) for s in old} & {normalize(s) for s in new}
            or target in unchanged or any(q not in choices for q in unchanged)):
        return []
    revised = original
    for patch in result["patches"]:
        before, after = patch["before"], patch["after"]
        if not before or before == after or before not in revised:
            return []
        revised = revised.replace(before, after)
    if revised == original:
        return []
    rules = dict(original=original, original_answer=old, revised_answer=new,
                 original_reference=choices[target]["answers"], unaffected={q: choices[q] for q in unchanged},
                 patches=result["patches"])
    validation, verified = generation(judge, "B72_EDIT_VERIFY",
                                      {"source": revised, "question": choices[target]["question"], "rules": rules})
    if not (validation and validation["verdict"] == "pass" and all(validation[k] for k in
           ("coherent", "incompatible", "complete_change", "preserved_prose"))
           and validation["unaffected_valid"] == [True] * len(unchanged)):
        return []
    return [dict(revised=revised, old_aliases=old, new_aliases=new, target=target, unaffected=unchanged,
                 patches=result["patches"], evidence=validation["evidence_quotes"],
                 generation_key=generated, validation_key=verified)]


_WORKER_JUDGE = None


def work(item):
    global _WORKER_JUDGE
    if _WORKER_JUDGE is None:
        _WORKER_JUDGE = judge_setup()
    kind, doc, rows = item
    outputs = {"detail": probe, "counterfactual": edit}[kind](_WORKER_JUDGE, doc, rows)
    print(doc["source_id"], "validated", len(outputs), flush=True)
    return doc, rows, outputs


def inventory(kind):
    out = []
    for name in RELEASED if kind == "detail" else ("fictionalqa",):
        sources, rows = load(name)
        grouped = defaultdict(list)
        for row in rows:
            grouped[row["source_id"]].append(row)
        order = sorted(sources)
        if kind == "detail":
            order = random.Random(SEED).sample(order, min(34, len(order)))
        out.extend((kind, sources[key], grouped[key]) for key in order)
    return out


def assemble(kind, done, *, cohort=None, dated=True):
    sources, queries = {}, []
    for doc, existing, outputs in done:
        sid = doc["source_id"]
        if kind == "detail":
            for item in outputs:
                if len(queries) >= 240:
                    break
                qid = "detail/" + digest([sid, item["question"]])[:24]
                sources[sid] = doc
                queries.append(dict(item, benchmark=kind, source_id=sid, question_id=qid, limit=128,
                                    role=item["category"], answers=item["fine_aliases"] or [item["fine"]]))
            continue
        for item in outputs:
            sources[sid] = doc
            pair = sid + "/revised"
            sources[pair] = source(pair, item["revised"])
            if dated:
                for stamp, key in (("2025-01-01", sid), ("2025-02-01", pair)):
                    dated_id = key + "/dated"
                    sources[dated_id] = source(dated_id, "Report date: " + stamp + "\n\n" + sources[key]["text"])
            for row in existing:
                if row["question_id"] != item["target"] and row["question_id"] not in item["unaffected"]:
                    continue
                target = row["question_id"] == item["target"]
                for version, key in (("original", sid), ("revised", pair)):
                    answers = (item["old_aliases"] if version == "original" else item["new_aliases"]) if target else row["answers"]
                    queries.append(dict(row, benchmark=kind, source_id=key,
                                        question_id=f"{row['question_id']}/{version}", version=version,
                                        pair=sid, role="target" if target else "unaffected", answers=answers,
                                        old_aliases=item["old_aliases"], new_aliases=item["new_aliases"],
                                        validation_key=item["validation_key"], generation_key=item["generation_key"],
                                        changes=item["patches"], evidence=item["evidence"]))
    save(cohort or kind, list(sources.values()), queries, revision="gpt-6-astra through OpenAI Responses API",
         configuration="benchmark-grounded, independently validated", split="shared evaluation",
         selection="Seed 42 or all selected FictionalQA events; language model never sees study scores")
    if kind == "counterfactual" and dated:
        revision = []
        for row in queries:
            question = "According to the most recent report date, " + row["question"][0].lower() + row["question"][1:]
            revision.append(dict(row, benchmark="revision", question=question,
                                 source_id=row["source_id"] + "/dated", question_id="revision/" + row["question_id"]))
        save("revision", [v for k, v in sources.items() if k.endswith("/dated")], revision,
             revision="validated FictionalQA counterfactual pairs", configuration="immutable dated versions",
             split="shared evaluation", selection="same pairs as independent counterfactuals")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("detail", "counterfactual"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    items = inventory(args.kind)
    store = Records(STUDY / "evaluator_only" / f"{args.kind}_construction.sqlite")
    key = lambda item: digest([args.kind, item[1]["source_hash"], [q["question_id"] for q in item[2]]])
    pending = [item for item in items if store.get(key(item)) is None]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for item, result in zip(pending, pool.map(work, pending)):
            store.add(key(item), dict(outputs=result[2]))
    done = [(doc, rows, store.get(key(item))["outputs"]) for item in items for _, doc, rows in (item,)]
    print(dict(Counter(len(outputs) for _, _, outputs in done)), flush=True)
    assemble(args.kind, done)


if __name__ == "__main__":
    main()
