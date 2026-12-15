"""Pin and score the released NBA transactions without executing upstream API code."""
import ast
import argparse
import json
import random
import re
from concurrent.futures import ProcessPoolExecutor

from .benchmark72 import SEED, STUDY, save, source
from .judge import BOOL, QUOTES, STR, evidence_offsets
from .preservation import load_functions
from .score import normalize
from .store import ROOT, read_jsonl, sha


RELEASE = "59f60f6b4eb93a9b6d187ec781349d4f15618903"


def authorized(doc=None):
    path = STUDY / "manifests/rulearena/rights.json"
    if not path.is_file():
        return False
    record = json.loads(path.read_text())
    return (record.get("decision") == "proceed_on_user_instruction"
            and record.get("upstream_revision") == RELEASE
            and (doc is None or record.get("source_sha256") == doc["source_hash"]))


def freeze_nba():
    folder = ROOT / "third_party/rulearena/nba"
    upstream = folder / "auto_test.py"
    query = load_functions(upstream, ("build_query_prompt",))["build_query_prompt"]
    constants = {}
    for node in ast.parse(upstream.read_text()).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ("prompt_template", "prompt_example"):
                    constants[target.id] = ast.literal_eval(node.value)
    template = constants["prompt_template"].replace("$example", constants["prompt_example"])
    template = template.replace("{", "{{").replace("}", "}}").replace("$question", "{input}")
    closed = template.replace("$reference_rules", "")
    full = template.replace("$reference_rules", "{context}")
    source_record = source("rulearena/nba", (folder / "reference_rules.txt").read_text())
    values = []
    files = {}
    for difficulty in range(3):
        path = folder / "annotated_problems" / f"comp_{difficulty}.json"
        files[path.name] = sha(path.read_bytes())
        for index, row in enumerate(json.loads(path.read_text())):
            verdict = bool(row["answer"])
            values.append(dict(
                source_id=source_record["source_id"], question_id=f"nba/{difficulty}/{index:03d}",
                benchmark="rulearena", question=query(row), limit=1536, answers=[str(verdict)],
                role=f"difficulty-{difficulty}", violation=verdict,
                illegal_operation=row["illegal_operation"] if verdict else "",
                problematic_team=row["problematic_team"] if verdict else "", relevant_rules=row["relevant_rules"],
                original_template=full, closed_template=closed))
    if len(values) != 216:
        raise ValueError("RuleArena NBA release does not contain the expected 216 examples")
    save("rulearena", [source_record], values, revision=RELEASE, split="released test",
         configuration="NBA, official one-shot prompt", selection="all three difficulty levels",
         evidence_permission="underlying agreement permission pending", release_files=files,
         upstream_scorer=sha(upstream.read_bytes()))


def score_nba(row, text):
    compact = text.replace("**", "")
    violation = row["violation"]
    target = "Answer: False"
    if violation:
        target = (f'Answer: True. Illegal Operation: {row["illegal_operation"]}. '
                  f'Problematic Team: {row["problematic_team"]}')
    matches = list(re.finditer(r"(?im)\bAnswer:\s*(True|False)\b", compact))
    decision = matches[-1][1].lower() == "true" if matches else None
    score = {"official problem accuracy": int(target in compact),
             "transaction decision": int(decision == violation), "unparsed": int(decision is None)}
    if violation:
        answer = compact[matches[-1].end():] if decision is True else ""
        for metric in ("illegal operation", "problematic team"):
            field = metric.title()
            labels = list(re.finditer(rf"\b{field}:", answer))
            value = (re.match(r"[ \t]*([A-Z])(?=[ \t]*(?:[.!?](?:\s|$)|[\r\n]|$|"
                              r"(?:Illegal Operation|Problematic Team):))",
                              answer[labels[0].end():]) if len(labels) == 1 else None)
            score[metric] = int(value is not None and value[1] == row[metric.replace(" ", "_")])
    return score


def recall_chunk(task):
    from . import judge
    from .benchmark72_derived import array, generation, object_schema

    number, sections = task
    judge.RUN = STUDY
    judge.TASKS.update({
        "B72_NBA_RECALL": (
            "Write up to three stand-alone rule-recall questions from the source. Cover restrictions, thresholds, "
            "or exceptions. State all conditions necessary for a single answer. Require a short numeric value or "
            "phrase and give equivalent surface forms as aliases. Do not write transaction scenarios. "
            "Give verbatim evidence for each question and for the batch.",
            dict(probes=array(object_schema(question=STR, aliases=QUOTES, evidence=QUOTES)))),
        "B72_NBA_RECALL_VERIFY": (
            "Independently verify each proposed question against the source. Require an unambiguous standalone "
            "question with every applicable condition, a short single answer, correct aliases, and verbatim support. "
            "Reject duplicated questions, leaked answers, and questions requiring a simulated transaction. "
            "Return one boolean per proposed probe in original order.", dict(valid=array(BOOL))),
    })
    teacher = judge.Judge()
    proposed, construct = generation(teacher, "B72_NBA_RECALL", {"source": sections})
    probes = [] if not proposed else [row for row in proposed["probes"][:3] if row["question"].strip()
            and row["aliases"] and all(alias.strip() for alias in row["aliases"])
            and evidence_offsets(sections, row["evidence"])]
    if not probes:
        return []
    reviewed, verify = generation(teacher, "B72_NBA_RECALL_VERIFY", {"source": sections, "rules": probes})
    if not reviewed or len(reviewed["valid"]) != len(probes):
        return []
    return [dict(row, section=number, construction_key=construct, validation_key=verify)
            for row, valid in zip(probes, reviewed["valid"]) if valid]


def freeze_recall():
    root = STUDY / "manifests"
    if (root / "rulearena_recall/manifest.json").is_file():
        return
    doc, = read_jsonl(root / "rulearena/writer/sources.jsonl")
    if not authorized(doc):
        raise ValueError("RuleArena authorization does not cover the frozen reference text")
    sections = []
    pending = ""
    for paragraph in re.split(r"(?m)(?=^# )|\n\n", doc["text"]):
        if not paragraph.strip():
            continue
        if len(pending) + len(paragraph) > 5200 and pending:
            sections.append(pending)
            pending = ""
        pending = "\n\n".join(filter(None, (pending, paragraph)))
    if pending:
        sections.append(pending)
    with ProcessPoolExecutor(max_workers=6) as pool:
        candidates = list(pool.map(recall_chunk, enumerate(sections)))
    random.Random(SEED).shuffle(candidates)
    rows = {}
    for depth in range(3):
        for chunk in candidates:
            if depth >= len(chunk) or len(rows) >= 30:
                continue
            item = chunk[depth]
            key = normalize(item["question"])
            evidence = evidence_offsets(doc["text"], item["evidence"])
            if not key or evidence is None or key in rows:
                continue
            rows[key] = dict(source_id=doc["source_id"], question_id="nba/recall/" + sha(key.encode())[:20],
                             benchmark="rulearena_recall", role="recall", limit=128,
                             question=item["question"].rstrip() + " Answer with a short phrase or value.",
                             answers=item["aliases"], evidence_offsets=evidence, section=item["section"],
                             construction_key=item["construction_key"], validation_key=item["validation_key"])
    if not rows:
        raise ValueError("No independently validated NBA recall questions")
    save("rulearena_recall", [doc], list(rows.values()), revision=RELEASE, split="derived from reference rules",
         configuration="GPT-6 constructed and independently validated recall", selection="seeded interleave across source sections")


def check_long_prompt_batching(reader, rows, text, state):
    import torch

    from memory_study.writers.ga import move

    model = reader.model
    if model.batch_size == 1 or len(rows) < 2:
        return
    candidate = [(model.serialize(row, text)[0], "") for row in rows[:2]]
    if any(ids is None for ids, _ in candidate):
        return
    budget = 64
    if state is not None and "weights" in state:
        weights = move(state["weights"], model.model.device)
    else:
        weights = None
    eos = model.tok.eos_token_id

    def trim(tokens):
        return tokens[:tokens.index(eos) + 1] if eos in tokens else tokens

    try:
        serial = [model._generate([item], weights, budget)[0] for item in candidate]
        batched = model._generate(candidate, weights, budget)
        if list(map(trim, serial)) == list(map(trim, batched)):
            model.long_prompt_batch_tokens = 66000
    except torch.OutOfMemoryError:
        pass
    torch.cuda.empty_cache()
    print("RuleArena full-prompt paired decoding", model.long_prompt_batch_tokens == 66000, flush=True)


def read_nba(reader, sources, rows, *, budget=None, aligned=False):
    doc = sources["rulearena/nba"]
    if not authorized(doc):
        raise ValueError("RuleArena authorization does not cover the frozen reference text")
    suffix = ""
    if budget is not None:
        rows = [dict(row, limit=budget) for row in rows]
        suffix = f"@{budget}"
    if aligned and reader.method == "ga":
        state = reader.model.write(doc["text"], cached_only=True)
    else:
        state = reader.state([doc]) if reader.method != "base" else None
    if reader.method != "base" and state is None:
        raise ValueError(f"Missing saved RuleArena adapter for {reader.name}")
    if budget is not None:
        check_long_prompt_batching(reader, rows, doc["text"], state)
    for first in range(0, len(rows), 12):
        batch = rows[first:first + 12]
        if reader.method == "base":
            reader.read(batch, "Base" + suffix)
            reader.read(batch, "ICL" + suffix, evidence=doc["text"])
        else:
            reader.read(batch, reader.name + suffix, state)
            if not aligned:
                reader.read(batch, reader.name + "+rules" + suffix, state, doc["text"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recall", action="store_true")
    if parser.parse_args().recall:
        freeze_recall()
    else:
        freeze_nba()
