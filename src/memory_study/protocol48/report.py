"""Join frozen truth to immutable readouts and report only observed coverage."""
import csv
import io
import json
import random
import sqlite3
import warnings
from collections import Counter, defaultdict
from statistics import mean

from .score import exact, letter, longbench_f1
from .store import CONFIG, ROOT, RUN, atomic, digest, read_jsonl, seed_hash, sha

FIELDS = ["analysis_id", "eval_id", "method", "condition_A", "condition_B", "cohort_hash",
          "subgroup", "metric", "numerator", "denominator", "value", "coverage_status"]
RESULTS = ROOT / "results"


def records(path):
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=60) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='records'").fetchone():
            return {}
        return {key: json.loads(value) for key, value in db.execute("SELECT key, payload FROM records")}


def observed():
    result = {}
    optional = ("context_overflow",)
    for path in sorted((RUN / "observations").glob("*.sqlite")):
        prediction_path = RUN / "predictions" / path.name
        predictions = records(prediction_path) if prediction_path.exists() else {}
        for link in records(path).values():
            if link["benchmark"] == "quality" and link.get("prompt_protocol") != "quality-v1.0.1-title-author":
                continue
            pred = predictions.get(link["prediction_key"])
            if pred is None:
                continue
            key = (link["benchmark"], link["question_id"], link["condition"], link["mc"])
            previous = result.get(key)
            if previous and previous[0].get("raw") != pred.get("raw"):
                if pred.get("reason") not in optional and previous[0].get("reason") not in optional:
                    warnings.warn(f"Competing predictions for {key}. See the individual caches.")
                    continue
            result[key] = (pred, link)
    return result


def manifest():
    rows = {}
    stamps = {}
    for path in sorted((RUN / "manifests").glob("*/evaluator/queries.jsonl")):
        meta = json.loads((path.parents[1] / "manifest.json").read_text())
        for row in read_jsonl(path):
            rows[(row["benchmark"], row["question_id"])] = row
            stamps[row["benchmark"]] = meta["query_manifest"]
    return rows, stamps


def save_csv(path, rows, fields=None):
    keys = fields or list(dict.fromkeys(key for item in rows for key in item))
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=keys, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    atomic(path, output.getvalue().encode())


def score(name, row, pred, mc, condition):
    raw = pred["raw"]
    if mc:
        parsed = letter(raw)
        rotation = int(condition.rsplit(":rot", 1)[1]) if ":rot" in condition else 0
        label = row.get("label")
        if label is None:
            label = row["options"].index(row["answers"][0])
        label = (label - rotation) % 4
        return dict(accuracy=int(parsed == label), invalid=int(parsed is None))
    if name in ("multifieldqa_en", "qasper", "fictionalqa"):
        from .score import normalized_em
        return dict(F1=longbench_f1(raw, row["answers"]), EM=normalized_em(raw, row["answers"]),
                    invalid=int(not raw.strip()))
    if name == "mmlu_pro":
        from .preservation import mmlu_extract
        parsed = mmlu_extract(raw)
        return dict(accuracy=int(parsed in row["answers"]), invalid=int(parsed is None))
    if name == "platinum":
        from .preservation import platinum_score
        return platinum_score(raw, row["answers"][0], pred["stop"])
    if name == "ifeval":
        from langdetect import DetectorFactory
        from .preservation import ifeval_score

        DetectorFactory.seed = CONFIG["seed"]
        previous_rng = random.getstate()
        try:
            random.seed(seed_hash("ifeval-scoring", row["question_id"]))
            return ifeval_score(row, raw)
        finally:
            random.setstate(previous_rng)
    metrics = {"EM": int(any(exact(raw, a) for a in row["answers"])), "invalid": int(not raw.strip())}
    if row.get("field") == "date":
        import datetime
        answer = raw.strip().rstrip(".!?")
        coarse = False
        if len(answer) == 4 and answer.isascii() and answer.isdecimal():
            coarse = answer == row["answers"][0][:4]
        elif len(answer) == 10:
            try:
                coarse = str(datetime.date.fromisoformat(answer).year) == row["answers"][0][:4]
            except ValueError:
                pass
        metrics.update(year=int(coarse), fine=metrics["EM"])
    return metrics


def clustered_intervals(a, b, meta, truth):
    common = set(a) & set(b)
    counts = defaultdict(list)
    dataset = meta["eval_id"]
    if not common or dataset not in ("quality", "multifieldqa_en", "qasper", "fictionalqa"):
        return []
    for qid in sorted(common):
        row = truth[dataset,qid]
        counts[row.get("event",row["source_id"])].append(b[qid]-a[qid])
    if len(counts) < 10:
        return []
    import numpy as np
    totals = np.asarray([sum(bucket) for bucket in counts.values()],dtype=np.float64)
    sizes = np.asarray([len(bucket) for bucket in counts.values()],dtype=np.int64)
    selection = np.random.default_rng(2027).integers(0,len(counts),size=(10000,len(counts)))
    replicates = totals[selection].sum(axis=1) / sizes[selection].sum(axis=1)
    low, high = np.quantile(replicates,[.025,.975])
    return [dict(meta, metric=meta["metric"]+stat, numerator="", denominator=len(common), value=float(value),
                 cohort_hash=digest(sorted(common))) for stat,value in (("_cluster_ci_low",low),("_cluster_ci_high",high))]


def paired(a, b, meta):
    common = sorted(set(a) & set(b))
    if not common:
        return []
    n = len(common)
    if meta["metric"] == "F1":
        diff = sum(b[q] - a[q] for q in common)
        return [dict(meta, numerator=diff, denominator=n, value=diff/n, cohort_hash=digest(common))]
    counts = Counter((int(a[q]), int(b[q])) for q in common)
    out = []
    value = (counts[0, 1] - counts[1, 0]) / n
    out.append(dict(meta, metric=meta["metric"] + "_paired_delta", numerator=counts[0, 1]-counts[1, 0],
                    denominator=n, value=value, cohort_hash=digest(common)))
    for pair, description in [((1, 1), "both_right"), ((1, 0), "A_only"), ((0, 1), "B_only"), ((0, 0), "neither")]:
        out.append(dict(meta, metric=description, numerator=counts[pair], denominator=n,
                        value=counts[pair]/n, cohort_hash=digest(common)))
    for description, num, denom in (("survival", counts[1, 1], counts[1, 0] + counts[1, 1]),
                                    ("recovery", counts[0, 1], counts[0, 0] + counts[0, 1])):
        out.append(dict(meta, metric=description, numerator=num, denominator=denom,
                        value=num/denom if denom else "", cohort_hash=digest(common)))
    return out


PRESERVATION_PAIRED_METRICS = {
    "platinum": {"strict", "flexible"},
    "ifeval": {"prompt_strict", "prompt_loose"},
    "mmlu_pro": {"accuracy"},
}


def preservation_contrasts(by_group, name, group, condition, metric, expected):
    """Pair an anchor's outputs with the Base and same-article controls."""
    method, separator, anchor = condition.partition("@")
    if not separator or metric not in PRESERVATION_PAIRED_METRICS[name]:
        return []
    references = ["Base"]
    if method in ("GA", "LIFT", "EntiGraph"):
        references.append(f"Base+article@{anchor}")
    current = by_group[name, group, condition, metric]
    result = []
    for reference in references:
        prior = by_group.get((name, group, reference, metric), {})
        count = len(set(prior) & set(current))
        if not count:
            continue
        comparison = dict(analysis_id="T10", eval_id=name, method=method, condition_A=reference,
                          condition_B=condition, subgroup=group, metric=metric,
                          coverage_status="COMPLETE" if count == expected else "PARTIAL")
        rows = paired(prior, current, comparison)
        for row in rows:
            if not row["metric"].startswith(metric + "_"):
                row["metric"] = f"{metric}_{row['metric']}"
        result.extend(rows)
    return result


def analysis_row(table, benchmark, subgroup, condition, metric, values, planned, stamp):
    n = len(values)
    return dict(analysis_id=table, dataset=benchmark, subgroup=subgroup, condition=condition, metric=metric,
                numerator=sum(values) if n else "", denominator=n, planned=planned,
                value=mean(values) if n else "", cohort_hash=stamp,
                coverage_status="COMPLETE" if n == planned else "PARTIAL" if n else "NOT_RUN")


def c4_recurrence(by_group, truth):
    """Track canonical answers against each fact's own arrival and standalone state."""
    rows = []
    prefixes = (("GA-current", "GA"), ("GA-frozen", "GA"),
                ("LIFT-sequential", "LIFT"), ("EntiGraph-sequential", "EntiGraph"))
    c4 = {qid: row for (benchmark, qid), row in truth.items()
          if benchmark == "c4" and row["world"] < 2 and row["block"] < 16 and row["wording"] == 0}

    for mode, score_metric in (("free", "EM"), ("MC", "accuracy")):
        questions = {qid: row for qid, row in c4.items() if mode == "free" or row.get("options")}
        for prefix, method in prefixes:
            by_load = {load: by_group.get(("c4", f"{mode}:wording0", f"{prefix}@{load}", score_metric), {})
                       for load in range(8, 129, 8)}
            standalone = by_group.get(("c4", f"{mode}:wording0", f"{method}-standalone", score_metric), {})
            for load, scores in by_load.items():
                if not scores:
                    continue
                metrics = defaultdict(dict)
                expected = Counter()
                for qid, row in questions.items():
                    arrival = 8 * (row["block"] + 1)
                    if arrival > load:
                        continue
                    group = f"{mode}:wording0:world{row['world']}"
                    cohorts = [group + ":all", group + f":block{row['block']}"]
                    cohorts.append(group + (":earlier" if arrival < load else ":new"))
                    if arrival == 8:
                        cohorts.append(group + ":first")
                    for cohort in cohorts:
                        expected[cohort, score_metric] += 1
                        if qid in scores:
                            metrics[cohort, score_metric][qid] = scores[qid]
                    if arrival < load:
                        cohort = group + ":earlier"
                        expected[cohort, "backward_retention_delta"] += 1
                        if qid in scores and qid in by_load[arrival]:
                            original = by_load[arrival][qid]
                            metrics[cohort, "backward_retention_delta"][qid] = scores[qid] - original
                            if original:
                                metrics[cohort, "earlier_correct_survival"][qid] = scores[qid]
                    else:
                        cohort = group + ":new"
                        expected[cohort, "acquisition_minus_standalone"] += 1
                        if qid in scores and qid in standalone:
                            metrics[cohort, "acquisition_minus_standalone"][qid] = scores[qid] - standalone[qid]
                for (cohort, metric), values in sorted(metrics.items()):
                    planned = expected.get((cohort, metric))
                    if metric == "earlier_correct_survival":
                        delta_key = cohort, "backward_retention_delta"
                        if len(metrics[delta_key]) == expected[delta_key]:
                            planned = len(values)
                    rows.append(analysis_row("T09", "c4", cohort, f"{prefix}@{load}", metric,
                                list(values.values()), planned, digest(sorted(values))))
    return rows


def retrieval_support_results(by_group, reviews):
    rows, contrasts = [], []
    labels = ("sufficient", "insufficient", "unresolved")
    for dataset in sorted({row["dataset"] for row in reviews}):
        support = defaultdict(dict)
        for review in reviews:
            if review["dataset"] == dataset:
                support[review["condition"]][review["question_id"]] = review["label"]
        for condition, reviewed in sorted(support.items()):
            for label in labels:
                rows.append(analysis_row("T11", dataset, "D4 support audit", condition, label,
                            [int(value == label) for value in reviewed.values()], 20, digest(sorted(reviewed))))

        subgroup, metric = ("MC", "accuracy") if dataset == "quality" else ("free", "F1")
        for technique in ("BM25", "E5"):
            for label in labels:
                question_ids = sorted(q for q, result in support[technique].items()
                                      if result == label and support["full"].get(q) == "sufficient")
                for method in ("GA", "LIFT", "EntiGraph"):
                    conditions = ("Base", f"Base+{technique}", method, f"{method}+{technique}")
                    base, retrieval, memory, hybrid = (
                        by_group.get((dataset, subgroup, condition, metric), {}) for condition in conditions)
                    ids = [q for q in question_ids if all(q in group for group in (base, retrieval, memory, hybrid))]
                    if not ids:
                        continue
                    hashes = digest(ids)
                    scores = (
                        ("hybrid_minus_memory", [hybrid[q] - memory[q] for q in ids], method),
                        ("hybrid_minus_retrieval", [hybrid[q] - retrieval[q] for q in ids], conditions[1]),
                        ("interaction", [(hybrid[q]-memory[q])-(retrieval[q]-base[q]) for q in ids], method),
                    )
                    group = f"D4 {technique} {label}"
                    for name, values, control in scores:
                        row = analysis_row("T11", dataset, group, conditions[3], name, values, len(question_ids), hashes)
                        if len(support["full"]) != 20 or len(support[technique]) != 20:
                            row["coverage_status"] = "PARTIAL"
                        rows.append(row)
                        contrasts.append(dict(analysis_id="D4", eval_id=dataset, method=method, condition_A=control,
                            condition_B=conditions[3], cohort_hash=hashes, subgroup=group, metric=name,
                            numerator=row["numerator"], denominator=row["denominator"], value=row["value"],
                            coverage_status=row["coverage_status"]))
    return rows, contrasts


def report():
    available = observed()
    truth, stamps = manifest()
    by_group = defaultdict(dict)
    states = defaultdict(set)
    coverage = Counter()
    for (benchmark, qid, condition, mc), (pred, link) in available.items():
        row = truth.get((benchmark, qid))
        if row is None:
            continue
        coverage[(benchmark, condition, pred["status"])] += 1
        if pred["status"] != "COMPLETE":
            continue
        if row.get("world", 0) > 1 or row.get("block", 0) > 15:
            continue
        group = "MC" if mc else "free"
        groups = [group]
        if benchmark == "quality" and row["hard"]:
            groups.append("HARD")
        if benchmark in ("c1", "c2", "c3", "c4"):
            groups.append(f"{group}:world{row['world']}")
        if benchmark == "c1":
            groups.append(f"{group}:{row['variant']}:{row['field']}:wording{row.get('wording', 0)}")
        if benchmark == "c3":
            groups.append(f"{group}:{row['family']}:{row['role']}")
        if benchmark == "c4":
            groups.append(f"{group}:wording{row['wording']}")
        if benchmark == "mmlu_pro":
            groups.append(row["category"])
        metrics = score(benchmark, row, pred, mc, condition)
        for sub in groups:
            for metric, value in metrics.items():
                key = (benchmark, sub, condition, metric)
                by_group[key][qid] = value
                states[key].add(link["state"])

    planned = Counter(name for (name, _), row in truth.items()
                      if row.get("world", 0) < 2 and row.get("block", 0) < 16)
    output = defaultdict(list)
    mapping = {"quality": "T01", "qasper": "T01", "multifieldqa_en": "T01", "fictionalqa": "T01",
               "c1": "T05", "c2": "T08", "c3": "T07", "c4": "T06",
               "ifeval": "T10", "mmlu_pro": "T10", "platinum": "T10"}
    contrasts = []
    nrows = []
    for key, items in sorted(by_group.items()):
        name, group, condition, metric = key
        table = mapping[name]
        if name in ("quality", "qasper", "multifieldqa_en") and ("BM25" in condition or "E5" in condition):
            table = "T11"
        if group == "HARD":
            expected = sum(row.get("hard", False) for (b, _), row in truth.items() if b == name)
        elif group in ("MC", "free") and name in ("quality", "qasper", "multifieldqa_en", "fictionalqa"):
            expected = planned[name] if not (name == "fictionalqa" and group == "MC") else sum(
                bool(row.get("options")) for (b, _), row in truth.items() if b == name)
        else:
            expected = None
        stamp = digest(sorted(items))
        if name == "ifeval" and metric.startswith("instruction_"):
            values = [value for qid, v in items.items()
                      for value in [int(i < round(v*len(truth[name,qid]["ifeval"]["instruction_id_list"])))
                                    for i in range(len(truth[name,qid]["ifeval"]["instruction_id_list"]))]]
            expected = sum(len(row["ifeval"]["instruction_id_list"]) for (b,_),row in truth.items() if b==name)
        else:
            values = list(items.values())
            if name in ("ifeval","platinum","mmlu_pro") and group == "free":
                expected = planned[name]
        result = analysis_row(table, name, group, condition, metric, values, expected, stamp)
        if expected is None:
            result["coverage_status"] = "PARTIAL"
        result["state_set_hash"] = digest(sorted(states[key]))
        result["manifest_hash"] = stamps[name]
        output[table].append(result)
        nrows.append(dict(dataset=name, subgroup=group, condition=condition, metric=metric,
                          planned=expected, completed=len(items), status=result["coverage_status"], manifest_hash=stamps[name]))
        if (name == "c1" and ":date:" in group and metric in ("year", "fine")):
            output["T04"].append(dict(result, analysis_id="T04"))
        if name == "c4":
            family, _, load = condition.partition("@")
            if family in ("GA-current", "GA-frozen", "LIFT-sequential", "EntiGraph-sequential", "ICL", "record-oracle"):
                output["T09"].append(dict(result, analysis_id="T09"))
            if family in ("GA-current", "GA-frozen", "LIFT-pooled", "EntiGraph-pooled", "ICL") and load in ("8", "32", "128"):
                output["F02"].append(dict(result, analysis_id="F02"))
        if table == "T10":
            paired_expected = planned[name] if group == "free" else sum(
                row.get("category") == group for (benchmark, _), row in truth.items() if benchmark == name)
            contrasts.extend(preservation_contrasts(by_group, name, group, condition, metric, paired_expected))
        elif metric in ("accuracy", "EM", "F1") and condition not in ("Base", "ICL", "ICL-truncated"):
            for reference in ("Base", "ICL"):
                prior = by_group.get((name, group, reference, metric))
                if prior:
                    comparison = dict(analysis_id=table, eval_id=name, method=condition,
                        condition_A=reference, condition_B=condition, subgroup=group, metric=metric,
                        coverage_status="PARTIAL")
                    contrasts.extend(paired(prior, items, comparison))
                    contrasts.extend(clustered_intervals(prior,items,comparison,truth))
    from .analysis import analyzes, direct_preferences, ranks
    contrasts.extend(analyzes(available, truth, score))
    contrasts.extend(direct_preferences(truth, records))
    rank_groups = defaultdict(dict)
    for link, ranks_by_metric, ties in ranks(truth, records):
        for metric, pick in ranks_by_metric.items():
            rank_groups[link["condition"], metric][link["question_id"]] = int(pick == link["label"])
        rank_groups[link["condition"], "ties"][link["question_id"]] = int(ties)
    for (condition, metric), values in sorted(rank_groups.items()):
        expected = sum(bool(row.get("options")) for (b, _), row in truth.items() if b == "fictionalqa")
        record = analysis_row("T02", "fictionalqa", "paired_revised", condition, metric,
                              list(values.values()), expected, digest(sorted(values)))
        output["T02"].append(record)
        if condition.endswith("-mismatch") and metric in ("sum_logp", "mean_logp"):
            matched = rank_groups.get((condition.removesuffix("-mismatch"), metric), {})
            contrasts.extend(paired(values, matched, dict(analysis_id="T03", eval_id="fictionalqa",
                                    method=condition.removesuffix("-mismatch"), condition_A=condition,
                                    condition_B=condition.removesuffix("-mismatch"), subgroup="paired_revised",
                                    metric=metric, coverage_status="PARTIAL")))
    for (condition, metric), rank_values in sorted(rank_groups.items()):
        if metric != "sum_logp":
            continue
        recall = by_group.get(("fictionalqa","free",condition,"EM"),{})
        pair_ids = sorted(set(rank_values) & set(recall))
        if pair_ids:
            for a,b,label in ((1,1,"both"),(1,0,"EM_only"),(0,1,"MC_only"),(0,0,"neither")):
                items = [int((recall[q],rank_values[q])==(a,b)) for q in pair_ids]
                output["T02"].append(analysis_row("T02","fictionalqa","paired_revised",condition,label,items,
                                                   sum(bool(row.get("options")) for (name,_),row in truth.items()
                                                       if name=="fictionalqa"),digest(pair_ids)))
        if condition in ("GA","LIFT","EntiGraph"):
            mismatched = rank_groups.get((condition+"-mismatch","sum_logp"),{})
            base = rank_groups.get(("Base","sum_logp"),{})
            common = sorted(set(rank_values) & set(mismatched) & set(base))
            if common:
                for label, want in (("matched_right_mismatch_wrong_base_wrong",(1,0,0)),
                                    ("matched_right_mismatch_right",(1,1,None)),
                                    ("base_right_matched_wrong",(0,None,1))):
                    values = [int(all(expected is None or expected == observed for expected,observed
                                      in zip(want,(rank_values[q],mismatched[q],base[q])))) for q in common]
                    output["T03"].append(analysis_row("T03","fictionalqa","paired_revised",condition,label,
                        values,None,digest(common)))
    equivalence_db = RUN / "evaluator_only/answer_equivalence.sqlite"
    if equivalence_db.is_file():
        semantic = defaultdict(dict)
        for r in records(equivalence_db).values():
            semantic[r["cohort"],r["condition"]][r["question_id"]] = r
        for (dataset,condition),items in sorted(semantic.items()):
            order = sorted(items)
            expected = 100 if dataset == "fictionalqa" else 50
            for field, fn in [
                ("semantic_lower",lambda r:int(r["conservative"])),
                ("semantic_upper",lambda r:int(r["conservative"] or r["status"]=="UNRESOLVED")),
                ("semantic_unresolved",lambda r:int(r["status"]=="UNRESOLVED")),
                ("semantic_ambiguous",lambda r:int((r.get("result") or {}).get("ambiguous",False))),
                ("semantic_format_issue",lambda r:int((r.get("result") or {}).get("format_issue",False))),
            ]:
                values = [fn(items[q]) for q in order]
                output["T01"].append(analysis_row("T01",dataset,"model_judged_frozen_audit",condition,field,
                                                   values,expected,digest(order)))

    detail_db = RUN / "evaluator_only/detail_grades.sqlite"
    if detail_db.exists():
        detail_groups = defaultdict(list)
        for row in records(detail_db).values():
            detail_groups[row["dataset"],row["category"],row["condition"]].append(row)
        for (dataset,category,condition),items in sorted(detail_groups.items()):
            cohort = digest(sorted(r["question_id"] for r in items))
            for field in ("coarse","fine","contradiction"):
                values = [int((row.get("result") or {}).get(field,False)) for row in items]
                output["T04"].append(analysis_row("T04",dataset,category,condition,field,values,None,cohort))
            unresolved = [int(r["status"]=="UNRESOLVED") for r in items]
            output["T04"].append(analysis_row("T04",dataset,category,condition,"unresolved",unresolved,None,cohort))
    c4_panels = defaultdict(dict)
    for (bench, subgroup, condition, metric), items in by_group.items():
        if bench != "c4" or subgroup not in ("free:wording0","MC:wording0"):
            continue
        if metric not in ("EM","accuracy") or "@" not in condition:
            continue
        label, size = condition.rsplit("@",1)
        load = int(size)
        if load not in (8,32,128) or len(items) != 2*load:
            continue
        c4_panels[label,subgroup][load] = items
    for (label,group),loads in sorted(c4_panels.items()):
        confirmed = []
        verdict = "PARTIAL"
        for load in (8,32,128):
            values = loads.get(load)
            if not values:
                break
            if mean(values.values()) < .80:
                verdict = "COMPLETE"
                break
            confirmed.append(load)
        else:
            verdict = "COMPLETE"
        output["F02"].append(dict(analysis_id="F02",dataset="c4",subgroup=group,condition=label,
            metric="largest_contiguous_tested_load_meeting_80pct",
            value=confirmed[-1] if confirmed else "",denominator=len(loads),planned=3,
            coverage_status=verdict,cohort_hash=digest(sorted(q for item in loads.values() for q in item))))

    output["T09"].extend(c4_recurrence(by_group, truth))
    support_db = RUN / "evaluator_only/retrieval_support.sqlite"
    if support_db.is_file():
        support_rows, support_contrasts = retrieval_support_results(by_group, list(records(support_db).values()))
        output["T11"].extend(support_rows)
        contrasts.extend(support_contrasts)
    for item in contrasts:
        table = item["analysis_id"]
        if table in {"T03", "T05", "T07", "T08", "T11"} and item["metric"] not in ("invalid",):
            output[table].append(dict(analysis_id=table, dataset=item["eval_id"], subgroup=item["subgroup"],
                                      condition=item["condition_B"], metric=item["metric"], numerator=item["numerator"],
                                      denominator=item["denominator"], value=item["value"],
                                      cohort_hash=item["cohort_hash"], coverage_status=item["coverage_status"]))
    for b in ("quality", "qasper", "multifieldqa_en", "fictionalqa"):
        if b not in planned:
            continue
        main_metric = "accuracy" if b == "quality" else "F1"
        panel = "MC" if b == "quality" else "free"
        for condition in ("Base", "ICL", "GA", "LIFT", "EntiGraph"):
            if (b, panel, condition, main_metric) not in by_group:
                row = analysis_row("T01", b, panel, condition, main_metric, [], planned[b], stamps[b])
                output["T01"].append(row)
                nrows.append(dict(dataset=b, subgroup=panel, condition=condition, metric=main_metric,
                                  planned=planned[b], completed=0, status="NOT_RUN", manifest_hash=stamps[b]))
    save_csv(RUN / "coverage.csv", nrows,
             ["dataset", "subgroup", "condition", "metric", "planned", "completed", "status", "manifest_hash"])
    table_fields = ("analysis_id", "dataset", "subgroup", "condition", "metric", "numerator", "denominator",
                    "planned", "value", "cohort_hash", "coverage_status", "state_set_hash", "manifest_hash")
    for n in range(1, 12):
        table = f"T{n:02d}"
        if not output[table]:
            output[table].append(dict(analysis_id=table, coverage_status="NOT_RUN"))
        save_csv(RESULTS / f"table_{table}.csv", output[table], table_fields)
    for fig, table in [("F02", "F02"), ("F03", "T06"), ("F04", "F04"), ("F05", "T09"), ("F07", "T11")]:
        save_csv(RESULTS / f"figure_{fig}.csv", output[table] or [dict(analysis_id=fig, coverage_status="NOT_RUN")], table_fields)
    save_csv(RESULTS / "diagnostic_contrasts.csv", contrasts, FIELDS)
    fixture_source = sha(b"Project Winopa is assigned to station Delona.")
    writes = [row for path in (RUN / "writes").glob("*.sqlite") for row in records(path).values()
              if not row.get("fixture") and row.get("source_hash") != fixture_source]
    from .export import data_exports, jobs_status, plot_results
    from .exposure import expose
    exposure_rows = expose(records)
    data_exports(available, truth, writes, score)
    try:
        plot_results(output)
    except ImportError as exc:
        warnings.warn(f"Plot runtime unavailable: {exc.name}")
    status = jobs_status()
    save_csv(RUN / "job_status.csv", status,
             ["job_id", "method", "cohort", "state", "exit_code", "elapsed_seconds", "allocation"])
    completed = sum(n for (_, _, result), n in coverage.items() if result == "COMPLETE")
    audit_db = RUN / "evaluator_only/fq_item_audit.sqlite"
    reviewed = list(records(audit_db).values()) if audit_db.is_file() else []
    fq_status = Counter("unresolved" if r["status"] == "UNRESOLVED" else
                        "passed" if r["conservative"] else "defect" for r in reviewed)
    gpt = RUN / "evaluator_only/gpt6.sqlite"
    api_calls = list(records(gpt).values()) if gpt.exists() else []
    api_in = sum((row.get("usage") or {}).get("input_tokens",0) for row in api_calls)
    api_out = sum((row.get("usage") or {}).get("output_tokens",0) for row in api_calls)
    import re
    gpu_seconds = 0
    for job in status:
        match = re.search(r'(?:^|,)gres/gpu=(\d+)',job["allocation"])
        if match and job["elapsed_seconds"].isdigit():
            gpu_seconds += int(match[1])*int(job["elapsed_seconds"])
    terminal = {"FAILED","TIMEOUT","OUT_OF_MEMORY","NODE_FAIL","BOOT_FAIL","DEADLINE"}
    failures = [dict(job, evidence=f"Slurm {job['state']}") for job in status if job["state"] in terminal]
    from .store import canonical
    atomic(RUN/"failures.jsonl","".join(canonical(row)+"\n" for row in failures).encode())
    capabilities = {"Fidelity (T1–T4)": "PARTIAL" if any(row["denominator"] for row in output["T01"]) else "NOT_RUN",
                    "Source sensitivity (T5)": "PARTIAL" if any(r.get("value") != "" for r in output["T05"] if "value" in r) else "NOT_RUN",
                    "Scalable composition (T6–T9 and F2)": "PARTIAL" if any(coverage[b,c,s] for b,c,s in coverage if b in ("c2","c3","c4")) else "NOT_RUN",
                    "Capability preservation (T10)": "PARTIAL" if any(coverage[b,c,s] for b,c,s in coverage if b in ("platinum","ifeval","mmlu_pro")) else "NOT_RUN",
                    "Retrieval utility (T11)": "PARTIAL" if any("BM25" in c or "E5" in c for _,c,_ in coverage) else "NOT_RUN"}
    from datetime import datetime
    from zoneinfo import ZoneInfo
    timestamp = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M %Z")
    teacher_path = RUN / "synthesis/teacher_calls.sqlite"
    teacher = list(records(teacher_path).values()) if teacher_path.exists() else []
    train_output = sum(row.get("completion_tokens",0) for row in teacher)
    train_wall = sum(row.get("seconds",0) for row in teacher)
    findings = []
    by_order = {item["method"]: item for item in contrasts if item["analysis_id"] == "T08"
                and item["metric"] == "both_latest" and item["subgroup"] == "free:conflict_target"
                and item["denominator"]}
    order_labels = ("ICL", "GA-current", "LIFT-sequential", "LIFT-standalone-last", "EntiGraph-sequential")
    order_values = [f"{label} {by_order[label]['numerator']}/{by_order[label]['denominator']}"
                    for label in order_labels if label in by_order]
    if order_values:
        findings.append("- Exact-match answers followed the later value in both conflict orders for "
                        + ", ".join(order_values) + ". [Order comparisons](table_T08.csv)")
    capacity_values = []
    for condition in ("ICL@128", "GA-current@128", "GA-frozen@128", "LIFT-pooled@128", "LIFT-sequential@128",
                      "EntiGraph-pooled@128", "EntiGraph-sequential@128"):
        values = by_group.get(("c4", "free:wording0", condition, "EM"), {})
        if values:
            capacity_values.append(f"{condition} {sum(values.values())}/{len(values)}")
    if capacity_values:
        line = "- Canonical exact match at the 128-fact load was " + ", ".join(capacity_values) + "."
        canonical = by_group.get(("c4", "free:wording0", "LIFT-pooled@128", "EM"), {})
        alternate = by_group.get(("c4", "free:wording1", "LIFT-pooled@128", "EM"), {})
        def fact_ids(values):
            return {(truth["c4", q]["world"], truth["c4", q]["index"]) for q in values}
        if len(canonical) == len(alternate) == 256 and fact_ids(canonical) == fact_ids(alternate):
            line += f" LIFT-pooled answered {sum(alternate.values())}/{len(alternate)} of the same facts under the alternate wording."
        findings.append(line + " [Capacity and recall](figure_F02.csv)")
    preservation = []
    for name, title, metric in (("platinum", "Platinum strict", "strict"),
                                ("ifeval", "IFEval prompt-strict", "prompt_strict"),
                                ("mmlu_pro", "MMLU-Pro", "accuracy")):
        values = []
        for condition in ("Base", "Base+article@20007", "GA@20007", "LIFT@20007", "EntiGraph@20007"):
            scores = by_group.get((name, "free", condition, metric), {})
            if len(scores) == planned[name]:
                values.append(f"{condition.split('@')[0]} {100 * mean(scores.values()):.1f}%")
        if values:
            preservation.append(f"{title} ({planned[name]} items) " + ", ".join(values))
    if preservation:
        findings.append("- On the shortest QuALITY anchor, " + ". ".join(preservation)
                        + ". [Preservation scores](table_T10.csv)")
    lines = ["# Parametric memory analysis", "", f"Incremental report as of {timestamp}.",
             "", f"{completed:,} linked readouts and {len(writes):,} production writes or merges are recorded.",
             "", "| Requirement | Status |", "| --- | --- |",
             *[f"| {name} | {status} |" for name, status in capabilities.items()],
             "", "## Results from completed comparisons", "", *findings,
             "", "## Completed readouts by dataset and condition", "",
             "| Dataset | Condition | Completed | Blocked |", "| --- | --- | ---: | ---: |"]
    for name, condition in sorted({(name, cond) for name, cond, _ in coverage}):
        lines.append(f"| {name} | {condition} | {coverage[name,condition,'COMPLETE']} | {coverage[name,condition,'BLOCKED']} |")
    replay_manifest = RUN / "manifests/entigraph_replay/manifest.json"
    if replay_manifest.is_file():
        replay = json.loads(replay_manifest.read_text())
        replay_note = (f"- EntiGraph replay is prepared from the pinned historical Arrow archive with "
                       f"{replay['rows']:,} filtered documents and {replay['tokens']:,} tokens. "
                       "The dense smoke test and production graph synthesis are tracked in the Slurm ledger.")
    else:
        replay_note = ("- The original RedPajama sample endpoint rejected access. The approved historical Arrow archive "
                       "is pinned in the recipe, and the dense EntiGraph smoke test depends on successful replay preparation.")
    lines += ["", "## Execution and blockers", "",
              f"- Slurm has recorded {gpu_seconds/3600:.2f} allocated GPU-hours across the submitted attempts, including available running time.",
              *([f"- The Qwen writer-teacher cache records {len(teacher)} generation calls and {train_output:,} completion tokens over {train_wall:.0f} generation seconds."] if teacher else []),
              f"- The GPT-6 evaluator cache contains {len(api_calls)} responses, {api_in:,} input tokens and {api_out:,} output tokens. These totals exclude the initial one-call API verification.",
              f"- The frozen FictionalQA audit has {fq_status['passed']} passes, {fq_status['defect']} defects and {fq_status['unresolved']} unresolved items out of {len(reviewed)}/100 reviewed. The paired cohort is retained in full.",
              f"- IFEval language detection uses study seed {CONFIG['seed']}. The upstream scorer substitutes letters for punctuation in two frozen letter-count items. Its fallback choices are seeded by question, and scoring uses the saved responses.",
              "- The corrected QuALITY readout uses strict single-letter scoring. Inspect the invalid counts alongside accuracy.",
              "- [QuALITY prompt correction](../protocol/prompt_correction.json) adds the frozen title and author to every QA arm and reruns the affected predictions.",
              replay_note,
              "- Controlled estimates from two worlds are descriptive. Source- or event-clustered intervals are reported for paired natural comparisons with at least ten units.",
              "- [Live job ledger](../runs/protocol48/job_status.csv) records the Slurm state at the last report.",
              "- [Cleanup log](../runs/protocol48/cleanup.csv) records removed staging files and superseded manifests.", ""]
    lines += ["", "The [coverage ledger](../runs/protocol48/coverage.csv) records the planned and observed denominators. "
              "Tables record missing arms separately. Paired diagnostic rows use shared IDs and are preliminary until all required controls land.",
              "", "## Reproducibility", "",
              "- [Frozen specification](../protocol/brief.txt), [locked configuration](../protocol/locked_config.json) and [upstream revisions](../protocol/upstream_revisions.json).",
              "- [OpenAI GPT-6 identity and JSON check](../protocol/openai_verification.json). The API returned an alias.",
              "- [Slurm submissions](../runs/protocol48/jobs.csv). Query current status with `squeue --me`.",
              "- Resume a readout with `scripts/run_protocol48.sh read <base|ga> <cohort>` inside the GPU allocation.",
              "- Refresh these tables with `scripts/run_protocol48.sh report`.", ""]
    atomic(RESULTS / "summary.md", "\n".join(lines).encode())
    failure = ["# Failure modes", "",
               f"{len(contrasts)} incremental paired contrast rows are recorded in [diagnostic_contrasts.csv](diagnostic_contrasts.csv).",
               "", "## Controlled order reversal", ""]
    for item in contrasts:
        if (item["analysis_id"] == "T08" and item["metric"] == "both_latest"
                and item["subgroup"] == "free:conflict_target" and item["denominator"]):
            failure.append(f"- {item['method']} returned the later value in both orders for {item['numerator']}/{item['denominator']} paired conflicts.")
    failure += ["", "The two-world estimate is descriptive. The ordered ICL and order-blind controls help distinguish readout difficulty from a response that follows arrival order.",
                "", "## Evidence and composition diagnostics", "",
                "T7 partitions use complete aligned readouts. D2 is populated when the same-state and Base evidence controls land. Remaining diagnostics are tracked by their execution status.", ""]
    for family in ("chain","intersection"):
        for item in contrasts:
            if (item["analysis_id"]=="T07" and item["subgroup"]==family and item["method"]=="GA-current"
                    and item["metric"] in ("memory_joint_correct","evidence_present_failure","constituent_access_failure","joint_use_gap")):
                label=item["metric"].replace("_"," ")
                failure.append(f"- GA-current, {family}, {label} at {item['numerator']}/{item['denominator']}.")
    failure.append("")
    atomic(RESULTS / "failure_modes.md", "\n".join(failure).encode())
    print(json.dumps({"observations": completed, "writes": len(writes), "contrasts": len(contrasts), "exposure_rows": exposure_rows}, sort_keys=True))
