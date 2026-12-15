"""Score complete responses immediately and publish explicit benchmark coverage."""
import csv
import collections
import fcntl
import io
import json
import random
import re
import string
import sys
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache

from .benchmark72 import SEED, STUDY
from .report import observed, records, score
from .score import longbench_f1, normalized_em
from .store import ROOT, RUN, Records, atomic, read_jsonl


@lru_cache(maxsize=1)
def musique_metric():
    from .preservation import load_functions

    functions = load_functions(ROOT / "third_party/musique/metrics/answer.py",
                               ("normalize_answer", "get_tokens", "compute_exact", "compute_f1"))
    functions.update(re=re, string=string, collections=collections)
    return functions


def outputs():
    for path in sorted((STUDY / "observations").glob("*.sqlite")):
        prediction_file = STUDY / "predictions" / path.name
        if not prediction_file.is_file():
            continue
        predictions = records(prediction_file)
        for row in records(path).values():
            item = predictions.get(row["prediction_key"])
            if item is not None:
                yield row, item


def rank_outputs():
    for path in sorted((STUDY / "likelihood_links").glob("*.sqlite")):
        prediction_file = STUDY / "likelihood" / path.name
        if not prediction_file.is_file():
            continue
        predictions = records(prediction_file)
        for row in records(path).values():
            item = predictions.get(row["key"])
            if item is not None:
                yield row, item


def cached_fictionalqa():
    def load_cohort(directory):
        folder = directory / "manifests/fictionalqa"
        source_hashes = {r["source_id"]: r["source_hash"] for r in read_jsonl(folder / "writer/sources.jsonl")}
        queries = {r["question_id"]: r for r in read_jsonl(folder / "evaluator/queries.jsonl")}
        return source_hashes, queries

    before_sources, before_queries = load_cohort(RUN)
    after_sources, after_queries = load_cohort(STUDY)
    matches = {}
    for qid, row in after_queries.items():
        old = before_queries.get(qid)
        if (old and old["question"] == row["question"] and old["limit"] == row["limit"]
                and old["source_id"] == row["source_id"]
                and before_sources[old["source_id"]] == after_sources[row["source_id"]]):
            matches[qid] = old

    def same_condition(link):
        condition, qid = link["condition"], link["question_id"]
        if qid not in matches or link["source_id"] != matches[qid]["source_id"]:
            return False
        if condition in ("Base", "ICL", "GA"):
            return True
        return condition == "GA-mismatch" and matches[qid]["mismatch"] == after_queries[qid]["mismatch"]

    likelihood = {}
    for path in (RUN / "likelihood_links").glob("*fictionalqa.sqlite"):
        results = records(RUN / "likelihood" / path.name)
        for row in records(path).values():
            qid = row["question_id"]
            if (qid in matches and same_condition(row) and row["key"] in results
                    and set(matches[qid]["options"]) == set(after_queries[qid]["options"])):
                likelihood[qid, row["condition"]] = row, results[row["key"]]
    return same_condition, likelihood


@lru_cache(maxsize=1)
def rulearena_tokenizer():
    from .store import snapshot

    # The CPU scoring interpreter has an older Tokenizers build than the reader.
    site = str(ROOT / ".venvs/ga/lib/python3.10/site-packages")
    sys.path.insert(0, site)
    try:
        from tokenizers import Tokenizer
    finally:
        sys.path.remove(site)
    return Tokenizer.from_file(str(snapshot("base") / "tokenizer.json"))


def score_answer(row, prediction, mc, condition):
    benchmark = row["benchmark"]
    text, answers = prediction["raw"], row["answers"]
    if benchmark == "musique":
        metric = musique_metric()
        return {"EM": max(metric["compute_exact"](a, text) for a in answers),
                "F1": max(metric["compute_f1"](a, text) for a in answers)}
    if benchmark in ("counterfactual", "revision"):
        result = {"EM": alias_match(text, answers), "F1": longbench_f1(text, answers)}
        if row["role"] == "target" and benchmark == "revision":
            old, new = (alias_match(text, row[f"{value}_aliases"]) for value in ("old", "new"))
            result.update(old=old, new=new, neither=int(not old and not new))
        return result
    if benchmark == "qasper_composition":
        return score("qasper", row, prediction, False, condition)
    if benchmark == "detail":
        if row["matching"] == "semantic":
            return {}
        fine = alias_match(text, row["fine_aliases"])
        return {"coarse": max(fine, alias_match(text, row["coarse_aliases"])), "fine": fine}
    if benchmark == "rulearena":
        from .benchmark72_rulearena import score_nba

        metrics = score_nba(row, text)
        if "@" in condition:
            metrics["length cap"] = int(prediction.get("stop") == "length")
            tokens = prediction["completion_ids"]
            if len(tokens) > row["limit"]:
                shortened = rulearena_tokenizer().decode(tokens[:row["limit"]], skip_special_tokens=True)
                prefix = score_nba(row, shortened)
            else:
                prefix = metrics
            metrics["same run short accuracy"] = prefix["official problem accuracy"]
        return metrics
    if benchmark == "rulearena_recall":
        return {"recall accuracy": alias_match(text, answers)}
    return score(benchmark, row, prediction, mc, condition)


def alias_match(text, aliases):
    def clean(value):
        value = unicodedata.normalize("NFKC", value).casefold().strip()
        value = re.sub(r"^(?:answer\s*:\s*|the answer is\s+)", "", value)
        value = value.rstrip(".!?").strip()
        value = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", value)
        return " ".join(value.split())
    return int(bool(text.strip()) and any(clean(text) == clean(alias) for alias in aliases if alias.strip()))


def clustered_ci(pairs, draws=1000):
    rng = random.Random(SEED)
    samples = [(sum(value * weight for value, weight in group), sum(weight for _, weight in group))
               for group in pairs.values()]
    if len(samples) < 3:
        return "", ""
    values = []
    for _ in range(draws):
        chosen = rng.choices(samples, k=len(samples))
        values.append(sum(s for s, _ in chosen) / sum(n for _, n in chosen))
    values.sort()
    return values[int(draws * .025)], values[int(draws * .975)]


def weights(benchmark, metric, qids, truth):
    if benchmark == "ifeval" and metric.startswith("instruction_"):
        return {qid: len(truth[benchmark, qid]["ifeval"]["instruction_id_list"]) for qid in qids}
    if benchmark == "mmlu_pro" and metric == "accuracy":
        subjects = Counter(truth[benchmark, qid]["category"] for qid in qids)
        return {qid: 1 / subjects[truth[benchmark, qid]["category"]] for qid in qids}
    return dict.fromkeys(qids, 1)


def coverage_matrix(groups):
    def ids(benchmark, condition, subgroup, metric):
        return set(groups.get((benchmark, condition, subgroup, metric), {}))

    methods = ("GA", "LIFT", "PD")
    headings = ["| Experiment | GA | LIFT | PD | Full-study target |",
                "| --- | ---: | ---: | ---: | --- |"]
    rows = []
    rows.append(("1.1 Acquisition", [sum(len(ids(b, m, "all", "F1")) for b in
                                        ("qasper", "multifieldqa_en", "fictionalqa")) for m in methods],
                 "494 source questions"))
    rows.append(("1.2 Detail", [sum(len(v) for (b, c, _, metric), v in groups.items()
                                    if (b, c, metric) == ("detail", m, "fine")) for m in methods],
                 "240 validated probes"))
    rows.append(("1.3 Counterfactual sensitivity", [len(ids("counterfactual", m, "target-both-versions", "joint EM"))
                                                    for m in methods], "56 validated pairs"))
    rows.append(("2.1 Multi-hop transfer", [len(ids("musique", m, "joint", "F1")) for m in methods],
                 "64 released questions"))
    from .benchmark72_rulearena import authorized as rulearena_authorized

    if rulearena_authorized():
        rows.append(("2.2 Rule application", [len(ids("rulearena", m, "all", "official problem accuracy"))
                                              for m in methods], "216 released problems"))
        rows.append(("2.2 Rule recall", [len(ids("rulearena_recall", m, "recall", "recall accuracy"))
                                         for m in methods], "Up to 30 validated probes"))
    else:
        rows.append(("2.2 Rule application", ["held"]*3, "216 released problems; authorization pending"))
    rows.append(("3.1 Cumulative learning", [sum(len(set.intersection(*(
        ids("qasper_composition", m + "-" + arm, f"{load}-papers", "F1")
        for arm in ("joint", "mean", "sequential", "independent")))) for load in (1, 2, 4)) for m in methods],
        "71 question/load pairs with all four memory conditions"))
    rows.append(("3.2 Independent composition", [len(set.intersection(*(
        ids("musique", m + arm, "joint", "F1")
        for arm in ("", "-A", "-B", "-mean", "-sequential", "-mean+evidence")))) for m in methods],
        "64 released questions with all six memory conditions"))
    rows.append(("4.1 Sequential revision", [len(set.intersection(*(
        ids("revision", m + "-" + arm, "target-revised", "EM")
        for arm in ("independent-revised", "forward", "reverse")))) for m in methods],
        "56 target pairs with both arrival orders and an independent control"))
    rows.append(("4.2 Capability preservation", [sum(len(v) for (b, c, _, metric), v in groups.items()
        if c.startswith(m + "@") and ":scale-" not in c and
        metric == {"mmlu_pro": "accuracy", "platinum": "flexible", "ifeval": "prompt_strict"}.get(b))
        for m in methods], "894 prompts per source, six sources"))
    timing = defaultdict(lambda: defaultdict(set))
    for row in records(STUDY / "timing.sqlite").values():
        if row["status"] == "COMPLETE" and row["count"] == 1000:
            setup = row["dataset"], row["source_id"], tuple(row["questions"]), tuple(sorted(row["hardware"].items()))
            timing[setup][row["method"]].add(row["condition"])
    rows.append(("5.1 Repeated-query cost", [len({bench for (bench, _, _, _), methods_seen in timing.items()
        if {"full ICL", "prefix-cached ICL", "BM25"} <= methods_seen["base"]
        and {"memory", "memory + BM25"} <= methods_seen[method.lower()]}) for method in methods],
        "Two matched benchmarks through 1,000 queries"))
    rows.append(("5.2 Retrieval", [sum(len(ids(b, m + "+BM25", "all", "F1") & ids(b, m + "+E5", "all", "F1"))
                                     for b in ("qasper", "multifieldqa_en")) for m in methods],
                 "350 questions with both retrievers"))
    for name, values, planned in rows:
        headings.append("| " + " | ".join(map(str, (name, *values, planned))) + " |")
    return headings


@lru_cache(maxsize=None)
def synthesis_gpu_seconds(method, hashes):
    if method in ("base", "ga"):
        return 0.0
    if not hashes:
        return None
    if method == "pd":
        method = "lift"
    root = RUN / "synthesis"
    teacher = Records(root / "teacher_calls.sqlite")
    refs = Records(root / f"{method}_index.sqlite")
    corpora = Records(root / f"{method}.sqlite")
    try:
        elapsed = 0.0
        for source_hash in hashes:
            ref = refs.get(source_hash)
            corpus = corpora.get(ref["key"]) if ref else None
            if corpus is None:
                return None
            keys = corpus.get("call_keys")
            if keys is None:
                keys = [key for sentence in corpus["sentences"] for key in sentence["call_keys"]]
            elif method == "entigraph":
                keys = [*keys, *(relation["call_key"] for relation in corpus["relations"])]
            for key in keys:
                call = teacher.get(key)
                if call is None:
                    return None
                elapsed += call["seconds"] * call["runtime"]["devices"]
        return elapsed
    finally:
        teacher.db.close()
        refs.db.close()
        corpora.db.close()



def paired_adaptation_report(groups):
    """Show gains, losses, and coverage on identical questions."""
    lines = ["", "## Matched cumulative learning", "",
             "All four memory conditions are available for each included question. Scores are means on that intersection.",
             "", "| Papers | Questions | Method | Matched | Joint F1 | Sequential F1 | Mean merge F1 | Independent F1 |",
             "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for size in (1, 2, 4):
        for kind, suffix in (("All", ""), ("Earlier", "-earlier"), ("New", "-new")):
            for method in ("GA", "LIFT", "PD"):
                arms = [groups.get(("qasper_composition", f"{method}-{arm}", f"{size}-papers{suffix}", "F1"), {})
                        for arm in ("joint", "sequential", "mean", "independent")]
                common = set.intersection(*(set(arm) for arm in arms))
                if common:
                    scores = " | ".join(f"{100 * sum(arm[q] for q in common) / len(common):.1f}" for arm in arms)
                    lines.append(f"| {size} | {kind} | {method} | {len(common)} | {scores} |")

    lines.extend(("", "## Stale and unaffected answers in sequential revision", "",
                  "Each method uses the same questions in its independently written revised, forward, and reverse conditions.",
                  "", "| Method | Matched target pairs | Stale forward exact | Stale reverse exact | "
                  "Matched unaffected | Independent unaffected exact | Forward unaffected exact | Reverse unaffected exact |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"))
    for method in ("GA", "LIFT", "PD"):
        conditions = [f"{method}-{arm}" for arm in ("independent-revised", "forward", "reverse")]
        def collect(subgroup):
            scores = [groups.get(("revision", condition, subgroup, "EM"), {}) for condition in conditions]
            ids = set.intersection(*(set(arm) for arm in scores))
            return ids, [sum(arm[q] for q in ids) for arm in scores]
        target, _ = collect("target-revised")
        unaffected, retained = collect("unaffected-revised")
        if target:
            stale = [sum(groups.get(("revision", c, "target-revised", "old"), {}).get(q, 0) for q in target)
                     for c in conditions[1:]]
            cells = [method, len(target), *stale, len(unaffected), *retained]
            lines.append("| " + " | ".join(map(str, cells)) + " |")

    lines.extend(("", "## Capability losses among answers with an extracted answer", "",
                  "Each count is a matched question and adapter where Base is correct and the adapted output "
                  "passes the extraction gate. The MMLU-Pro fallback can pick up an incidental option letter, "
                  "and flexible GSM8K-Platinum can pick up an incidental number.",
                  "", "| Benchmark and scoring | Method | Base-correct and adapted parseable | Adapted becomes wrong |",
                  "| --- | --- | ---: | ---: |"))
    checks = (("mmlu_pro", "accuracy", "invalid"), ("platinum", "strict", "strict_invalid"),
              ("platinum", "flexible", "flexible_invalid"))
    for benchmark, metric, invalid_metric in checks:
        base = groups.get((benchmark, "Base", "all", metric), {})
        for method in ("GA", "LIFT", "PD"):
            eligible = wrong = 0
            for (bench, condition, subgroup, name), adapted in groups.items():
                if (bench, subgroup, name) != (benchmark, "all", metric):
                    continue
                if not condition.startswith(method + "@") or ":scale-" in condition:
                    continue
                invalid = groups.get((benchmark, condition, "all", invalid_metric), {})
                common = {q for q in set(base) & set(adapted) & set(invalid) if base[q] and not invalid[q]}
                eligible += len(common)
                wrong += sum(not adapted[q] for q in common)
            if eligible:
                lines.append(f"| {benchmark} {metric} | {method} | {eligible} | {wrong} |")
    return lines


def expanded_comparison_report(groups):
    lines = []
    budgets = sorted({int(condition.rsplit("@", 1)[1]) for benchmark, condition, _, _ in groups
                      if benchmark == "rulearena" and "@" in condition})
    for budget in budgets:
        lines.extend(("", f"## RuleArena application with {budget:,} output tokens", "",
                      "The original results are paired by scenario. Scoring the first 1,536 tokens of the new "
                      "responses and then the complete responses isolates the effect of the output cap on those "
                      "same generations. The diagnostics show verdict extraction failures and output-limit stops.", "",
                      "| Condition | Matched out of 216 | Original run correct | New run first 1,536 tokens correct | New run full correct | New unparsed | New at cap |",
                      "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"))
        for condition in ("Base", "ICL", "GA", "GA+rules", "LIFT", "LIFT+rules", "PD", "PD+rules"):
            new = f"{condition}@{budget}"
            arms = [groups.get(("rulearena", label, "all", metric), {}) for label, metric in (
                (condition, "official problem accuracy"), (new, "same run short accuracy"), (new, "official problem accuracy"),
                (new, "unparsed"), (new, "length cap"))]
            common = set.intersection(*(set(arm) for arm in arms))
            values = [str(sum(arm[qid] for qid in common)) for arm in arms] if common else ["—"] * len(arms)
            lines.append("| " + " | ".join([condition, str(len(common)), *values]) + " |")

    if any(condition.endswith("-TIES") or condition.endswith("-sum") for _, condition, _, _ in groups):
        lines.extend(("", "## Matched SUM and TIES comparisons", "",
                      "F1 on the question intersection across every displayed arm within each row. "
                      "TIES uses the pinned authors' sign and disjoint mean convention, with a 20% global "
                      "retention threshold over effective reader deltas including implicit unchanged zeros. "
                      "The one-paper rows use the original single adapter for every condition."))
        shared = (("Sequential", "-sequential"), ("Mean", "-mean"), ("SUM", "-sum"), ("TIES", "-TIES"))
        qasper = (("Joint", "-joint"), *shared, ("Independent", "-independent"))
        musique = (("A alone", "-A"), ("B alone", "-B"), ("Joint", ""), *shared)
        for benchmark, name, cohorts, columns in (
            ("qasper_composition", "Qasper cumulative learning", ("1-papers", "2-papers", "4-papers"), qasper),
            ("musique", "MuSiQue composition", ("joint", "joint-cross-group"), musique),
        ):
            lines.extend(("", "### " + name, "",
                          "| Cohort | Method | Matched | " + " | ".join(label for label, _ in columns) + " |",
                          "| --- | --- | ---: |" + " ---: |" * len(columns)))
            for cohort in cohorts:
                for method in ("GA", "LIFT", "PD"):
                    arms = [groups.get((benchmark, method + suffix, cohort, "F1"), {}) for _, suffix in columns]
                    common = set.intersection(*(set(arm) for arm in arms))
                    scores = ([f"{100 * sum(arm[qid] for qid in common) / len(common):.1f}" for arm in arms]
                              if common else ["—"] * len(arms))
                    lines.append("| " + " | ".join([cohort, method, str(len(common)), *scores]) + " |")
    return lines


def headline_scores(groups, readouts):
    """Show one score per comparison for acquisition and reviewed answers."""
    lines = ["", "## FictionalQA multiple-choice accuracy", "",
             "Each question is scored by ranking its four answer options by continuation likelihood.",
             "", "| Condition | Questions | Correct with matching memory or baseline | Correct with unrelated memory |",
             "| --- | ---: | ---: | ---: |"]
    for condition in ("Base", "ICL", "GA", "LIFT", "PD"):
        scores = groups.get(("fictionalqa", condition, "all", "MC accuracy"), {})
        unrelated = groups.get(("fictionalqa", condition + "-mismatch", "all", "MC accuracy"), {})
        common = scores.keys() & unrelated.keys() if unrelated else scores.keys()
        if common:
            right = int(sum(scores[q] for q in common))
            mismatch = str(int(sum(unrelated[q] for q in common))) if unrelated else "—"
            lines.append(f"| {condition} | {len(common)} | {right} | {mismatch} |")

    ledger = STUDY / "evaluator_only/answer_score_audit.jsonl"
    if not ledger.is_file():
        return lines
    confirmed = defaultdict(set)
    for row in read_jsonl(ledger):
        bench, qid, condition = (row[k] for k in ("benchmark", "question_id", "condition"))
        readout = readouts.get((bench, qid, condition, False))
        if readout is None or readout[1]["key"] != row["prediction_key"]:
            continue
        for metric in row["metrics"]:
            confirmed[bench, condition, metric].add(qid)

    def counts(bench, condition, metric, scores, qids):
        extra = confirmed.get((bench, condition, metric), set())
        right = sum(bool(scores[q] or q in extra) for q in qids)
        return f"{right}/{len(qids)}"

    lines.extend(("", "## Confirmed correct answers", "",
                  "Counts include answers that match an accepted reference and equivalent answers verified "
                  "individually. Ambiguous responses and competing answers receive no added credit. "
                  "Review targeted likely formatting misses, so these are minimum confirmed counts.", "",
                  "| Experiment | Condition | Check | Confirmed correct |", "| --- | --- | --- | ---: |"))
    for (bench, condition, subgroup, metric), scores in sorted(groups.items()):
        if not scores:
            continue
        if (bench == "detail" and subgroup in {"date", "number"} and metric in {"coarse", "fine"}
                or bench == "rulearena_recall" and subgroup == "recall" and metric == "recall accuracy"):
            label, check = ("Detail recall", f"{subgroup}, {metric}") if bench == "detail" else ("NBA rule recall", "Rule recall")
            lines.append(f"| {label} | {condition} | {check} | "
                         f"{counts(bench, condition, metric, scores, set(scores))} |")
        if (bench, subgroup, metric) == ("counterfactual", "target-both-versions", "joint EM"):
            original = groups[bench, condition, "target-original", "EM"]
            revised = groups[bench, condition, "target-revised", "EM"]
            extra = confirmed.get((bench, condition, "EM"), set())
            inclusive = 0
            for qid in scores:
                before = qid.rsplit("/", 1)[0] + "/original"
                inclusive += bool((original[before] or before in extra) and (revised[qid] or qid in extra))
            lines.append(f"| Counterfactual | {condition} | Both target versions | {inclusive}/{len(scores)} |")

    lines.extend(("", "| Matched revised targets | Independent revised | Forward order | Reverse order |",
                  "| --- | ---: | ---: | ---: |"))
    for method in ("ICL", "GA", "LIFT", "PD"):
        arms = ("forward", "reverse") if method == "ICL" else ("independent-revised", "forward", "reverse")
        conditions = [f"{method}-{arm}" for arm in arms]
        pools = [groups.get(("revision", c, "target-revised", "EM"), {}) for c in conditions]
        common = set.intersection(*(set(pool) for pool in pools))
        if common:
            cells = [counts("revision", c, "EM", pool, common) for c, pool in zip(conditions, pools)]
            if method == "ICL":
                cells.insert(0, "—")
            lines.append("| " + " | ".join((method, *cells)) + " |")
    return lines


def cumulative_resources():
    """Measure frozen source length and saved adapter size by Qasper load."""
    from statistics import median

    from .benchmark72_write import index
    from .store import sha

    folder = STUDY / "manifests/qasper"
    loads_file = folder / "evaluator/composition_source_loads.json"
    if not loads_file.is_file():
        return []
    source_loads = json.loads(loads_file.read_text())["tokens_by_joined_source_hash"]
    layout = json.loads((folder / "design.json").read_text())
    sources = {r["source_id"]: r for r in read_jsonl(folder / "writer/sources.jsonl")}
    ga = {}
    for directory in (RUN, STUDY):
        for path in sorted((directory / "writes").glob("*ga*.sqlite")):
            for row in records(path).values():
                if (row.get("status") == "COMPLETE" and "disk_bytes" in row
                        and "source_hash" in row and not row.get("frozen")):
                    ga[row["source_hash"], row.get("parent")] = row
    by_method = {"GA": ga, "LIFT": index("lift"), "PD": index("pd")}
    lines = ["", "## Qasper source load and adapter storage", "",
             "Source tokens use the frozen Mistral tokenizer before the chat template. Storage is serialized adapter size.",
             "", "| Papers | Source tokens across collections, min–max | Method | Joint states | Joint median MiB | Sequential states | Sequential median MiB |",
             "| ---: | ---: | --- | ---: | ---: | ---: | ---: |"]
    for load in (1, 2, 4):
        collection_sources = [[sources[sid] for sid in group[:load]] for group in layout["collections"]]
        texts = ["\n\n".join(doc["text"] for doc in collection) for collection in collection_sources]
        lengths = [source_loads[sha(text.encode())] for text in texts]
        for method, states in by_method.items():
            joint, sequential = [], []
            for collection, text in zip(collection_sources, texts):
                hashes = [doc["source_hash"] for doc in collection]
                joined = (sha(text.encode()), None) if method == "GA" else (tuple(hashes), None)
                if joined in states:
                    joint.append(states[joined]["disk_bytes"] / 2**20)
                parent = None
                chain = None
                for source_hash in hashes:
                    request = (source_hash, parent) if method == "GA" else ((source_hash,), parent)
                    chain = states.get(request)
                    if chain is None:
                        break
                    parent = chain["key"]
                if chain is not None:
                    sequential.append(chain["disk_bytes"] / 2**20)
            jmed = f"{median(joint):.1f}" if joint else "—"
            smed = f"{median(sequential):.1f}" if sequential else "—"
            lines.append(f"| {load} | {min(lengths):,}–{max(lengths):,} | {method} | "
                         f"{len(joint)} | {jmed} | {len(sequential)} | {smed} |")
    return lines


def timing_report(timer, groups, readouts):
    from .benchmark72_write import index

    timings = {}
    for directory in (RUN, STUDY):
        for path in (directory / "writes").glob("*ga*.sqlite"):
            timings.update({key: row for key, row in records(path).items() if "seconds" in row})
    for method in ("lift", "pd"):
        timings.update({row["key"]: row for row in index(method).values()})
    dense_cost = STUDY / "metrics/native_write_costs.sqlite"
    if dense_cost.is_file():
        for key, row in records(dense_cost).items():
            timings[key] = {**timings.get(key, {}), **row}

    lines = ["", "## Actual repeated-read workloads", "",
             "Timings use benchmark prompts, single-query batches and 32 fixed greedy decoding steps. "
             "Prefix caching requires exact decoding agreement with ordinary ICL. Totals add per-source teacher and writer "
             "GPU-seconds to inference GPU-seconds and exclude one-time GA hypernetwork training. Benchmark QA F1 "
             "uses the separately saved standard-length responses on the distinct questions exercised by each "
             "checkpoint, with the same memory state. The 32-step timing responses were discarded. "
             "Job 8939180 is the 10-query smoke test.", "",
             "| Benchmark | Job | Method | Read condition | Queries | Cached tokens | Prefill s | Read s | Setup s | "
             "Synthesis GPU-s | Write s | Writer GPUs | Saved memory bytes | Total GPU-s | Benchmark QA F1 | GPU |",
             "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    comparisons = defaultdict(dict)
    workload_ids = {}
    cached_baselines = defaultdict(lambda: defaultdict(dict))
    pd_writes = {}
    labels = {"base": "Base", "ga": "GA", "lift": "LIFT", "pd": "PD"}
    baselines = {"full ICL": "ICL", "prefix-cached ICL": "ICL", "BM25": "Base+BM25"}
    measurements = sorted((row for row in records(timer).values() if row["status"] == "COMPLETE" and row["method"] in labels),
                          key=lambda row: (row["dataset"], row["job"], row["method"], row["condition"], row["count"]))

    def fmt(value):
        return f"{value:.3f}" if value is not None else "pending"

    for row in measurements:
        name, job, method, variant, count = (row[key] for key in ("dataset", "job", "method", "condition", "count"))
        write = timings.get(row.get("state"), {})
        seconds = write.get("seconds", 0 if method == "base" else None)
        devices = write.get("training_gpus", write.get("world_size", 1)) if method != "base" else 0
        synth = synthesis_gpu_seconds(method, tuple(write.get("source_hashes", ())))
        total = None if seconds is None or synth is None else synth + seconds * devices + row["setup_seconds"] + row["read_seconds"]
        if method == "pd" and write:
            pd_writes[name, row["source_id"]] = (synth, write)
        group = name, row["source_id"], job
        workload = name, row["source_id"], tuple(row["questions"]), tuple(sorted(row["hardware"].items()))
        workload_ids[group] = workload
        comparisons[group][method, variant, count] = total
        if method == "base" and variant == "prefix-cached ICL":
            cached_baselines[workload][job][count] = total
        label = baselines.get(variant, labels[method] + ("+BM25" if variant == "memory + BM25" else ""))
        scores = groups.get((name, label, "all", "F1"), {})
        questions = list(dict.fromkeys(row["questions"][:count]))
        values = []
        for qid in questions:
            readout = readouts.get((name, qid, label, False))
            if qid in scores and readout and (row["state"] is None or readout[0]["state"] == row["state"]):
                values.append(scores[qid])
        f1 = sum(values) / len(values) if values and len(values) == len(questions) else None
        disk = write.get("disk_bytes", 0 if method == "base" else "pending")
        cached = row.get("cached_prefix_tokens", "unknown" if variant == "prefix-cached ICL" else 0)
        lines.append(f'| {name} | {job} | {method} | {variant} | {count} | {cached} | {row["total_prefill_seconds"]:.3f} | '
                     f'{row["read_seconds"]:.3f} | {row["setup_seconds"]:.3f} | {fmt(synth)} | {fmt(seconds)} | '
                     f'{devices} | {disk} | {fmt(total)} | {fmt(f1)} | {row["hardware"]["device"]} |')
    if pd_writes:
        lines.extend(("", "The standalone PD cost includes the measured Qwen cost for the shared source corpus. "
                      "The joint study reuses those questions. Teacher-distribution time is included in distillation time.", "",
                      "| Benchmark | Question generation GPU-s | Mistral answer s | Teacher distributions s | Distillation s |",
                      "| --- | ---: | ---: | ---: | ---: |"))
        for (name, _), (synth, write) in sorted(pd_writes.items()):
            lines.append(f'| {name} | {fmt(synth)} | {fmt(write.get("trajectory_seconds"))} | '
                         f'{fmt(write.get("teacher_forward_seconds"))} | {fmt(write.get("training_seconds"))} |')
    lines.extend(("", "Separate timing jobs are paired only for prefix caching, using identical question order, source, "
                  "device, runtime, precision, batch size, and decoding budget.", "",
                  "| Benchmark | Memory job | Baseline job | Memory | Baseline | First measured break-even |",
                  "| --- | --- | --- | --- | --- | --- |"))
    for group, rows in sorted(comparisons.items()):
        name, _, job = group
        for method in sorted({method for method, _, _ in rows if method != "base"}):
            for baseline in baselines:
                base_job = job
                base_rows = {n: v for (m, arm, n), v in rows.items() if m == "base" and arm == baseline}
                if baseline == "prefix-cached ICL":
                    candidates = cached_baselines.get(workload_ids[group], {})
                    if candidates:
                        best_job, best_rows = max(candidates.items(), key=lambda item: (max(item[1]), item[0] == job))
                        if max(best_rows) > max(base_rows, default=0):
                            base_job, base_rows = best_job, best_rows
                paired = {n: cost <= base_rows[n] for (m, arm, n), cost in rows.items()
                          if m == method and arm == "memory" and cost is not None and base_rows.get(n) is not None}
                if paired:
                    first = min((count for count, crossed in paired.items() if crossed), default=None)
                    result = str(first) if first else f"None observed through {max(paired)}"
                    lines.append(f"| {name} | {job} | {base_job} | {labels[method]} | {baseline} | {result} |")
    return lines


def main():
    truth = {}
    for path in sorted((STUDY / "manifests").glob("*/evaluator/queries.jsonl")):
        for row in read_jsonl(path):
            truth[row["benchmark"], row["question_id"]] = row
    relevant = {"qasper", "multifieldqa_en"}
    reusable_longbench = set()
    for dataset in relevant:
        folder = f"manifests/{dataset}"
        before = {r["source_id"]: r["source_hash"] for r in read_jsonl(RUN / folder / "writer/sources.jsonl")}
        after = {r["source_id"]: r["source_hash"] for r in read_jsonl(STUDY / folder / "writer/sources.jsonl")}
        for row in read_jsonl(RUN / folder / "evaluator/queries.jsonl"):
            key = dataset, row["question_id"]
            sid = row["source_id"]
            if row == truth.get(key) and sid in before and before[sid] == after.get(sid):
                reusable_longbench.add(key)
    prior = observed()
    matching_fq, cached_ranks = cached_fictionalqa()
    earlier_capabilities = {(r["benchmark"], r["question_id"]): r for r in
                            read_jsonl(RUN / "manifests/preservation/evaluator/queries.jsonl")}
    reusable_base = {key for key, row in earlier_capabilities.items()
                     if key in truth and all(row[field] == truth[key][field]
                                            for field in ("question", "answers", "limit"))}
    readouts = {key: (row, pred) for key, (pred, row) in prior.items()
               if (key[:2] in reusable_longbench and not key[3] and not pred.get("icl_truncated") and key[2] in
                   {"Base", "ICL", "GA", "LIFT", "Base+BM25", "GA+BM25", "Base+E5", "GA+E5"})
               or (key[0] == "fictionalqa" and not key[3] and matching_fq(row))
               or (key[2] == "Base" and not key[3] and key[:2] in reusable_base)}
    for row, item in outputs():
        if row["condition"].startswith("EntiGraph"):
            continue
        key = (row["benchmark"], row["question_id"], row["condition"], row["mc"])
        if key[:2] in truth:
            readouts[key] = row, item
    groups = defaultdict(dict)
    blocked = defaultdict(set)
    instance = []

    def add(benchmark, qid, condition, metric, value):
        row = truth[benchmark, qid]
        subgroups = [row.get("role", "all")]
        if benchmark == "rulearena":
            subgroups.append("all")
        if benchmark == "musique" and row["cross_group"]:
            subgroups.append(row["role"] + "-cross-group")
        if benchmark == "qasper_composition":
            subgroups.append(row["role"] + ("-new" if row["newly_added"] else "-earlier"))
        if benchmark in ("counterfactual", "revision"):
            subgroups.append(row["role"] + "-" + row["version"])
        for subgroup in subgroups:
            groups[benchmark, condition, subgroup, metric][qid] = value
        instance.append((benchmark, condition, qid, metric, value))

    for (benchmark, qid, condition, mc), (_, pred) in sorted(readouts.items()):
        if pred.get("status") != "COMPLETE":
            blocked[benchmark, condition].add(qid)
            continue
        for metric, value in score_answer(truth[benchmark, qid], pred, mc, condition).items():
            add(benchmark, qid, condition, metric, value)
    prior_options = {r["question_id"]: r["options"] for r in
                     read_jsonl(RUN / "manifests/fictionalqa/evaluator/queries.jsonl")}
    cached_ranks.update({(link["question_id"], link["condition"]): (link, pred) for link, pred in rank_outputs()})
    for link, pred in cached_ranks.values():
        benchmark, qid, condition = (link[k] for k in ("benchmark", "question_id", "condition"))
        if (benchmark, qid) not in truth or pred.get("status") != "COMPLETE":
            continue
        ref = truth[benchmark, qid]
        options = ref["options"]
        old = prior_options.get(qid, [])
        scoring_order = old if set(old) == set(options) else options
        label = link["label"]
        if (len(pred["sum_logp"]) != len(scoring_order) or not 0 <= label < len(scoring_order)
                or scoring_order[label] != options[ref["label"]]):
            blocked[benchmark, condition].add(qid)
            continue
        scores = dict(zip(scoring_order, pred["sum_logp"]))
        for metric, values in (("MC accuracy", scores),
                               ("MC character-normalized accuracy", {opt: value / len(opt) for opt, value in scores.items()})):
            choice = max(scoring_order, key=values.__getitem__)
            add(benchmark, qid, condition, metric, int(choice == options[ref["label"]]))
    semantic = STUDY / "evaluator_only/detail_grades.sqlite"
    resolved_failures = 0
    if semantic.is_file():
        calls = Records(semantic.with_name("gpt6.sqlite"))
        try:
            for grade in records(semantic).values():
                key = grade["benchmark"], grade["question_id"], grade["condition"], False
                if key not in readouts or readouts[key][1]["key"] != grade["prediction_key"]:
                    continue
                metrics = grade["metrics"]
                if grade["status"] == "UNRESOLVED":
                    judgments = [(calls.get(call) or {}).get("parsed") for call in grade["call_keys"]]
                    if (len(judgments) == 2 and all(v and v.get("verdict") == "fail" for v in judgments)
                            and all(judgments[0][m] == judgments[1][m] for m in ("coarse", "fine"))):
                        metrics = {m: int(judgments[0][m]) for m in ("coarse", "fine")}
                        resolved_failures += 1
                    else:
                        blocked[key[0], key[2]].add(key[1])
                for metric, value in metrics.items():
                    add(key[0], key[1], key[2], metric, value)
        finally:
            calls.db.close()

    for (benchmark, condition, subgroup, metric), scores in list(groups.items()):
        if benchmark != "musique" or not subgroup.startswith("joint") or metric not in ("F1", "EM"):
            continue
        eligible = {}
        for qid, value in scores.items():
            episode = truth[benchmark, qid]["episode"]
            suffix = "-cross-group" if subgroup.endswith("-cross-group") else ""
            atomics = [groups.get((benchmark, condition, f"hop{i}{suffix}", "EM"), {}).get(f"{episode}/hop{i}")
                       for i in (1, 2)]
            if atomics == [1, 1]:
                eligible[qid] = value
        groups[benchmark, condition, subgroup + "-both-hops-correct", metric] = eligible
    for subtype in ("joint", "joint-cross-group"):
        available = [c for c in ("ICL", "GA", "LIFT", "PD")
                     if (("musique", c, subtype + "-both-hops-correct", "EM") in groups)]
        if len(available) >= 2:
            common = set.intersection(*(set(groups["musique", c, subtype + "-both-hops-correct", "EM"])
                                        for c in available))
            for method in available:
                for metric in ("F1", "EM"):
                    pool = groups["musique", method, subtype, metric]
                    groups["musique", method, subtype + "-common-both-hops", metric] = {
                        qid: pool[qid] for qid in common}
    for (benchmark, condition, subgroup, metric), revised in list(groups.items()):
        if benchmark != "counterfactual" or metric != "EM" or not subgroup.endswith("-revised"):
            continue
        prefix = subgroup.removesuffix("-revised")
        original = groups.get((benchmark, condition, prefix + "-original", metric), {})
        pairs = {qid: original[qid.rsplit("/", 1)[0] + "/original"]
                 for qid in revised if qid.rsplit("/", 1)[0] + "/original" in original}
        groups[benchmark, condition, prefix + "-both-versions", "joint EM"] = {
            qid: value * revised[qid] for qid, value in pairs.items()}
        groups[benchmark, condition, prefix + "-original-correct", "conditional EM"] = {
            qid: revised[qid] for qid, value in pairs.items() if value}
    for (benchmark, condition, subgroup, metric), coarse in list(groups.items()):
        if benchmark == "detail" and metric == "coarse":
            matching_fine = groups.get((benchmark, condition, subgroup, "fine"), {})
            groups[benchmark, condition, subgroup, "fine given coarse"] = {
                qid: matching_fine[qid] for qid, value in coarse.items() if value and qid in matching_fine}

    n_by_group = defaultdict(int)
    violation_counts = Counter()
    for (benchmark, qid), row in truth.items():
        n_by_group[benchmark, row.get("role", "all")] += 1
        if benchmark == "rulearena":
            n_by_group[benchmark, "all"] += 1
            if row["violation"]:
                violation_counts.update((row["role"], "all"))
        if benchmark == "musique" and row["cross_group"]:
            n_by_group[benchmark, row["role"] + "-cross-group"] += 1
        if benchmark == "qasper_composition":
            n_by_group[benchmark, row["role"] + ("-new" if row["newly_added"] else "-earlier")] += 1
        if benchmark in ("counterfactual", "revision"):
            n_by_group[benchmark, row["role"] + "-" + row["version"]] += 1
        if (benchmark == "counterfactual" and row["version"] == "revised"
                and (benchmark, qid.rsplit("/", 1)[0] + "/original") in truth):
            n_by_group[benchmark, row["role"] + "-both-versions"] += 1
    lines = ["# Released-benchmark memory study", "", "## Detailed benchmark scores", "",
             "Counts show the frozen cohort size and completed observations.", "",
             "Token F1 for Qasper, MultiFieldQA, and MuSiQue measures overlap with the reference. "
             "It can give partial credit for incorrect facts and discount equivalent wording. "
             "GSM8K-Platinum evaluates extracted numbers, IFEval evaluates instruction compliance, "
             "and RuleArena problem accuracy evaluates the required structured decision.", "",
             "| Benchmark | Condition | Subgroup | Metric | Scored | Cohort | Mean | Sum |",
             "| --- | --- | --- | --- | ---: | ---: | ---: | ---: |"]
    contrasts = []
    for (benchmark, condition, subgroup, metric), values in sorted(groups.items()):
        if not values:
            continue
        planned = (n_by_group[benchmark, subgroup] or "conditional") if metric != "fine given coarse" else "conditional"
        if benchmark == "rulearena" and metric in ("illegal operation", "problematic team"):
            planned = violation_counts[subgroup]
        n = len(values)
        weight = weights(benchmark, metric, values.keys(), truth)
        weighted = sum(values[qid] * weight[qid] for qid in values)
        average = weighted / sum(weight.values())
        total = weighted if benchmark == "ifeval" and metric.startswith("instruction_") else sum(values.values())
        lines.append(f"| {benchmark} | {condition} | {subgroup} | {metric} | {n} | {planned} | {average:.4f} | {total:.3f} |")
        references = ["Base", "ICL"]
        if ":scale-" in condition:
            scale_zero = condition.rsplit(":scale-", 1)[0] + ":scale-0"
            references.insert(0, scale_zero)
        if "@" in condition and benchmark in ("platinum", "ifeval", "mmlu_pro"):
            references.append("Base+article@" + condition.split("@", 1)[1])
        if condition.endswith(("+BM25", "+E5")) and condition.split("+")[0] != "Base":
            method, retrieved = condition.split("+", 1)
            references.extend((method, "Base+" + retrieved))
        if benchmark.startswith("rulearena") and condition.endswith("+rules"):
            references.append(condition.removesuffix("+rules"))
        if benchmark == "fictionalqa" and condition in ("GA", "LIFT", "PD"):
            references.extend((condition + "-mismatch", condition + "-mismatch-pilot"))
        if benchmark == "qasper_composition" and condition.endswith(("-joint", "-sequential", "-mean")):
            references.append(condition.rsplit("-", 1)[0] + "-independent")
        for control in references:
            if condition == control:
                continue
            ref = groups.get((benchmark, control, subgroup, metric), {})
            common = sorted(set(values) & set(ref))
            if not common:
                continue
            grouped = defaultdict(list)
            weight = weights(benchmark, metric, common, truth)
            for qid in common:
                row = truth[benchmark, qid]
                if benchmark == "rulearena":
                    cluster = qid
                elif benchmark == "rulearena_recall":
                    cluster = row["section"]
                else:
                    cluster = row.get("event") or row.get("episode") or row.get("source_id") or qid
                grouped[cluster].append((values[qid] - ref[qid], weight[qid]))
            lo, hi = clustered_ci(grouped)
            contrasts.append((benchmark, condition, control, subgroup, metric, len(common), len(grouped),
                              sum((values[qid] - ref[qid]) * weight[qid] for qid in common) / sum(weight.values()),
                              lo, hi))
    if blocked:
        lines.extend(("", "## Unavailable responses", ""))
        for (benchmark, condition), ids in sorted(blocked.items()):
            lines.append(f"- {benchmark} {condition} has {len(ids)} blocked questions.")
    support_path = STUDY / "manifests/qasper/evaluator/retrieval_support.jsonl"
    evidence = {(r["question_id"], r["retriever"]): r["evidence_status"]
                for r in read_jsonl(support_path)} if support_path.exists() else {}
    retrieval = []
    for dataset in sorted(relevant):
        for method in ("GA", "LIFT", "PD"):
            memory = groups.get((dataset, method, "all", "EM"), {})
            for name in ("BM25", "E5"):
                external = groups.get((dataset, "Base+" + name, "all", "EM"), {})
                hybrid = groups.get((dataset, method + "+" + name, "all", "EM"), {})
                ids = set(memory) & set(external) & set(hybrid)
                strata = defaultdict(set)
                for qid in ids:
                    strata["all"].add(qid)
                    if dataset == "qasper":
                        strata[evidence.get((qid, name), "unverified")].add(qid)
                for subset, seen in sorted(strata.items()):
                    pairs = [(memory[qid], external[qid], hybrid[qid]) for qid in seen]
                    retrieval.append((dataset, method, name, subset, len(pairs),
                                      sum(m and not e for m,e,h in pairs), sum(e and not m for m,e,h in pairs),
                                      sum(e and m for m,e,h in pairs), sum(not e and not m for m,e,h in pairs),
                                      sum(h and not m for m,e,h in pairs), sum(h and not e for m,e,h in pairs),
                                      sum(e and not h for m,e,h in pairs)))
    if retrieval:
        lines.extend(("", "## Paired retrieval outcomes", "",
                      "| Dataset | Memory | Retriever | Evidence | Matched | Memory only right | Retrieval only right | Both right | Neither right | Hybrid repairs memory | Hybrid helps retrieval | Hybrid hurts retrieval |",
                      "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"))
        lines.extend("| " + " | ".join(map(str, row)) + " |" for row in retrieval)
    hop_diagnostics = []
    for subtype in ("joint", "joint-cross-group"):
        suffix = "-cross-group" if subtype == "joint-cross-group" else ""
        for condition in ("GA", "LIFT", "PD", "GA-mean", "LIFT-mean", "PD-mean"):
            targets = groups.get(("musique", condition, subtype, "EM"), {})
            assisted = groups.get(("musique", condition + "+evidence", subtype, "EM"), {})
            atomics = [groups.get(("musique", condition, f"hop{i}{suffix}", "EM"), {}) for i in (1, 2)]
            counts = Counter()
            for qid, joint in targets.items():
                if qid not in assisted:
                    continue
                eid = truth["musique", qid]["episode"]
                parts = [state.get(f"{eid}/hop{i}") for i, state in enumerate(atomics, start=1)]
                if None in parts:
                    continue
                counts.update(n=1, joint_correct=bool(joint), missing_constituent=not joint and not all(parts),
                              both_constituents_joint_wrong=not joint and all(parts),
                              evidence_restored=not joint and bool(assisted[qid]),
                              incorrect_with_evidence=not bool(assisted[qid]))
            if counts["n"]:
                hop_diagnostics.append((condition, subtype, *(counts[k] for k in (
                    "n", "joint_correct", "missing_constituent", "both_constituents_joint_wrong",
                    "evidence_restored", "incorrect_with_evidence"))))
    if hop_diagnostics:
        lines.extend(("", "## MuSiQue reasoning diagnostics", "",
                      "| Condition | Cohort | Matched | Joint correct | Joint wrong and a hop missed | Both hops right and joint wrong | Evidence rescued | Wrong with evidence |",
                      "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"))
        lines.extend("| " + " | ".join(map(str, row)) + " |" for row in hop_diagnostics)
    lines.extend(paired_adaptation_report(groups))
    lines.extend(expanded_comparison_report(groups))
    lines.extend(cumulative_resources())
    timer = STUDY / "timing.sqlite"
    if timer.is_file():
        lines.extend(timing_report(timer, groups, readouts))
    from .benchmark72_prefix_quality import COHORT, CONDITION

    if COHORT.is_file():
        prefix_rows = []
        for dataset, baseline in json.loads(COHORT.read_text()).items():
            cached = groups.get((dataset, CONDITION, "all", "F1"), {})
            if baseline.keys() <= cached.keys():
                count = len(baseline)
                full = 100 * sum(baseline.values()) / count
                prefix = 100 * sum(cached[qid] for qid in baseline) / count
                prefix_rows.append(f"| {dataset} | {count} | {full:.3f} | {prefix:.3f} |")
        if prefix_rows:
            lines.extend(("", "## Prefix-cached ICL on the matched quality cohort", "",
                          "Both columns use official LongBench F1 and the standard answer limits.",
                          "", "| Benchmark | Matched questions | Full ICL F1 | Prefix-cached ICL F1 |",
                          "| --- | ---: | ---: | ---: |", *prefix_rows, ""))
    live = STUDY / "live.json"
    from .benchmark72_rulearena import authorized as rulearena_authorized

    front = ["# Released-benchmark memory study", "",
             "The target is December 11, 2026 at 12:14 a.m. Eastern. Results update after evaluation jobs finish.", "",
             "Active methods are GA, LIFT, and Prompt Distillation.", "",
             "RuleArena NBA is staged at 216 released problems pending authorization."
             if not rulearena_authorized() else "RuleArena NBA runs on the user's instruction to proceed. "
             "The scope of the underlying excerpt license remains unverified.", ""]
    smoke_path = STUDY / "pd_smoke.json"
    if smoke_path.is_file() and json.loads(smoke_path.read_text()).get("status") == "COMPLETE":
        front.extend(("PD passed the natural-document GPU smoke test. Production coverage is reported below.", ""))
    if live.is_file():
        running = json.loads(live.read_text())
        front.extend(("| Method | Frozen original sources or partitions | Reusable source questions ready | Standalone memory ready |",
                      "| --- | ---: | ---: | ---: |"))
        for method, row in running["methods"].items():
            if method not in ("lift", "pd"):
                continue
            front.append(f'| {method} | {row["primary_sources"]} | {row["corpus_ready"]} | {row["standalone_written"]} |')
        front.append("")
        front.extend((f'Queue snapshot {running["checked_at"]}.', ""))
    front.extend(coverage_matrix(groups))
    if resolved_failures:
        front.extend(("", f"Detail scoring includes {resolved_failures} responses for which both saved judges "
                       "agreed on failure and on both rubric scores while flagging ambiguity in the response."))
    front.extend(headline_scores(groups, readouts))
    front.append("")
    lines = front + lines[2:]
    def save_csv(path, header, data):
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(data)
        atomic(path, out.getvalue().encode())
    save_csv(STUDY / "scores.csv", ("benchmark", "condition", "question_id", "metric", "score"), instance)
    save_csv(STUDY / "paired.csv", ("benchmark", "condition", "control", "subgroup", "metric",
                                   "paired_n", "cluster_n", "delta", "ci_lo", "ci_hi"), contrasts)
    atomic(ROOT / "results/benchmark72.md", ("\n".join(lines) + "\n").encode())
    print(f"Reported {len(instance)} scored metrics from {len(readouts)} linked generations.", flush=True)


if __name__ == "__main__":
    STUDY.mkdir(parents=True, exist_ok=True)
    with (STUDY / "report.lock").open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        main()
