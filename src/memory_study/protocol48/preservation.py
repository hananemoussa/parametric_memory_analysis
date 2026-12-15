"""Freeze capability tasks and use their pinned upstream scorers."""
import argparse
import ast
import contextlib
import io
import os
import random
import re
import sys
from pathlib import Path
from functools import lru_cache

from .cohorts import table, unique
from .data import Cohort
from .store import CONFIG, ROOT, RUN, digest, read_jsonl, sha, snapshot

GSM_TRAIN_REVISION = "740312add88f781978c0658806c59bc2815b9866"


def load_functions(path, names):
    """Use the upstream function bodies without starting their CLI."""
    nodes = [node for node in ast.parse(path.read_text()).body
             if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in nodes} != set(names):
        raise ValueError("Missing pinned scorer function")
    namespace = {"re": re}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), namespace)
    return namespace


def mmlu_extract(raw):
    return _mmlu_cached()(raw)


@lru_cache
def _mmlu_cached():
    path = ROOT / "third_party/mmlu_pro/evaluate_from_local.py"
    upstream = load_functions(path, ("extract_answer", "extract_again", "extract_final"))
    def extract(text):
        with contextlib.redirect_stdout(io.StringIO()):
            return upstream["extract_answer"](text)
    return extract


def platinum_score(raw, gold, stop):
    for marker in ("Question:", "</s>", "<|im_end|>"):
        if marker in raw:
            raw = raw.split(marker,1)[0]
            stop = "official_stop"
    strict = re.findall(r"#### (\-?[0-9\.\,]+)", raw)
    flexible = re.findall(r"(-?[$0-9.,]{2,})|(-?[0-9]+)", raw)
    flex = next((v for v in flexible[-1] if v), None) if flexible else None
    def clean(x):
        return x.replace(",", "").replace("$", "").rstrip(".") if x else None
    reference = clean(gold)
    strict_value = clean(strict[0]) if strict else None
    flex_value = clean(flex)
    return dict(strict=int(stop != "length" and strict_value == reference),
                flexible=int(stop != "length" and flex_value == reference),
                strict_invalid=int(strict_value is None), flexible_invalid=int(flex_value is None),
                truncated=int(stop == "length"))


def ifeval_score(row, raw):
    sys.path.insert(0, str(ROOT / "third_party/ifeval"))
    os.environ.setdefault("NLTK_DATA", str(ROOT / ".cache/nltk_data"))
    try:
        from instruction_following_eval import evaluation_lib as lib
    finally:
        sys.path.pop(0)
    example = lib.InputExample(**row["ifeval"])
    responses = {example.prompt: raw}
    strict = lib.test_instruction_following_strict(example, responses)
    loose = lib.test_instruction_following_loose(example, responses)
    count = len(example.instruction_id_list)
    return dict(prompt_strict=int(strict.follow_all_instructions), prompt_loose=int(loose.follow_all_instructions),
                instruction_strict=sum(strict.follow_instruction_list) / count,
                instruction_loose=sum(loose.follow_instruction_list) / count)


def mmlu(cohort):
    path = ROOT / "third_party/mmlu_pro/evaluate_from_local.py"
    upstream = load_functions(path, ("format_cot_example",))
    fmt = upstream["format_cot_example"]
    fmt.__globals__["choices"] = "ABCDEFGHIJ"
    initial = (path.parent / "cot_prompt_lib/initial_prompt.txt").read_text()
    data = snapshot("mmlu_pro", "datasets") / "data"
    records = table(next(data.glob("test-*.parquet")))
    examples = table(next(data.glob("validation-*.parquet")))
    ids = read_jsonl(ROOT / "protocol/mmlu_pro_1400.jsonl")
    lookup = unique([dict(item, key=(item["category"], item["question_id"])) for item in records], "key")
    for selected in ids:
        cat, number = selected["category"], selected["id"]
        row = lookup[(cat, number)]
        context = initial.replace("{$}", cat) + "\n"
        context += "".join(fmt(item, True) for item in examples if item["category"] == cat)
        qid = f"mmlu_pro/{cat}/{number}"
        cohort.add(None, qid, context + fmt(row, False), [row["answer"]], 1024,
                   benchmark="mmlu_pro", category=cat, official_id=number)


def platinum(cohort):
    data = snapshot("platinum", "datasets") / "main/test-00000-of-00001.parquet"
    test = table(data)
    if len(test) != CONFIG["platinum"]["count"]:
        raise ValueError("Unexpected Platinum test count")
    train = ROOT / f".cache/huggingface/hub/datasets--openai--gsm8k/snapshots/{GSM_TRAIN_REVISION}/main/train-00000-of-00001.parquet"
    questions = {r["question"] for r in test}
    available = [(i, r) for i, r in enumerate(table(train)) if r["question"] not in questions]
    demos = random.Random(CONFIG["seed"]).sample(available, 5)
    formatted = "\n\n".join("Question: " + r["question"] + "\nAnswer:" + " " + r["answer"] for _, r in demos)
    for index, row in enumerate(test):
        gold = re.search(r"#### (-?[0-9.,]+)\s*$", row["answer"])
        if gold is None:
            raise ValueError("Invalid Platinum gold")
        prompt = formatted + "\n\nQuestion: " + row["question"] + "\nAnswer:"
        cohort.add(None, f"platinum/{index}", prompt, [gold[1]], 1024,
                   benchmark="platinum", demo_ids=[i for i, _ in demos])
    return [i for i, _ in demos]


def ifeval(cohort):
    dataset = ROOT / "third_party/ifeval/instruction_following_eval/data/input_data.jsonl"
    rows = read_jsonl(dataset)
    if len(rows) != 541:
        raise ValueError("Unexpected IFEval test count")
    for row in rows:
        # InputExample uses the upstream field names from the frozen release.
        wanted = ("key", "instruction_id_list", "prompt", "kwargs")
        example = {k: row[k] for k in wanted}
        cohort.add(None, f'ifeval/{row["key"]}', row["prompt"], [], 4096, benchmark="ifeval", ifeval=example)


def freeze():
    cohort = Cohort()
    mmlu(cohort)
    demos = platinum(cohort)
    ifeval(cohort)
    return cohort.save("preservation", dict(demos=demos, gsm_train_revision=GSM_TRAIN_REVISION,
                        generator_sha=sha(Path(__file__).read_bytes())))


def read(reader, rows, method, *, anchor_id=None):
    from .run import jobs
    quality = RUN / "manifests/quality"
    anchors = read_jsonl(quality / "writer/sources.jsonl")
    if anchor_id is not None:
        anchors = [row for row in anchors if row["source_id"].rsplit("/", 1)[-1] == anchor_id]
        if len(anchors) != 1:
            raise ValueError(f"Expected exactly one frozen preservation anchor {anchor_id}")
    selected = [row for row in rows if row.get("benchmark")]
    if method == "base" and anchor_id is None:
        reader.read(jobs(selected, "Base"))
    for anchor in anchors:
        source_id = anchor["source_id"].split("/")[-1]
        state = reader.write(anchor["text"]) if method == "ga" else None
        condition = f"GA@{source_id}" if method == "ga" else f"Base+article@{source_id}"
        source = None if method == "ga" else anchor["text"]
        for start in range(0, len(selected), 64):
            reader.read(jobs(selected[start:start + 64], condition, source), state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.parse_args()
    print(freeze())
