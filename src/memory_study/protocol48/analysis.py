"""Prespecified matched, conditional, and behavioral contrasts over completed calls."""
from collections import Counter, defaultdict
from statistics import mean

from .score import exact, letter, normalize
from .store import RUN, digest


def analyzes(available, truth, scores):
    conditions = defaultdict(set)
    for b, _, c, _ in available:
        conditions[b].add(c)
    output = []
    def emit(table, dataset, method, a, b, subgroup, metric, values, keys, expected=None):
        n = len(values)
        num = sum(values) if n else ""
        output.append(dict(analysis_id=table, eval_id=dataset, method=method, condition_A=a,
                           condition_B=b, cohort_hash=digest(sorted(keys)), subgroup=subgroup,
                           metric=metric, numerator=num, denominator=n, value=num/n if n else "",
                           coverage_status="COMPLETE" if expected == n else "PARTIAL" if n else "NOT_RUN"))
    def raw(b, q, c, mc=False):
        item = available.get((b, q, c, mc))
        return item[0].get("raw") if item and item[0]["status"] == "COMPLETE" else None
    def em(b, q, c, mc=False):
        value = raw(b, q, c, mc)
        if value is None:
            return None
        return next(iter(scores(b, truth[b,q], {"raw": value}, mc, c).values()))

    c1 = defaultdict(dict)
    for (b, q), row in truth.items():
        if b == "c1" and row["world"] < 2:
            key = (row["world"], row["episode"], row["index"], row["field"], row["wording"])
            c1[key][row["variant"]] = q
    for cond in sorted(conditions["c1"]):
        metrics = defaultdict(list)
        for (world, episode, index, field, wording), variants in c1.items():
            original = variants["original"]
            out_a = raw("c1", original, cond)
            if out_a is None:
                continue
            for variant, target in (("location_edit", (0, "location")), ("year_edit", (1, "date"))):
                if variant not in variants:
                    continue
                edit = variants[variant]
                out_b = raw("c1", edit, cond)
                if out_b is None:
                    continue
                gold_a = truth["c1", original]["answers"][0]
                gold_b = truth["c1", edit]["answers"][0]
                a, b = int(exact(out_a, gold_a)), int(exact(out_b, gold_b))
                label = f"wording{wording}"
                if (index, field) == target:
                    bucket = f"target:{label}"
                    for name, val in (("original_correct", a), ("edited_correct", b), ("both_correct", a & b),
                                      ("old_answer", int(exact(out_b, gold_a))), ("other", int(bool(out_b.strip()) and not (b or exact(out_b, gold_a)))),
                                      ("invalid", int(not out_b.strip()))):
                        metrics[bucket, name].append((edit, val))
                    if a:
                        metrics[bucket, "new_given_original_correct"].append((edit, b))
                    if em("c1", original, "ICL") == em("c1", edit, "ICL") == 1:
                        metrics[bucket, "both_correct_given_both_ICL"].append((edit, a & b))
                elif field != "year":
                    bucket = f'{("same_entity" if index == target[0] else "other_entities")}:{label}'
                    metrics[bucket, "edit_minus_original"].append((edit, b - a))
                    if a:
                        metrics[bucket, "unchanged_survival"].append((edit, b))
        for (group, metric), items in metrics.items():
            expected = 16 if group.startswith("target") and "given" not in metric else None
            emit("T05", "c1", cond, "original", "edited", group, metric,
                 [v for q,v in items], [q for q,v in items], expected)

    for cond in sorted(conditions["c2"]):
        metrics = defaultdict(list)
        for mc in (False, True):
            grouped = defaultdict(dict)
            for (b, q), row in truth.items():
                if b != "c2" or row["world"] > 1 or row["arrival"] != 2:
                    continue
                key = (row["world"], row["episode"], row["variant"], row["index"])
                pred = raw("c2", q, cond, mc)
                if pred is None:
                    continue
                if mc:
                    parsed = letter(pred)
                    pred = row["options"][parsed] if parsed is not None else ""
                grouped[key][row["direction"]] = (q, pred, row)
            for (_, _, variant, index), seq in grouped.items():
                if set(seq) != {"AB", "BA"}:
                    continue
                q, a, r = seq["AB"]
                _, b, s = seq["BA"]
                kind = "conflict_target" if (variant, index) == ("conflict", 0) else variant + "_other"
                group = ("MC:" if mc else "free:") + kind
                first = exact(a, r["answers"][0])
                second = exact(b, s["answers"][0])
                metrics[group,"both_latest" if kind == "conflict_target" else "both_correct"].append((q, int(first and second)))
                metrics[group,"agreement"].append((q, int(normalize(a) == normalize(b))))
                if kind == "conflict_target":
                    if not a.strip() or not b.strip():
                        cat = "either_invalid"
                    elif first and second:
                        cat = "both_latest"
                    elif exact(a, r["first_answer"]) and exact(b, s["first_answer"]):
                        cat = "both_first"
                    elif exact(a, b):
                        cat = "same_answer"
                    else:
                        cat = "other"
                    for k in ("either_invalid","both_latest","both_first","same_answer","other"):
                        metrics[group,f"partition_{k}"].append((q,int(k==cat)))
        for (sub, metric), vals in metrics.items():
            emit("T08","c2",cond,"AB","BA",sub,metric,[v for q,v in vals],[q for q,v in vals],
                 8 if sub.endswith("conflict_target") else None)

    for cond in sorted(c for c in conditions["c3"] if c.startswith(("GA-", "LIFT-", "EntiGraph-"))
                       and f"{c}+A+B" in conditions["c3"]):
        groups = defaultdict(list)
        for (b, q), row in truth.items():
            if b != "c3" or row["world"] > 1 or row["role"] != "joint":
                continue
            required = [q.rsplit("/",1)[0] + "/atomic_" + role for role in "AB"]
            all_required = required if row["family"] == "chain" else [
                f'{q.rsplit("/",2)[0]}/{i}/atomic_{role}' for i in range(4) for role in "AB"]
            mem, ref, supported = [em(b,q,c) for c in (cond,"Base+A+B",f"{cond}+A+B")]
            atomics = [em(b, k, cond) for k in all_required]
            if None in (mem, ref, supported, *atomics):
                continue
            if mem:
                outcome = "memory_joint_correct"
            elif not ref:
                outcome = "reference_unsolved"
            elif not supported:
                outcome = "evidence_present_failure"
            elif not all(atomics):
                outcome = "constituent_access_failure"
            else:
                outcome = "joint_use_gap"
            groups[row["family"]].append((q, outcome))
        for family, items in groups.items():
            for outcome in ("memory_joint_correct","reference_unsolved","evidence_present_failure",
                            "constituent_access_failure","joint_use_gap"):
                emit("T07","c3",cond,cond,f"{cond}+A+B",family,outcome,
                     [int(result == outcome) for _,result in items],[q for q,_ in items],16)

    for method, native in (("GA", "GA-current"), ("LIFT", "LIFT-pooled"),
                           ("EntiGraph", "EntiGraph-pooled")):
        for load in (8, 32, 128):
            memory_condition = f"{native}@{load}"
            evidence_condition = f"{method}-block@{load}"
            if evidence_condition not in conditions["c4"]:
                continue
            groups = defaultdict(list)
            for (name, q), row in truth.items():
                if name != "c4" or row["world"] >= 2 or row["index"] >= load or row["index"] % 8 or row["wording"]:
                    continue
                values = [em("c4", q, c) for c in (memory_condition, evidence_condition, f"Base-block@{load}")]
                if None in values:
                    continue
                memory, evidence, reference = values
                groups["all"].append((q, evidence - memory))
                if reference and not memory:
                    groups["memory_wrong_quote_ICL_right"].append((q, evidence))
            for subgroup, values in groups.items():
                emit("D2", "c4", method, memory_condition, evidence_condition, subgroup,
                     "rescue_rate" if subgroup != "all" else "evidence_minus_memory",
                     [v for _, v in values], [q for q, _ in values], 2 * load // 8 if subgroup == "all" else None)
    for dataset in ("quality","qasper","multifieldqa_en"):
        for technique in ("BM25","E5"):
            for method in ("GA","LIFT","EntiGraph"):
                cells = ("Base", f"Base+{technique}", method, f"{method}+{technique}")
                metrics = defaultdict(list)
                for b,q in truth:
                    if b != dataset:
                        continue
                    values = [em(b,q,c,b=="quality") for c in cells]
                    if any(v is None for v in values):
                        continue
                    base, retrieval, memory, hybrid = values
                    metrics["hybrid_minus_memory"].append((q,hybrid-memory))
                    metrics["hybrid_minus_retrieval"].append((q,hybrid-retrieval))
                    metrics["interaction"].append((q,(hybrid-memory)-(retrieval-base)))
                expected = sum(b==dataset for b,q in truth)
                for metric, values in metrics.items():
                    emit("T11",dataset,method,cells[2],cells[3],technique,metric,
                         [v for _,v in values],[q for q,_ in values],expected)
    return output


def ranks(truth, read_records):
    for path in sorted((RUN / "likelihood_links").glob("*.sqlite")):
        data = read_records(RUN / "likelihood" / path.name)
        for link in read_records(path).values():
            prediction = data.get(link["key"])
            if link["task"] != "fq-rank" or not prediction or prediction["status"] != "COMPLETE":
                continue
            row = truth["fictionalqa", link["question_id"]]
            if link["label"] != row["label"]:
                raise ValueError("Rank join inconsistent with frozen label")
            values = {metric: max(range(4), key=lambda i: (prediction[metric][i], -i))
                      for metric in ("sum_logp", "mean_logp")}
            yield link, values, len(set(prediction["sum_logp"])) < 4


def direct_preferences(truth, read_records):
    """Return old/new margin movements for identical independent prompts."""
    values = defaultdict(dict)
    for path in sorted((RUN / "likelihood_links").glob("*.sqlite")):
        data = read_records(RUN / "likelihood" / path.name)
        for link in read_records(path).values():
            pred = data.get(link["key"])
            if link["task"] != "D1" or not pred or pred["status"] != "COMPLETE":
                continue
            b, q = link["benchmark"], link["question_id"]
            row = truth[b,q]
            if b == "c1":
                ident = (row["world"],row["episode"],row["field"])
                period = "initial" if row["variant"] == "original" else "updated"
            else:
                ident = (row["world"],row["episode"],"order")
                period = "initial" if row["direction"] == "BA" else "updated"
            values[b,link["condition"],ident][period]=(q,pred)
    groups=defaultdict(list)
    for (bench,condition,ident), data in values.items():
        if set(data) != {"initial","updated"}:
            continue
        q, left = data["initial"]
        _, right = data["updated"]
        for measure in ("sum_logp","mean_logp"):
            a=left[measure][1]-left[measure][0]
            b=right[measure][1]-right[measure][0]
            groups[bench,condition,measure,"margin_change"].append((q,b-a))
            groups[bench,condition,measure,"crossed_zero"].append((q,int(a<0<b)))
            if condition=="Base" and b-a!=0:
                raise ValueError("Base preference for an identical prompt changed")
    for (bench,condition,measure,metric), rows in groups.items():
        n=len(rows)
        num=sum(v for _,v in rows)
        yield dict(analysis_id="D1",eval_id=bench,method=condition,condition_A="old/order_BA",
                   condition_B="new/order_AB",cohort_hash=digest(sorted(q for q,_ in rows)),
                   subgroup=measure,metric=metric,numerator=num,denominator=n,value=num/n,
                   coverage_status="COMPLETE" if n==(16 if bench=="c1" else 8) else "PARTIAL")
