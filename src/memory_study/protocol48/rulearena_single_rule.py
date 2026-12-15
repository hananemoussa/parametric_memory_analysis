"""Evaluate one application case per source-grounded NBA rule criterion."""
import argparse
import csv
import random
import re
import unicodedata
from collections import Counter

from .benchmark72 import SEED, STUDY, save
from .benchmark72_rulearena import RELEASE, authorized, check_long_prompt_batching
from .report import records
from .store import ROOT, atomic, read_jsonl, sha


COHORT = "rulearena_single_rule"
ARMS = ("Base", "ICL", "GA", "LIFT", "PD")
DESIGN = ROOT / "protocol/rulearena_single_rule.tsv"
REFERENCE = ROOT / "third_party/rulearena/nba/reference_rules.txt"


def freeze():
    doc, = read_jsonl(STUDY / "manifests/rulearena/writer/sources.jsonl")
    if not authorized(doc) or REFERENCE.read_text() != doc["text"]:
        raise ValueError("The diagnostic must use the authorized pinned NBA rule text")
    with DESIGN.open(newline="") as stream:
        pairs = list(csv.DictReader(stream, delimiter="\t"))
    lines = doc["text"].splitlines()
    if len(pairs) != 50 or len({p["id"] for p in pairs}) != 50:
        raise ValueError("Expected 50 distinct rule criteria")
    # Balance verdicts with a fixed assignment independent of model outputs.
    shuffled = pairs.copy()
    random.Random(SEED).shuffle(shuffled)
    illegal = {pair["id"] for pair in shuffled[:25]}
    rows = []
    for pair in pairs:
        criterion = pair["id"]
        source_line = int(pair["line"])
        evidence = lines[source_line - 1]
        if not evidence.strip() or evidence.lstrip().startswith("#"):
            raise ValueError(f"Missing evidence clause for {criterion} on line {source_line}")
        if (pair["scenario"].count("{value}") != 1 or not pair["recall"].endswith("?")
                or not pair["aliases"] or pair["legal_value"] == pair["illegal_value"]):
            raise ValueError(f"Invalid controlled case for {criterion}")
        violation = criterion in illegal
        value = pair["illegal_value" if violation else "legal_value"]
        scenario = pair["scenario"].format(value=value)
        # Same sealed writer source and same independent prompts for all methods.
        common = dict(source_id=doc["source_id"], benchmark=COHORT, rule_id=criterion, evidence_line=source_line,
                      evidence_sha256=sha(evidence.encode()), limit=128)
        rows.append(dict(common, question_id=f"nba/single-rule/{criterion}/recall", role="recall",
                         question=pair["recall"] + " Give only the short answer.",
                         answers=pair["aliases"].split("|")))
        rows.append(dict(common, question_id=f"nba/single-rule/{criterion}/application", role="application",
                         question=(scenario + "\n\nAssume all other NBA rule requirements are satisfied. "
                                   "Does the described action or accounting comply with the applicable NBA rule? "
                                   "Give one word only: Legal or Illegal."),
                         answers=["Illegal" if violation else "Legal"], violation=violation))
    if Counter(r["violation"] for r in rows if r["role"] == "application") != {False: 25, True: 25}:
        raise ValueError("The application cases must have equal legal and illegal counts")
    save(COHORT, [doc], rows, revision=RELEASE, split="controlled cases derived from the released NBA rules",
         configuration="50 distinct criteria; independent short-answer recall and one binary application case each",
         selection="25 legal and 25 illegal via a seeded assignment; no evaluation questions shown to writers",
         design_sha256=sha(DESIGN.read_bytes()))


def infer(method, shard=0, shards=1):
    from .benchmark72_run import StudyReader, load

    sources, rows = load(COHORT)
    doc = sources["rulearena/nba"]
    if not authorized(doc):
        raise ValueError("Missing authorization for the frozen writer source")
    icl_only = method == "icl"
    if icl_only:
        saved = read_complete()
        rows = [r for r in rows[shard::shards] if ("ICL", r["question_id"]) not in saved]
        if not rows:
            return
        method = "base"
    suffix = f"-icl-{shard}" if icl_only else ""
    reader = StudyReader(method, f"b72-{method}-{COHORT}{suffix}", "rulearena")
    if method == "ga":
        state = reader.model.write(doc["text"], cached_only=True)
    elif method != "base":
        state = reader.state([doc])
    else:
        state = None
    if method != "base" and state is None:
        raise ValueError(f"No existing frozen RuleArena adapter for {reader.name}")
    if method == "base":
        check_long_prompt_batching(reader, rows, doc["text"], None)
    reader.check_batching(rows)
    if not icl_only:
        for role in ("recall", "application"):
            panel = [r for r in rows if r["role"] == role]
            for first in range(0, len(panel), 10):
                reader.read(panel[first:first + 10], reader.name, state)
    if method == "base":
        for role in ("recall", "application"):
            panel = [r for r in rows if r["role"] == role]
            for first in range(0, len(panel), 8):
                reader.read(panel[first:first + 8], "ICL", evidence=doc["text"])


def answer_line(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    named = [line for line in lines if re.match(r"(?i)^\s*(?:[*#-]+\s*)?(?:final\s+)?answer\s*:", line)]
    return named[-1] if named else lines[0] if lines else ""


def normalize_reply(text):
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"^\s*[\s*#-]*(?:final\s+)?answer\s*:\s*", "", text)
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = re.sub(r"\bper\s*cent\b", "%", text)
    text = re.sub(r"\bp\.\s*m\.?(?=\s|$)", "pm", text)
    text = re.sub(r"(?<=\d)\s+(?=%)", "", text)
    text = re.sub(r"[\u2010-\u2015-]", " ", text)
    text = re.sub(r"\bthe\b", "", text)
    text = text.translate(str.maketrans("", "", '*_`~"'))
    for words, digits in (("twenty five", "25"), ("thirty five", "35"), ("thirty", "30"),
                          ("zero", "0"), ("one", "1"), ("two", "2"), ("three", "3"),
                          ("four", "4"), ("five", "5"), ("second", "2nd"), ("third", "3rd")):
        text = re.sub(rf"\b{words}\b", digits, text)
    text = re.sub(r"\b(\d+)\s*\(\1\)", r"\1", text)
    text = re.sub(r"(?<=\d)\s+(?=%)", "", text)
    text = re.sub(r"\b(\d+)\.0+(?=\s|%|$)", r"\1", text)
    text = re.sub(r"\bseasons?\b", "year", text)
    text = re.sub(r"\byears\b", "year", text)
    return " ".join(text.strip(" \t.!?;,:'").split())


def recall_exact(row, text):
    candidate = normalize_reply(answer_line(text))
    aliases = {normalize_reply(a) for a in row["answers"]}
    aliases |= {a.removesuffix(" year") for a in aliases if re.fullmatch(r"\d+ year", a)}
    aliases |= {a.removesuffix(" drafts") for a in aliases if re.fullmatch(r"\d+ drafts", a)}
    aliases |= {a[1:] for a in aliases if re.fullmatch(r"\$\d+", a)}
    return candidate in aliases


def application_label(text):
    lines = [line for line in text.splitlines() if line.strip()]
    explicit = [line for line in lines if re.match(r"(?i)^\s*(?:[*#-]+\s*)?(?:final\s+)?answer\s*:", line)]
    candidate = normalize_reply(explicit[-1] if explicit else lines[0] if lines else "")
    if ":" in candidate:
        inline = re.search(r":\s*(legal|illegal)\b", candidate)
        if inline:
            candidate = candidate[inline.start(1):]
    decision = re.match(
        r"^(?:(?:described |proposed )?(?:action|operation|transaction|trade|case|accounting|signing|contract) is )?"
        r"(legal|illegal)\b", candidate,
    )
    if not decision:
        return None
    rest = candidate[decision.end():]
    if re.match(r"^\s*(?:or|/|and)\s*(legal|illegal)\b", rest):
        return None
    return decision.group(1).title()


def read_complete():
    combined = {}
    for path in sorted((STUDY / "observations").glob(f"b72-*-{COHORT}*.sqlite")):
        prediction_path = STUDY / "predictions" / path.name
        if not prediction_path.is_file():
            continue
        saved = records(prediction_path)
        for link in records(path).values():
            if link["benchmark"] != COHORT:
                continue
            pred = saved.get(link["prediction_key"])
            if not pred or pred["status"] != "COMPLETE":
                continue
            key = link["condition"], link["question_id"]
            if key in combined and combined[key]["raw"] != pred["raw"]:
                raise ValueError(f"Conflicting predictions for {key}")
            combined[key] = pred
    return combined


def score():
    import io
    from statistics import mean

    from .progress16_report import percent, rate, table

    folder = STUDY / "manifests" / COHORT
    queries = read_jsonl(folder / "evaluator/queries.jsonl")
    pairs = {}
    for row in queries:
        pairs.setdefault(row["rule_id"], {})[row["role"]] = row
    complete = read_complete()
    review_path = STUDY / "evaluator_only/rulearena_single_rule_review.tsv"
    reviewed = {}
    if review_path.is_file():
        with review_path.open(newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                key = row["condition"], row["question_id"]
                pred = complete.get(key)
                if not pred or pred["key"] != row["prediction_key"] or key in reviewed:
                    raise ValueError(f"Cannot join reviewed score to exactly one prediction: {key}")
                if row["correct"] not in {"0", "1"}:
                    raise ValueError(f"Invalid reviewed label for {key}")
                reviewed[key] = int(row["correct"])
    lines = ["# RuleArena single-rule diagnostic", "",
             "The same pinned NBA rule document is used in all adapted and full-rules ICL conditions. Each of the "
             "50 source-grounded rule criteria has one independent recall question and one simplified application "
             "scenario. The seed assigns 25 legal and 25 illegal cases. Other constraints are stipulated satisfied. "
             "Recall is short-answer accuracy with normalized aliases and Codex review of answers that need "
             "semantic adjudication. All recall and application calls are independent. "
             "Application requires an unambiguous legal/illegal verdict. No team or transaction-location field "
             "is required because each case contains one action.", "",
             "Groups are formed separately for each condition. Balanced accuracy averages legal and illegal "
             "accuracy and requires both classes. The always-majority or random binary baseline has 50% balanced "
             "accuracy. Conditional differences are descriptive and can reflect item difficulty or prior knowledge. "
             "Each criterion has one test scenario; the unused opposite-verdict variant is retained in the design "
             "and does not enter any score."]
    panel, ledger, verdict_counts = [], [], []
    for arm in ARMS:
        recall, application, some, other = [], [], [], []
        decisions = Counter()
        for criterion, pair in sorted(pairs.items()):
            r, a = (pair[role] for role in ("recall", "application"))
            rk, ak = (arm, r["question_id"]), (arm, a["question_id"])
            rec = complete.get(rk)
            app = complete.get(ak)
            recalled = reviewed.get(rk, int(recall_exact(r, rec["raw"]))) if rec else None
            verdict = application_label(app["raw"]) if app else None
            applied = int(verdict == a["answers"][0]) if app else None
            if rec:
                recall.append(recalled)
            if app:
                application.append(applied)
                decisions[verdict or "No verdict"] += 1
            if rec and app:
                (some if recalled else other).append((a["violation"], applied))
            ledger.append(dict(condition=arm, rule_id=criterion, legal=not a["violation"],
                               recall_key=rec["key"] if rec else "", recall_correct=recalled,
                               recall_scoring=("local review" if rk in reviewed else "normalized aliases") if rec else "",
                               application_key=app["key"] if app else "", application_verdict=verdict,
                               application_correct=applied))

        def balanced(group):
            legal = [yes for violation, yes in group if not violation]
            illegal = [yes for violation, yes in group if violation]
            value = percent((mean(legal) + mean(illegal)) / 2) if legal and illegal else "—"
            return f"{value} ({sum(legal)}/{len(legal)} legal; {sum(illegal)}/{len(illegal)} illegal)"

        panel.append((arm, rate(recall, False), rate(application, False), rate([v for _, v in some]),
                      balanced(some), rate([v for _, v in other]), balanced(other)))
        verdict_counts.append((arm, decisions["Legal"], decisions["Illegal"], decisions["No verdict"]))
    table(lines, ["Condition", "Rule recall", "Application overall", "Application if recalled",
                  "Balanced if recalled", "Application if not recalled", "Balanced if not recalled"], panel)
    table(lines, ["Condition", "Predicted legal", "Predicted illegal", "No unambiguous verdict"], verdict_counts)
    base = {row["rule_id"]: row for row in ledger if row["condition"] == "Base"}
    same_cases = []
    for arm in ARMS[1:]:
        contrast = [row for row in ledger if row["condition"] == arm and row["recall_correct"]
                    and row["application_correct"] is not None
                    and base[row["rule_id"]]["recall_correct"] == 0
                    and base[row["rule_id"]]["application_correct"] is not None]
        if contrast:
            same_cases.append((arm, rate([row["application_correct"] for row in contrast], False),
                               rate([base[row["rule_id"]]["application_correct"] for row in contrast], False)))
    lines.append("The comparison below uses cases where the indicated condition recalled the rule and Base "
                 "missed it. Both application scores use the same cases within each row.")
    table(lines, ["Condition", "Application on newly recalled rules", "Base on those same rules"], same_cases)
    lines.append(f"Complete predictions: {len(complete)} of 500. Reviewed recall labels: {len(reviewed)}.")
    data = io.StringIO()
    writer = csv.DictWriter(data, fieldnames=list(ledger[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(ledger)
    atomic(STUDY / "progress16/rulearena_single_rule_scores.csv", data.getvalue().encode())
    atomic(ROOT / "results/rulearena_single_rule.md", ("\n".join(lines) + "\n").encode())
    print(lines[-1], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "score", "base", "ga", "lift", "pd", "icl"))
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--shards", type=int, default=1)
    args = parser.parse_args()
    action = args.action
    if not 0 <= args.shard < args.shards or (args.shards != 1 and action != "icl"):
        parser.error("Sharding is available for ICL-only resumes")
    if action == "freeze":
        freeze()
    elif action == "score":
        score()
    else:
        infer(action, args.shard, args.shards)


if __name__ == "__main__":
    main()
