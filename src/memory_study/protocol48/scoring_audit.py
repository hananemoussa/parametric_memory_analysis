"""Produce compact, secondary format checks and matched controls for memory evaluation."""
import csv
import re
from collections import Counter
from pathlib import Path

from .quality_choices import ANCHOR, SCORES, generation_reads
from .report import RESULTS, manifest, observed, records, score
from .score import exact, letter
from .store import RUN, atomic, digest, sha


EXPLICIT_LETTER = re.compile(
    r"^\s*(?:(?:the\s+)?(?:(?:correct|final)\s+)?answer\s*(?:is\b|:)\s*|option\s+)"
    r"([A-D])(?=$|[^\w])|^\s*([A-D])[.)](?=\s|$)", re.I,
)
STATION_LABEL = re.compile(r"^station[\s:]+", re.I)
STREAMS = (
    ("GA-current", "GA-standalone", "GA, updated encoder"),
    ("GA-frozen", "GA-standalone", "GA, frozen encoder"),
    ("LIFT-sequential", "LIFT-standalone", "LIFT, sequential"),
)


def formatted_letter(raw):
    strict = letter(raw)
    if strict is not None:
        return strict
    line = next((value for value in raw.splitlines() if value.strip()), "")
    match = EXPLICIT_LETTER.search(line)
    return "ABCD".index((match[1] or match[2]).upper()) if match else None


def station_answer(raw, answers):
    stripped = STATION_LABEL.sub("", raw.strip())
    strict = any(exact(raw, answer) for answer in answers)
    return strict, strict or any(exact(stripped, answer) for answer in answers)


def station_choice(raw, options, *, strict=False):
    if strict:
        return letter(raw)
    explicit = formatted_letter(raw)
    if explicit is not None:
        return explicit
    matches = [i for i, name in enumerate(options) if station_answer(raw, [name])[1]]
    return matches[0] if len(matches) == 1 else None


def table(headers, rows):
    return "\n".join(
        "| " + " | ".join(map(str, row)) + " |"
        for row in (headers, ["---"] * len(headers), *rows)
    )


def quality(truth):
    from . import quality_choices

    saved = {}
    for method in ("base", "ga", "lift"):
        saved.update(generation_reads(method))
    version = sha(Path(quality_choices.__file__).read_bytes())
    choice_scores = {}
    for row in records(SCORES).values() if SCORES.exists() else ():
        key = row["condition"], row["question_id"]
        if row["version"] == version and saved.get(key, {}).get("key") == row["prediction_key"]:
            choice_scores[key] = row["predicted"]
    matched = set.intersection(
        *({qid for arm, qid in saved if arm == condition} for condition in ("Base", "ICL", "GA", "LIFT"))
    )
    if len(matched) != 19 or {truth["quality", q]["source_id"] for q in matched} != {ANCHOR}:
        raise ValueError("Unexpected common QuALITY cohort")

    def one(condition, questions):
        n = len(questions)
        strict = flex = invalid_strict = invalid_flex = rank = ranked = 0
        for qid in questions:
            key = condition, qid
            raw = saved[key]["raw"]
            gold = truth["quality", qid]["label"]
            parsed, formatted = letter(raw), formatted_letter(raw)
            strict += parsed == gold
            flex += formatted == gold
            invalid_strict += parsed is None
            invalid_flex += formatted is None
            if key in choice_scores:
                ranked += 1
                rank += choice_scores[key] == gold
        likelihood = f"{rank}/{ranked}" if ranked == n else f"Pending ({ranked}/{n} scored)"
        return (condition, n, strict, flex, f"{invalid_strict} → {invalid_flex}", likelihood)

    headers = ("Condition", "Questions", "Strict correct", "Format-tolerant correct",
               "Unparsed, strict → tolerant", "Likelihood correct")
    full = [one(condition, {q for arm, q in saved if arm == condition})
            for condition in ("Base", "ICL", "GA")]
    small = [one(condition, matched) for condition in ("Base", "ICL", "GA", "LIFT")]
    return table(headers, full), table(headers, small), digest(sorted(matched))


def controlled(truth, reads):
    questions = {
        qid: row for (bench, qid), row in truth.items()
        if bench == "c4" and row["world"] < 2 and row["block"] < 16
    }
    pairs = {
        (row["world"], row["index"]): qid for qid, row in questions.items() if row["wording"] == 1
    }
    canonical = {qid: pairs[row["world"], row["index"]]
                 for qid, row in questions.items() if row["wording"] == 0}

    def raw(qid, condition, mc):
        return reads["c4", qid, condition, mc][0]["raw"]

    def fmt(a, b, n):
        return f"{a}/{n} → {b}/{n}"

    capacity = []
    transfer = []
    for name, prefix in (
        ("ICL", "ICL"), ("GA, updated encoder", "GA-current"), ("GA, frozen encoder", "GA-frozen"),
        ("LIFT, pooled", "LIFT-pooled"), ("LIFT, sequential", "LIFT-sequential"),
        ("LIFT, independent TIES merge", "LIFT-TIES"), ("Single-record ICL", "record-oracle"),
    ):
        by_load = []
        for load in (8, 32, 128):
            condition = f"{prefix}@{load}" if prefix != "record-oracle" else prefix
            cohort = [(q, alt) for q, alt in canonical.items() if questions[q]["block"] < load // 8]
            n = len(cohort)
            columns = Counter()
            for q, alt in cohort:
                strict, tolerant = station_answer(raw(q, condition, False), questions[q]["answers"])
                alt_strict, alt_tolerant = station_answer(raw(alt, condition, False), questions[alt]["answers"])
                columns.update(strict=strict, tolerant=tolerant,
                               alt_strict=alt_strict, alt_tolerant=alt_tolerant,
                               both_strict=strict and alt_strict, both_tolerant=tolerant and alt_tolerant)
            by_load.append(fmt(columns["strict"] + columns["alt_strict"],
                               columns["tolerant"] + columns["alt_tolerant"], 2 * n))
            if load == 128:
                transfer.append((name, fmt(columns["strict"], columns["tolerant"], n),
                                 fmt(columns["alt_strict"], columns["alt_tolerant"], n),
                                 fmt(columns["both_strict"], columns["both_tolerant"], n)))
        capacity.append((name, *by_load))

    recurrence_rows = []
    for stream, isolated, name in STREAMS:
        for mode in ("strict", "letters or option text"):
            strict = mode == "strict"
            retained = Counter()
            new = Counter()
            votes = Counter()
            for qid in canonical:
                row = questions[qid]
                load = 8 * (1 + row["block"])
                gold = row["options"].index(row["answers"][0])
                arrival_raw = raw(qid, f"{stream}@{load}", True)
                arrival = station_choice(arrival_raw, row["options"], strict=strict)
                if load < 128 and arrival == gold:
                    at_end = station_choice(raw(qid, f"{stream}@128", True), row["options"], strict=strict)
                    retained.update(correct=at_end == gold, n=1)
                if load > 8:
                    standalone = station_choice(raw(qid, isolated, True), row["options"], strict=strict)
                    new.update(n=1, stream=arrival == gold, alone=standalone == gold)
                    explicit = letter(arrival_raw) if strict else formatted_letter(arrival_raw)
                    votes.update(letter_a=explicit == 0, unparsed=arrival is None)
            n = new["n"]
            recurrence_rows.append(
                (name, mode, f"{retained['correct']}/{retained['n']}",
                 f"{new['stream']}/{n}", f"{new['alone']}/{n}",
                 f"{votes['letter_a']}/{n}", votes["unparsed"])
            )
    gold_a = sum(questions[q]["options"][0] in questions[q]["answers"]
                 for q in canonical if questions[q]["block"] > 0)
    return (
        table(("Condition", "Original wording", "Alternate wording", "Correct under both"), transfer),
        table(("Condition", "8 facts", "32 facts", "128 facts"), capacity),
        table(("Condition", "Scoring", "Earlier correct kept", "New, stream", "New, alone",
               "Stream emits A", "Unparsed stream"), recurrence_rows),
        gold_a,
    )


def saved_controls():
    def load(name):
        with (RESULTS / f"table_{name}.csv").open(newline="") as handle:
            return {(r["dataset"], r["subgroup"], r["condition"], r["metric"]): r
                    for r in csv.DictReader(handle)}

    c3 = load("T07")
    chain = []
    for name, unassisted, assisted in (
        ("Base", "Base", "Base+A+B"),
        ("GA, updated encoder", "GA-current", "GA-current+A+B"),
        ("GA, independent TIES merge", "GA-TIES", "GA-TIES+A+B"),
        ("LIFT, independent TIES merge", "LIFT-TIES", "LIFT-TIES+A+B"),
        ("LIFT, pooled", "LIFT-pooled", "LIFT-pooled+A+B"),
        ("LIFT, sequential", "LIFT-sequential", "LIFT-sequential+A+B"),
    ):
        values = [c3["c3", "free:chain:joint", condition, "EM"] for condition in (unassisted, assisted)]
        chain.append((name, *(f"{v['numerator']}/{v['denominator']}" for v in values)))

    t10 = load("T10")
    preservation = []
    for label, bench, metric in (
        ("MMLU-Pro accuracy (1,400)", "mmlu_pro", "accuracy"),
        ("IFEval prompt-strict (541)", "ifeval", "prompt_strict"),
        ("Platinum strict (1,209)", "platinum", "strict"),
        ("Platinum flexible (1,209)", "platinum", "flexible"),
    ):
        conditions = ("Base", "Base+article@20007", "GA@20007", "LIFT@20007")
        values = [100 * float(t10[bench, "free", c, metric]["value"]) for c in conditions]
        preservation.append((label, *(f"{v:.1f}%" for v in values)))
    return (
        table(("Condition", "Memory or Base alone", "Same read with both passages"), chain),
        table(("Metric", "Base", "Base + same article", "GA", "LIFT"), preservation),
    )


def half_strength(truth, reads):
    from . import preservation_scale

    version = sha(Path(preservation_scale.__file__).read_bytes())
    rows = preservation_scale.cohort()
    complete = {}
    results = []
    for method, condition in (("ga", "GA"), ("lift", "LIFT")):
        path = RUN / "diagnostics" / f"d5-{method}.sqlite"
        raw = list(records(path).values()) if path.exists() else []
        current = {row["question_id"]: row for row in raw
                   if row["kind"] == "prediction" and row["version"] == version}
        complete[condition] = len(current)
        for benchmark, metric, name in (
            ("mmlu_pro", "accuracy", "MMLU-Pro"),
            ("ifeval", "prompt_strict", "IFEval prompt-strict"),
            ("platinum", "strict", "Platinum strict"),
            ("platinum", "flexible", "Platinum flexible"),
            ("quality", "accuracy", "QuALITY strict"),
            ("quality", "format_tolerant", "QuALITY format-tolerant"),
        ):
            qids = sorted(row["question_id"] for row in rows if row["benchmark"] == benchmark)
            if not set(qids) <= current.keys():
                continue
            n = len(qids)
            total = Counter()
            for qid in qids:
                ref = truth[benchmark, qid]
                qa = benchmark == "quality"
                arms = ("Base", "ICL", condition) if qa else (
                    "Base", "Base+article@20007", condition + "@20007"
                )
                base, article, full = [reads[benchmark, qid, arm, qa][0] for arm in arms]
                half = current[qid]
                if half["prompt_hash"] != full["prompt_hash"] or half["state"] != full["state"]:
                    raise ValueError("D5 generation used a different prompt or source checkpoint")
                if qa:
                    parse = letter if metric == "accuracy" else formatted_letter
                    outcomes = [parse(item["raw"]) == ref["label"] for item in (base, article, full, half)]
                else:
                    outcomes = [bool(score(benchmark, ref, item, False, condition)[metric])
                                for item in (base, article, full, half)]
                b, a, f, h = outcomes
                total.update(base=b, article=a, full=f, half=h, recovered=h and not f, lost=f and not h)
            results.append((name, condition, n, total["base"], total["article"], total["full"],
                            total["half"], total["recovered"], total["lost"]))
    if not results:
        return f"Half-strength coverage so far is GA {complete['GA']}/259 and LIFT {complete['LIFT']}/259."
    body = table(("Metric", "Method", "Questions", "Base", "Base + article", "Full strength",
                  "Half strength", "Right only at half", "Right only at full"), results)
    return ("Same-question counts for the 240 frozen capability probes and 19 QuALITY "
            "questions from article 20007. QuALITY uses full-context ICL in the Base + article column. "
            "Each model reuses its saved adapter at half its ordinary contribution. "
            "Rows appear when the entire benchmark subset is ready.\n\n" + body +
            f"\n\nReadout coverage is GA {complete['GA']}/259 and LIFT {complete['LIFT']}/259.")


def main():
    truth, _ = manifest()
    reads = observed()
    full_quality, small_quality, cohort_hash = quality(truth)
    transfer, capacity, recurrence, gold_a = controlled(truth, reads)
    chain, preservation = saved_controls()
    scale = half_strength(truth, reads)
    report = f"""# Analysis results and scoring checks

The original exact-match and single-letter scores remain the primary metrics. The formatting
checks rescore saved answers. The likelihood diagnostic uses the same prompts and model states.

## Faithful acquisition on QuALITY

Six articles with 105 questions across the three fully covered conditions.

{full_quality}

All four conditions on **19 matched questions from one article** (the shortest QuALITY
anchor, article 20007). Present these as a pilot on one article.

{small_quality}

Format-tolerant scoring accepts a clear leading answer letter followed by explanation
or an explicit answer marker. Likelihood scoring compares the next-token probabilities
of the four answer letters using the exact saved prompt and model state. This measures
forced-choice preference. Question IDs in the matched cohort have hash `{cohort_hash}`.
The 19-question pilot supports reporting the observed LIFT result with its denominator.
Small method differences on this single article are descriptive.

## Transfer across question wordings

At 128 facts per world, 256 facts in two worlds. Each cell shows strict → format-tolerant
exact match. The only extra normalization is removing one leading “Station” label.

{transfer}

The pooled LIFT result is strongly sensitive to answer formatting. The checkpoint supplies
the correct station under both wordings for nearly all facts once the label is accepted.

## Cumulative learning

Counts pool the two wordings. Cells show strict → format-tolerant exact match.

{capacity}

Same two-source chain questions, with and without both passages at read time.

{chain}

Pooled LIFT retains high answer content across these loads. Sequential recall and independent
merging fall behind at higher loads. Providing both passages rescues many chain answers
from the same adapted states. The independently merged GA states (mean, sum, and TIES)
also scored zero at all three loads under both scoring rules.

## Selective adaptation and general capabilities

All capability scores use the same questions within each benchmark, with one QuALITY article
as the source. The article is provided as input for the Base + article control.

{preservation}

For the synthetic location edit, LIFT also answered both locations correctly in 8/8 cases and
preserved 138/145 previously correct unrelated answers. IFEval and MMLU-Pro give different
estimates of capability loss. Platinum performance is sensitive to the answer extractor.

### Half-strength adapter diagnostic

{scale}

## Recursive adaptability

LIFT sequential gave the later value under both orders in **8/8** conflicts. Writing only
the latest source gave **6/8**. The ordered ICL control gave **1/8**, and both GA versions
gave **0/8** under the same exact scoring.

The stream test below includes correct earlier facts at their first exposure, including the
first block. The 240 new-fact comparisons start at the second block. The alternative scoring
accepts explicit answer letters and responses that match one of the four station choices
exactly, including an optional leading “Station” label.

{recurrence}

Always choosing A gives **{gold_a}/240** on the 240 new items. GA almost always selects A,
so its high retention of previously correct choices coincides with a repeated response
letter. The format-adjusted standalone comparison puts both GA stream conditions near
the same accuracy as their standalone state. For LIFT, accepting the option text makes the
in-stream and standalone new-fact totals similar, with the in-stream total slightly higher.
The loss of earlier correct LIFT answers remains visible under the alternative scoring.

## Interpretation

For the efficiency comparison, report the observed reduction in input tokens and the F1
on the matched questions. The write-time measurements are for one article.
For the conclusion, distinguish pooled recall from sequential writing and limit claims
to the models, sources, and readouts tested here.
"""
    path = RESULTS / "scoring_audit.md"
    atomic(path, report.encode())
    print(path)


if __name__ == "__main__":
    main()
