"""Render the progress report from frozen prompts, saved predictions, and blinded grades."""
import csv
import io
import json
import math
import random
from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean, median
from zoneinfo import ZoneInfo

from .benchmark72 import STUDY
from .benchmark72_report import cached_fictionalqa, rank_outputs, score_answer
from .progress16_grade import FOLLOWUP, ITEM_TAG, grade_id, item_fields, payload, saved_answers, truth_rows
from .report import records
from .score import longbench_f1
from .store import ROOT, atomic, digest, read_jsonl


ARMS = ("Base", "ICL", "GA", "LIFT", "PD")
ADAPTED = ARMS[2:]
STRATEGIES = ("joint", "sequential", "mean", "sum", "TIES", "independent")
RETRIEVAL = ("ICL", "Base+BM25", "GA", "LIFT", "PD", "GA+BM25", "LIFT+BM25", "PD+BM25")
CHECKED = ("correct", "incorrect", "fine", "coarse_only")


def common(columns):
    return sorted(set.intersection(*(set(column) for column in columns))) if columns else []


def percent(value):
    return f"{100 * value:.1f}%"


def difference(value):
    return f"{100 * value:+.1f} pp"


def rate(values, intervals=True):
    n = len(values)
    if n == 0:
        return "— (0 eligible)"
    k = sum(values)
    response = f"{k}/{n} ({percent(k/n)})"
    if intervals:
        lo, hi = wilson(k, n)
        response += f" [{percent(lo)}, {percent(hi)}]"
    return response


def wilson(k, n):
    p = k / n
    z = 1.959964
    denominator = 1 + z * z / n
    middle = (p + z * z / (2 * n)) / denominator
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denominator
    return max(0.0, middle-half), min(1.0, middle+half)


def paired_cluster_interval(values, clusters, draws=1000):
    grouped = defaultdict(list)
    for value, cluster in zip(values, clusters):
        grouped[cluster].append(value)
    if len(grouped) < 4:
        return None
    groups = [(sum(v), len(v)) for v in grouped.values()]
    rng = random.Random(42)
    sampled = []
    for _ in range(draws):
        a, b = zip(*rng.choices(groups, k=len(groups)))
        sampled.append(sum(a) / sum(b))
    sampled.sort()
    return sampled[int(draws*.025)], sampled[int(draws*.975)-1]


def fmt_ci(value, values, clusters, *, delta=False):
    display = difference if delta else percent
    output = display(value)
    ci = paired_cluster_interval(values, clusters)
    if ci:
        output += f" [{display(ci[0])}, {display(ci[1])}]"
    return output


def table(lines, headings, rows):
    lines.extend(("", "| " + " | ".join(headings) + " |",
                  "| " + " | ".join("---" for _ in headings) + " |"))
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    lines.append("")


def original_scores():
    values = defaultdict(dict)
    with (STUDY / "scores.csv").open() as stream:
        for row in csv.DictReader(stream):
            values[row["benchmark"], row["condition"], row["metric"]][row["question_id"]] = float(row["score"])
    return values


def load_grade_data():
    truth = truth_rows()
    saved = saved_answers(truth)
    file = FOLLOWUP / "semantic.sqlite"
    grades = records(file) if file.is_file() else {}
    values = defaultdict(dict)
    ledger = []
    for (dataset, qid, condition), (_, prediction) in sorted(saved.items()):
        row = truth[dataset, qid]
        kinds = (False, True) if dataset == "counterfactual" and row["role"] == "target" and row["version"] == "revised" else (False,)
        for stale in kinds:
            key = grade_id(payload(row, prediction["raw"], stale))
            grade = grades.get(key, {})
            label = grade.get("label", "pending")
            values[dataset, condition, "stale" if stale else "answer"][qid] = label
            ledger.append(dict(dataset=dataset, question_id=qid, condition=condition, target="stale" if stale else "answer",
                               prediction_key=prediction["key"], grade_key=key, judge_key=grade.get("judge_key"), label=label))
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(ledger[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(ledger)
    atomic(FOLLOWUP / "semantic_readouts.csv", buffer.getvalue().encode())
    return truth, saved, values, Counter(row["label"] for row in ledger)


def correct(grades, dataset, condition, target="answer"):
    return {qid: label in ("correct", "fine") for qid, label in grades[dataset, condition, target].items()
            if label in CHECKED}


def acquisition(lines, truth, saved, grades, official):
    lines.extend(("## 1.1 Faithful acquisition", "",
                  "Qasper uses the matched Base, full-context ICL, GA, LIFT and PD question set. "
                  "Question repetition passes the question verbatim to the original LongBench scorer. "
                  "Gap recovery is (method − Base) ÷ (ICL − Base) on the same questions."))
    dataset = "qasper"
    semantic = {c: correct(grades, dataset, c) for c in ARMS}
    keys = common([semantic[c] for c in ARMS])
    if keys:
        clusters = [truth[dataset, q]["source_id"] for q in keys]
        native = {c: [longbench_f1(saved[dataset,q,c][1]["raw"], truth[dataset,q]["answers"]) for q in keys] for c in ARMS}
        answers = {c: [semantic[c][q] for q in keys] for c in ARMS}
        echo = [longbench_f1(truth[dataset,q]["question"], truth[dataset,q]["answers"]) for q in keys]
        f1_span = mean(native["ICL"]) - mean(native["Base"])
        span = mean(answers["ICL"]) - mean(answers["Base"])
        rows = [(c, fmt_ci(mean(native[c]), native[c], clusters), rate(answers[c]),
                 percent((mean(native[c])-mean(native["Base"]))/f1_span) if f1_span else "—",
                 percent((mean(answers[c])-mean(answers["Base"]))/span) if span else "—")
                for c in ARMS]
        rows.append(("Repeat question", fmt_ci(mean(echo), echo, clusters), "—", "—", "—"))
        table(lines, ["Qasper condition", "Original F1 and 95% CI", "Semantic accuracy and 95% CI",
                      "F1 gap recovered", "Semantic gap recovered"], rows)
        lines.append(f"The matched cohort contains {len(keys)} questions from {len(set(clusters))} sources. "
                     f"Echoing the question received nonzero F1 on {sum(x>0 for x in echo)}/{len(echo)} questions.")
        incidental = [(native[c][i],q,c) for c in ARMS for i,q in enumerate(keys) if not semantic[c][q] and native[c][i]>0]
        if incidental:
            high = sum(x[0]>=.5 for x in incidental)
            lines.append(f"The native metric gave some overlap credit to {len(incidental)} semantically incorrect outputs, "
                         f"including {high} with F1 of at least 50%.")
            lines.append("For example, an answer listing six of the seven requested languages, omitting Assamese, "
                         "earned 93.3 F1 and failed the completeness check.")
    _, raw = cached_fictionalqa()
    raw.update({(link["question_id"], link["condition"]):(link,pred) for link,pred in rank_outputs()})
    counts = Counter()
    official_rows = {(r["question_id"]):r for r in read_jsonl(STUDY/"manifests/fictionalqa/evaluator/queries.jsonl")}
    previous = {r["question_id"]:r["options"] for r in read_jsonl(
        ROOT/"runs/protocol48/manifests/fictionalqa/evaluator/queries.jsonl")}
    replay = defaultdict(dict)
    for (q,c),(link,pred) in raw.items():
        if q not in official_rows or c not in ARMS:
            continue
        row = official_rows[q]
        old = previous.get(q, [])
        order = old if len(old)==4 and set(old)==set(row["options"]) else row["options"]
        target = row["options"][row["label"]]
        vals = pred.get("sum_logp", [])
        if (len(order)!=4 or len(set(order))!=4 or len(vals)!=4 or not 0<=link["label"]<4
                or order[link["label"]]!=target or not all(map(math.isfinite, vals))):
            counts["invalid or unavailable"] += 1
            continue
        winners = [i for i,v in enumerate(vals) if v==max(vals)]
        counts["ties"] += len(winners)>1
        replay[c][q] = order[winners[0]] == target
        counts["checked"] += 1
        counts["disagreements"] += float(replay[c][q])!=official["fictionalqa",c,"MC accuracy"].get(q,-1)
    known = common([replay[c] for c in ARMS])
    if known:
        results = {c: [replay[c][q] for q in known] for c in ARMS}
        span = mean(results["ICL"]) - mean(results["Base"])
        table(lines, ["FictionalQA condition", "Continuation-likelihood accuracy", "Base–ICL gap recovered"],
              [(c, rate(results[c]), percent((mean(results[c])-mean(results["Base"]))/span) if span else "—") for c in ARMS])
    lines.append(f"Replayed {counts['checked']} saved candidate-score vectors. The scorer ranks the four full option strings "
                 f"by summed continuation log probability. Found {counts['disagreements']} differences from saved scores, "
                 f"{counts['ties']} ties, and {counts['invalid or unavailable']} incomplete or invalid vectors. "
                 "This readout uses a rank over option strings rather than generated-letter extraction.")


def detail(lines, truth, grades, official):
    lines.extend(("", "## 1.2 Coarse and fine recall", "",
                  "The independent judge assigned each answer to fine, coarse only, or incorrect. "
                  "Fine requires both frozen criteria. The common cohort requires a determinate grade in all conditions."))
    columns = {c:{q:l for q,l in grades["detail",c,"answer"].items() if l in CHECKED} for c in ARMS}
    keys = common(list(columns.values()))
    rows=[]
    for c, labels in columns.items():
        if not keys:
            continue
        coarse = [labels[q] in ("fine","coarse_only") for q in keys]
        fine = [labels[q]=="fine" for q in keys]
        eligible = [f for b,f in zip(coarse,fine) if b]
        old_common=common([official["detail",c,"coarse"],official["detail",c,"fine"]])
        violations=sum(official["detail",c,"fine"][q]>official["detail",c,"coarse"][q] for q in old_common)
        rows.append((c,rate(coarse),rate(fine),rate(eligible),difference(mean(fine)-mean(coarse)),
                     percent(1-mean(fine)/mean(coarse)) if any(coarse) else "—",f"{violations}/{len(old_common)}"))
    table(lines, ["Condition", "Coarse", "Fine", "Fine given coarse", "Fine − coarse", "Relative drop",
                  "Original nesting violations"],rows)
    rows=[]
    for category in sorted({truth["detail",q]["category"] for q in keys}):
        subset=[q for q in keys if truth["detail",q]["category"]==category]
        rows.append((category,len(subset),*[rate([columns[c][q]=="fine" for q in subset if columns[c][q] in ("fine","coarse_only")],
                                                  intervals=False) for c in ARMS]))
    table(lines, ["Information type", "Matched probes", *ARMS], rows)
    lines.append("The category rows report fine correctness among coarse-correct answers. Small denominators are descriptive.")
    if keys:
        pairs = []
        clusters = [truth["detail",q]["source_id"] for q in keys]
        for c,label in columns.items():
            original_coarse = official["detail",c,"coarse"]
            original_fine = official["detail",c,"fine"]
            matched = [q for q in keys if q in original_coarse and q in original_fine]
            coarse = sum(bool(original_coarse[q]) != (label[q] in ("coarse_only","fine")) for q in matched)
            fine = sum(bool(original_fine[q]) != (label[q]=="fine") for q in matched)
            diff = [int(label[q]=="fine")-int(columns["ICL"][q]=="fine") for q in keys]
            pairs.append((c,len(matched),coarse,fine,fmt_ci(mean(diff),diff,clusters,delta=True)))
        table(lines,["Nested metric check","Matched with original scorer","Coarse label changes",
                     "Fine label changes","Semantic fine Δ vs ICL"],pairs)
    if keys and all(any(labels[q] in ("fine","coarse_only") for q in keys) for labels in columns.values()):
        conditional = {m:mean(columns[m][q]=="fine" for q in keys if columns[m][q] in ("fine","coarse_only"))
                       for m in ADAPTED}
        minimum=min(conditional, key=conditional.get)
        lines.append(f"{minimum} has the lowest fine-given-coarse accuracy among the three memory methods "
                     f"({percent(conditional[minimum])}). The conditional score describes the granularity "
                     "of the saved answers under each adaptation recipe.")


def version_rows(lines, pair_maps):
    ready=common([x for x in pair_maps.values()])
    table(lines, ["Condition", "Original correct", "Revised correct", "Both versions correct",
                  "Revised given original correct", "Obsolete answer on revised"],
          [(c,rate([x[pair][0] for pair in ready]),rate([x[pair][1] for pair in ready]),
            rate([x[pair][0] and x[pair][1] for pair in ready]),
            rate([x[pair][1] for pair in ready if x[pair][0]]),rate([x[pair][2] for pair in ready]))
           for c,x in pair_maps.items()])
    return len(ready)


def counterfactual(lines, truth, saved, grades):
    from .progress16_mcq import options

    lines.extend(("", "## 1.3 Sensitivity to changing a fact", "",
                  "Original and revised documents were written independently. The same question was asked in both versions. "
                  "The free-text obsolete rate requires the revised response to endorse the old answer and miss the new answer."))
    original = {r["pair"] for r in read_jsonl(STUDY/"manifests/counterfactual/evaluator/queries.jsonl")}
    targets = defaultdict(dict)
    for (b,q),row in truth.items():
        if b=="counterfactual" and row["role"]=="target":
            targets[row["pair"]][row["version"]]=q
    for heading, subset in (("Original sample, saved free text", original),
                            ("Reserve sample, newly generated free text", set(targets) - original),
                            ("All available events, pooled free text", set(targets))):
        values={}
        for c in ARMS:
            ans=correct(grades,"counterfactual",c)
            stale=correct(grades,"counterfactual",c,"stale")
            values[c]={pair:(ans[r["original"]],ans[r["revised"]],stale[r["revised"]] and not ans[r["revised"]])
                       for pair,r in targets.items() if pair in subset and r["original"] in ans and
                       r["revised"] in ans and r["revised"] in stale}
        lines.extend(("",f"### {heading}",""))
        n=version_rows(lines, values)
        lines.append(f"{n}/{len(subset)} independently validated source pairs have complete matched grades. "
                     "Pairs with both versions scored per condition are "
                     + ", ".join(f"{c} {len(records)}" for c,records in values.items()) + ".")
    obsolete_ex = []
    for pair in sorted(original):
        row = targets[pair]
        prediction = saved.get(("counterfactual",row["original"],"Base"))
        if prediction:
            obsolete_ex.append(prediction[1]["raw"])
    if obsolete_ex:
        uncertainty_terms = ("don't know", "i do not know", "i cannot", "not enough information",
                             "no information", "insufficient", "unable", "i don't have", "fictional scenario")
        uncertain = sum(any(term in raw.lower() for term in uncertainty_terms) for raw in obsolete_ex)
        lines.append(f"Base generated text for all {len(obsolete_ex)} original items. An uncertainty-phrase scan "
                     f"found {uncertain}/{len(obsolete_ex)}. Inspection found both generic guesses and requests "
                     "for missing context. For example, Base offered a community mediation program when the "
                     "source-specific answer was Lemonade Diplomacy.")
    old_rows=options("counterfactual")
    old_lacks=sum(normalize_text(item["choices"][item["labels"][1]]) not in
                  {normalize_text(x) for x in item["rows"][0]["options"]} for item in old_rows)
    base_same=0
    for pair in original:
        r=targets[pair]
        a=saved.get(("counterfactual",r["original"],"Base"))
        b=saved.get(("counterfactual",r["revised"],"Base"))
        base_same+=bool(a and b and a[1]["prompt_hash"]==b[1]["prompt_hash"])
    lines.append(f"The original runs saved free-text answers. The inherited four answer options omit the revised target "
                 f"in {old_lacks}/{len(old_rows)} pairs. The saved reference label still points to the original answer "
                 "in both versions. The new MCQ sets keep the choices constant and correctly change the target. "
                 f"Base had identical prompts across versions for {base_same}/{len(original)} original pairs. "
                 "Identical no-context inputs give Base no information about which version is true.")
    rank_pairs = {c:{} for c in ARMS}
    total_rankable = 0
    for folder in ("counterfactual","counterfactual_extra"):
        path=FOLLOWUP/f"{folder}_options.sqlite"
        if not path.is_file():
            continue
        options_by_q={}
        validated=[r["item"] for r in records(path).values() if r["valid"]]
        for item in validated:
            for row in item["rows"]:
                options_by_q[row["question_id"]]=item
        cache=defaultdict(dict)
        failures=ties=0
        for shard in sorted(FOLLOWUP.glob(f"{folder}-*-mc.sqlite")):
            data=records(shard)
            for link in data.values():
                if link.get("task")!="b16-counterfactual-verified-mc":
                    continue
                q, c = link["question_id"],link["condition"]
                out=data.get(link["key"],{})
                item=options_by_q[q]
                old_label,new_label=item["labels"]
                label=old_label if q.endswith("/original") else new_label
                if (link["label"] != label or len(out.get("sum_logp",[])) != len(item["choices"])
                        or not all(map(math.isfinite,out["sum_logp"]))):
                    failures+=1
                    continue
                scores=out["sum_logp"]
                ties+=scores.count(max(scores))>1
                choice=max(range(len(scores)),key=scores.__getitem__)
                cache[c][q]=(choice==label,choice==old_label)
        cohort = set(item["pair"] for item in validated)
        pairs={c:{p:(cache[c][r["original"]][0],cache[c][r["revised"]][0],cache[c][r["revised"]][1])
                  for p,r in targets.items() if p in cohort and set(r.values())<=cache[c].keys()}
               for c in ARMS}
        for c in ARMS:
            rank_pairs[c].update(pairs[c])
        total_rankable += len(cohort)
        lines.extend(("",f"### New constant-choice MCQ, {'original' if folder=='counterfactual' else 'reserve'} sample",""))
        n=version_rows(lines,pairs)
        lines.append(f"{n}/{len(cohort)} validated identical-option pairs have ranked responses from all five conditions. "
                     f"The ranker found {ties} exact score ties and {failures} invalid linked records. "
                     "Pairs with both versions ranked per condition are "
                     + ", ".join(f"{c} {len(records)}" for c,records in pairs.items()) + ".")
    if total_rankable > len(original) and len(common(rank_pairs.values())) > len(original):
        lines.extend(("", "### New constant-choice MCQ, pooled sample", ""))
        n = version_rows(lines,rank_pairs)
        lines.append(f"{n}/{total_rankable} independently verified, constant-choice pairs with all five conditions.")
        lines.append("The fixed choices substantially improve recognition across the adapted methods, with a smaller "
                     "spread between GA, LIFT and PD than free text. PD has the highest both-correct point estimate "
                     "among the adapted methods in both formats. Original and revised adapters were built independently, "
                     "so this experiment measures sensitivity to changed source content.")


def normalize_text(text):
    from .score import normalize
    return normalize(text)


def mu_episode_data(truth, grades, condition, cohort):
    eligible=correct(grades,"musique",condition)
    return {episode:tuple(eligible[f"{episode}/{kind}"] for kind in ("hop1","hop2","joint"))
            for episode in cohort if all(f"{episode}/{kind}" in eligible for kind in ("hop1","hop2","joint"))}


def mu_table(lines, data):
    table(lines, ["Condition", "Episodes", "Fact 1", "Fact 2", "Both facts", "Joint",
                  "Joint given both facts", "Joint given a missed fact", "All three"], [
         (c,len(rows),rate([a for a,b,j in rows]),rate([b for a,b,j in rows]),
          rate([a and b for a,b,j in rows]),rate([j for a,b,j in rows]),
          rate([j for a,b,j in rows if a and b]),rate([j for a,b,j in rows if not(a and b)]),
          rate([a and b and j for a,b,j in rows])) for c,rows in data.items()
    ])


def mu_original_and_extra(truth):
    original={r["episode"] for r in read_jsonl(STUDY/"manifests/musique/evaluator/queries.jsonl")}
    return original,{r["episode"] for (b,_),r in truth.items() if b=="musique"}-original


def write_multihop_figure(lines, truth, grades, original, extra):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    samples = (("Original cohort", original), ("Pooled cohort", original | extra))
    panels = []
    for title, cohort in samples:
        data = {c: mu_episode_data(truth, grades, c, cohort) for c in ARMS}
        ids = common(list(data.values()))
        if ids and (title == "Original cohort" or not panels or len(ids) > panels[0][1]):
            panels.append((title, len(ids), {c: [v[q] for q in ids] for c,v in data.items()}))
    if not panels:
        return

    fig, axes = plt.subplots(1, len(panels), figsize=(6.2 * len(panels), 3.7),
                             layout="constrained", squeeze=False, sharey=True)
    groups = ((True, "Both facts correct", "#2063A3", -0.10),
              (False, "At least one fact missed", "#B45D26", 0.10))
    for axis, (title, n, data) in zip(axes[0], panels):
        for both, label, color, offset in groups:
            for index, (condition, values) in enumerate(data.items()):
                joint = [j for a,b,j in values if (a and b) == both]
                if joint:
                    count, size = sum(joint), len(joint)
                    observed = count / size
                    lo, hi = wilson(count, size)
                    axis.errorbar(index + offset, observed,
                                  yerr=[[max(0,observed-lo)], [max(0,hi-observed)]], fmt="o",
                                  color=color, capsize=3, label=label if index == 0 else None)
                    axis.annotate(f"{count}/{size}", (index + offset, observed),
                                  xytext=(8 if offset > 0 else -8, 6),
                                  textcoords="offset points", color=color, fontsize=8,
                                  ha="left" if offset > 0 else "right")
        axis.set_title(f"{title} · {n} matched episodes", loc="left", fontsize=11, weight="bold")
        axis.set_xticks(range(len(ARMS)), ARMS)
        axis.set_xlim(-0.54, len(ARMS) - 0.46)
        axis.set_ylim(0, 1.05)
        axis.yaxis.set_major_formatter(PercentFormatter(1))
        axis.grid(axis="y", color="#D7DDE3", alpha=0.7)
        axis.set_axisbelow(True)
        axis.spines[["right", "top"]].set_visible(False)
        axis.legend(loc="upper left", frameon=False, fontsize=9)
    axes[0,0].set_ylabel("Joint answer accuracy")
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=216, facecolor="white")
    plt.close(fig)
    atomic(ROOT / "results/progress16_multihop.png", buffer.getvalue())
    lines.extend(("", "![Joint answer accuracy by atomic fact recall with Wilson intervals](progress16_multihop.png)", ""))


def multihop(lines, truth, saved, grades, official):
    original,extra=mu_original_and_extra(truth)
    lines.extend(("", "## 2.1 Multi-hop reasoning", "",
                  "Each episode contributes both standalone hops and the original question. The supplied gold bridge "
                  "fills the second-hop placeholder at evaluation time. Both-fact accuracy is the conjunction of the "
                  "two atomic answers. Joint given both facts measures a behavioral composition gap."))
    for label,cohort in (("Original 64",original),("Additional episodes",extra),("Pooled episodes",original | extra)):
        data={c:mu_episode_data(truth,grades,c,cohort) for c in ARMS}
        eligible=common(list(data.values()))
        lines.extend(("",f"### {label}",""))
        mu_table(lines,{c:[v[q] for q in eligible] for c,v in data.items()})
        lines.append(f"{len(eligible)}/{len(cohort)} fully matched episodes. Individual coverage by condition is " +
                     ", ".join(f"{c} {len(v)}" for c,v in data.items())+".")
        if eligible and label != "Original 64":
            native = []
            for c in ARMS:
                by_role = []
                for role in ("hop1","hop2","joint"):
                    queries = [f"{e}/{role}" for e in eligible]
                    values = [score_answer(truth["musique",q],saved["musique",q,c][1],False,c) for q in queries]
                    by_role.append(values)
                native.append((c,len(eligible),*[percent(mean(v["F1"] for v in role)) for role in by_role],
                               percent(mean(v["EM"] for v in by_role[-1]))))
            table(lines, ["Native metrics on the same matched cases", "Episodes", "Fact 1 F1", "Fact 2 F1",
                          "Joint F1", "Joint exact match"],native)
    write_multihop_figure(lines, truth, grades, original, extra)
    invalid = sorted(q for q in (f"{e}/{role}" for e in original for role in ("hop1","hop2","joint"))
                     if any(grades["musique",c,"answer"].get(q)=="invalid_item" for c in ARMS))
    if invalid:
        lines.append(f"The independent grading flagged {len(invalid)} question texts across "
                     f"{len({q.rsplit('/',1)[0] for q in invalid})} original episodes. "
                     "For example, one item asks for a paternal grandfather, while the annotated passages and answer "
                     "describe another son of the father. The complete-triplet analysis excludes episodes with "
                     "an uncertain, invalid, or unavailable grade in any displayed arm. Native F1 below retains the original cohort.")
    if original:
        rows = []
        comparison = []
        checked = disagreements = alias_disagreements = 0
        cohort = common([mu_episode_data(truth, grades, c, original) for c in ARMS])
        for c in ARMS:
            f1 = official["musique",c,"F1"]
            means = [mean(f1[f"{e}/{role}"] for e in original) for role in ("hop1","hop2","joint")]
            outputs = [saved["musique",e+"/joint",c][1] for e in original]
            em = official["musique",c,"EM"]
            rows.append((c,*map(percent,means),percent(mean(em[e+"/joint"] for e in original)),
                         f"{mean(len(p['completion_ids']) for p in outputs):.1f}"))
            semantic = correct(grades,"musique",c)
            successes = [f"{e}/joint" for e in cohort if semantic[f"{e}/joint"]]
            comparison.append((c,len(successes),sum(f1[q] <= 0.25 for q in successes)))
            for e in original:
                for role in ("hop1","hop2","joint"):
                    q = f"{e}/{role}"
                    raw = saved["musique",q,c][1]
                    metrics = score_answer(truth["musique",q],raw,False,c)
                    for name,value in metrics.items():
                        checked += 1
                        disagreements += not math.isclose(value,official["musique",c,name][q],abs_tol=1e-12)
                    alias_disagreements += bool(metrics["EM"] and q in semantic and not semantic[q])
        table(lines, ["Original-native reference", "Fact 1 F1", "Fact 2 F1", "Joint F1", "Joint exact match",
                      "Mean joint output tokens"],rows)
        table(lines, ["Condition", "Semantically correct joint answers", "Of those, native F1 ≤25%"], comparison)
        lines.append(f"Replayed {checked:,} official MuSiQue metric values from the five arms, with {disagreements} "
                     "differences from the saved F1 and exact-match scores. "
                     f"Among original outputs with determinate semantic grades, {alias_disagreements} normalized exact "
                     "alias matches were judged incorrect. The semantic grader also accepts faithful equivalents and "
                     "answers embedded in prose. For example, ICL returned the correct age as 10 while the reference said "
                     "ten, giving native F1 of zero. ICL also often answered in full sentences, which reduce token precision.")
    native_complete = {e for e in original|extra if all(("musique",f"{e}/{role}",c) in saved
                       for c in ARMS for role in ("hop1","hop2","joint"))}
    if native_complete - original:
        native_exact = {}
        for c in ARMS:
            exact = []
            for e in sorted(native_complete):
                keys = [f"{e}/{role}" for role in ("hop1","hop2","joint")]
                exact.append(tuple(bool(score_answer(truth["musique",q],saved["musique",q,c][1],False,c)["EM"])
                                   for q in keys))
            native_exact[c] = exact
        lines.extend(("", "### Native exact match on all available outputs", ""))
        mu_table(lines,native_exact)
        lines.append(f"Native exact match is available for {len(native_complete)}/{len(original|extra)} source "
                     "episodes. This sensitivity analysis uses the released aliases and includes every episode "
                     "with complete output sets. The semantic tables apply the documented validity and grade screens.")
    validity_path = FOLLOWUP / "musique_item_validity.sqlite"
    if validity_path.is_file():
        validity = records(validity_path)
        screened = {qid:validity.get(digest([ITEM_TAG,item_fields(row)]),{}).get("label","pending")
                    for (b,qid),row in truth.items() if b=="musique"}
        evidence_rows = []
        for name,cohort in (("Original",original),("Reserve",extra)):
            episodes = [e for e in sorted(cohort)
                        if all(screened[f"{e}/{role}"]=="correct" for role in ("hop1","hop2","joint"))]
            labels = Counter(screened[f"{e}/{role}"] for e in cohort for role in ("hop1","hop2","joint"))
            evidence_rows.append((name,len(cohort),len(episodes),labels["invalid_item"],labels["uncertain"],labels["pending"]))
        table(lines, ["Independent item screen","Candidate episodes","All three texts cleared",
                      "Question texts flagged invalid","Question texts uncertain","Pending texts"],evidence_rows)
        strict_rows = []
        for name,cohort in (("Original",original),("Reserve",extra),("Pooled",original|extra)):
            by_condition = {c:mu_episode_data(truth,grades,c,cohort) for c in ARMS}
            ids = [e for e in common(list(by_condition.values()))
                   if all(screened[f"{e}/{role}"]=="correct" for role in ("hop1","hop2","joint"))]
            for c,data in by_condition.items():
                if ids:
                    strict_rows.append((name,c,len(ids),rate([data[e][2] for e in ids]),
                                        rate([data[e][2] for e in ids if all(data[e][:2])])))
        table(lines, ["Sensitivity sample","Condition","Matched episodes","Joint accuracy","Joint given both facts"],strict_rows)
        lines.append("The parallel screen used the question, references and annotated passages, without seeing a candidate "
                     "answer. It applies an additional source-support test. Some short hop labels, e.g. who owned a "
                     "sports venue, have evidence of affiliation but limited evidence of ownership. The sensitivity table "
                     "keeps the primary answer labels fixed and requires all three texts to pass this stricter screen.")
    assisted = ("Base", *ADAPTED)
    observations = {c: (correct(grades,"musique",c), correct(grades,"musique",c+"+evidence"))
                    for c in assisted}
    ids = [q for q in common([v for pair in observations.values() for v in pair])
           if q.endswith("/joint") and q.rsplit("/",1)[0] in original]
    if ids:
        rows = []
        for c,(bare,evidence) in observations.items():
            prompts = [saved["musique",q,c+"+evidence"][1]["prompt_hash"] for q in ids]
            assert prompts == [saved["musique",q,"Base+evidence"][1]["prompt_hash"] for q in ids]
            rows.append((c,rate([bare[q] for q in ids]),rate([evidence[q] for q in ids]),
                         rate([evidence[q] for q in ids if not bare[q]]),
                         rate([not evidence[q] for q in ids if bare[q]])))
        table(lines, ["Original evidence diagnostic", "Joint, no passages", "Joint, support passages in prompt",
                     "Recovered among initial failures", "Lost among initial successes"],rows)
        lines.append("The four support-passage conditions use identical saved prompt hashes. This holds the supplied "
                     "evidence fixed and compares answers on the same valid questions. It measures the benefit of "
                     "supplying annotated passages and can expose lexical-scoring differences.")


def verified_recall(official):
    from .report import records

    audit=read_jsonl(STUDY/"evaluator_only/answer_score_audit.jsonl")
    lookup={}
    for path in sorted((STUDY/"observations").glob("*rulearena_recall*.sqlite")):
        for row in records(path).values():
            lookup[row["condition"],row["question_id"]]=row["prediction_key"]
    recalled={c:dict(official["rulearena_recall",c,"recall accuracy"]) for c in ARMS}
    for row in audit:
        c,q=row["condition"],row["question_id"]
        if (row["benchmark"]=="rulearena_recall" and c in recalled and "recall accuracy" in row["metrics"]
                and lookup.get((c,q))==row["prediction_key"]):
            recalled[c][q]=1
    return recalled


# The general salary-cap exception probe is tracked separately from specific criteria.
BROAD_CAP_TAG = "salary_cap_no_exceed_without_exception"

RULE_MAP = {
    "254c60c7": "pay_or_receive_cash_maximum_in_a_year",
    "397e8e86": "aggregated_traded_player_exception_hard_cap_second_apron_level",
    "43a02d35": "defer_compensation_38_year_old",
    "7f5f3c86": "sign_and_trade_3_to_4_year",
    "85381d1d": "contract_length_at_most_2_year_minimum_player_salary_exception",
    "ae6cb6a5": "contract_length_at_most_2_year_bi_annual_exception",
    "cb16ac95": "offer_sheet_for_1_or_2_year_service_player_no_more_than_mid_level_in_first_2_year",
    "e6a1fa2c": "contract_length_at_most_3_year_mid_level_exception_for_room_team",
}


def rules(lines, official):
    rows=read_jsonl(STUDY/"manifests/rulearena/evaluator/queries.jsonl")
    probe_rows=read_jsonl(STUDY/"manifests/rulearena_recall/evaluator/queries.jsonl")
    recall=verified_recall(official)
    probe_ids = {r["question_id"].split("/")[-1][:8]: r["question_id"] for r in probe_rows}
    probes = {rule: probe_ids[probe] for probe, rule in RULE_MAP.items()}
    labels = [(r, set(r["relevant_rules"]) & probes.keys()) for r in rows]
    eligible = [(r, tags) for r, tags in labels if tags]
    unique_linked_texts = len({" ".join(r["question"].split()) for r, _ in eligible})
    broad_cap_count = sum(BROAD_CAP_TAG in r["relevant_rules"] for r in rows)
    with_broad_count = sum(bool(tags) or BROAD_CAP_TAG in r["relevant_rules"] for r, tags in labels)
    tagged_cases = {rule: [r["question_id"] for r, tags in eligible if rule in tags] for rule in probes}
    full_scores = {c: official["rulearena", c + "@4096", "official problem accuracy"] for c in ARMS}
    outputs = []
    sensitivity = []
    matched = []
    for c in ARMS:
        official_full = full_scores[c]
        right = recall[c]
        remembered = {rule for rule, q in probes.items() if right[q]}
        good = [int(official_full[r["question_id"]]) for r,tags in eligible if tags&remembered]
        bad = [int(official_full[r["question_id"]]) for r,tags in eligible if not(tags&remembered)]
        legal = [int(official_full[r["question_id"]]) for r in rows if not r["violation"]]
        illegal = [int(official_full[r["question_id"]]) for r in rows if r["violation"]]
        linked_scores = [int(official_full[r["question_id"]]) for r, _ in eligible]
        single_link_scores = [int(official_full[r["question_id"]]) for r, tags in eligible if len(tags) == 1]
        matched.append((c, rate([int(right[q]) for q in probes.values()], False),
                        rate(linked_scores), rate(single_link_scores)))
        outputs.append((c,rate(list(map(int,right.values()))),rate(legal+illegal),rate(legal),rate(illegal),
                        rate(good),rate(bad),len(remembered)))
        all_recalled = [int(official_full[r["question_id"]]) for r,tags in eligible if tags <= remembered]
        some_recalled = [int(official_full[r["question_id"]]) for r,tags in eligible
                         if tags & remembered and not tags <= remembered]
        decision = official["rulearena",c+"@4096","transaction decision"]
        sensitivity.append((c,rate(all_recalled),rate(some_recalled),rate(bad),
                            rate([int(decision[r["question_id"]]) for r in rows]) if decision else "—"))
    lines.extend(("", "## 2.2 Rule recall and application", "",
                  f"The {len(probe_rows)} recall probes were sampled across the rule text independently of scenario "
                  f"selection. {len(probes)} probes match specific criteria in the scenario annotations. Their union "
                  f"covers {len(eligible)}/{len(rows)} scenarios. The general requirement to use an exception above "
                  f"the salary cap matches another probe, but appears in {broad_cap_count}/{len(rows)} scenarios. "
                  f"Including it raises the union to {with_broad_count}/{len(rows)}. The linked comparison below "
                  "excludes that near-universal tag. For example, the 30-day trade waiting period for certain "
                  "rookies or two-way players has a recall probe and no tagged scenario in this sample."))
    table(lines, ["Condition", "Recall on linked probes", "Application on shared linked scenarios",
                  "Application on scenarios with one linked probe"], matched)
    lines.append("The shared comparison counts each released scenario record once and uses the same records for "
                 f"every condition. The {len(eligible)} linked records contain {unique_linked_texts} distinct "
                 "scenario texts after whitespace normalization. One linked probe means the recall questions cover "
                 "one relevant detail. A scenario can still require other rules.")
    lines.append("The exploratory recall-conditioned comparison below groups the linked cases separately for each "
                 "method, according to whether the method answered at least one overlapping recall probe correctly.")
    table(lines, ["Condition", "Recall", "Overall", "Legal", "Illegal", "≥1 linked rule recalled",
                  "No linked rule recalled", "Linked rules recalled"], outputs)
    table(lines, ["Condition", "All linked rules recalled", "Some linked rules recalled", "No linked rules recalled",
                  "Binary legal/illegal decision"], sensitivity)
    budgets = []
    for c in ARMS:
        after = f"{c}@4096"
        original = official["rulearena",c,"official problem accuracy"]
        full = official["rulearena",after,"official problem accuracy"]
        short = official["rulearena",after,"same run short accuracy"]
        cap = official["rulearena",after,"length cap"]
        invalid = official["rulearena",after,"unparsed"]
        keys = common([original,full,short,cap,invalid])
        if keys:
            budgets.append((c,len(keys),rate([int(original[q]) for q in keys],False),
                            rate([int(short[q]) for q in keys],False),rate([int(full[q]) for q in keys],False),
                            rate([int(cap[q]) for q in keys],False),rate([int(invalid[q]) for q in keys],False)))
    table(lines, ["Application output budget", "Matched scenarios", "Original 1,536-token run",
                 "Same 4,096-token run truncated to 1,536", "Full 4,096-token run",
                 "Hit cap at 4,096", "Unparsed final decision at 4,096"],budgets)
    lines.append("The application scores above use the benchmark’s exact verdict and, for an illegal transaction, "
                 "the required operation and team. The same-run truncation isolates the effect of giving the "
                 "saved generation more answer space. Full-rule ICL leads standalone recall. GA has the highest "
                 "full application point estimate at 65/216 and fails all 37 legal cases under the official score.")
    linked_counts = Counter(len(tags) for _,tags in eligible)
    lines.append("Of the linked scenarios, " + ", ".join(f"{n} had {k} linked {'rule' if k == 1 else 'rules'}"
                             for k, n in sorted(linked_counts.items()))
                 + ". The benchmark's tags identify relevant rules. Each rule-recall probe covers one tested detail.")
    illegal=sum(r["violation"] for r in rows)
    labels=Counter((r["violation"],r["illegal_operation"],r["problematic_team"]) for r in rows)
    lines.append(f"Always predicting a violation gives {illegal}/{len(rows)} ({percent(illegal/len(rows))}) "
                 f"on the binary decision. The modal full structured answer gives {max(labels.values())}/{len(rows)} "
                 "under the official all-fields requirement. The conditional subsets differ by method and describe "
                 "scenario success, rather than correct execution of each individual rule.")
    texts = {r["question_id"]: r["question"].removesuffix(" Answer with a short phrase or value.") for r in probe_rows}
    per_rule = []
    for rule, q in sorted(probes.items()):
        cases = tagged_cases[rule]
        cells = [
            f"{'Yes' if recall[c][q] else 'No'}, {rate([int(full_scores[c][case]) for case in cases], False)}"
            for c in ARMS
        ]
        per_rule.append((texts[q], len(cases), *cells))
    table(lines, ["Linked probe", "Tagged scenarios", *ARMS], per_rule)
    lines.append("Each method cell pairs the recall result with whole-scenario accuracy on the same tagged cases. "
                 "Scenarios can appear in multiple rows. The release identifies relevant rules and marks the illegal "
                 "operation and team, with no unique violated-rule label. Use of a specific rule therefore needs "
                 "an operation-level check where its tested criterion determines the answer.")
    from .progress16_rulearena import add_results

    add_results(lines, official)



def qasper_composition(lines, truth, saved, grades, official):
    lines.extend(("", "## 3.1 Accumulating contexts", "",
                  "Within each method and load, the score intersection covers all six strategies. "
                  "Deltas compare each strategy to the relevant-paper-only adapter on identical questions. "
                  "New reserve collections and the exploratory eight-paper pilots are shown separately."))
    b="qasper_composition"
    out=[]
    for cohort, loads in (("original",(1,2,4)),("reserve",(2,4)),("eight-paper pilot",(8,))):
        for load_size in loads:
            for m in ADAPTED:
                data={s:correct(grades,b,f"{m}-{s}") for s in STRATEGIES}
                candidates=[q for q in common(list(data.values())) if truth[b,q]["load_size"]==load_size
                            and q.startswith("qasper-composition/")== (cohort=="original")]
                if not candidates:
                    continue
                clusters=[truth[b,q]["episode"] for q in candidates]
                ref=data["independent"]
                def display(strategy):
                    scores=[data[strategy][q] for q in candidates]
                    if strategy=="independent":
                        return f"{sum(scores)}/{len(scores)} ({percent(mean(scores))})"
                    changes=[data[strategy][q]-ref[q] for q in candidates]
                    return f"{percent(mean(scores))} ({fmt_ci(mean(changes), changes, clusters, delta=True)})"
                out.append((cohort,m,load_size,len(set(clusters)),len(candidates),*[display(s) for s in STRATEGIES]))
    table(lines, ["Sample","Method","Papers","Collections","Questions",*STRATEGIES],out)
    icl = correct(grades, b, "ICL")
    cohorts = {
        "Original": ("qasper-composition", (1, 2, 4)),
        "Reserve": ("qasper-composition-extra", (2, 4)),
        "Eight-paper pilot": ("qasper-composition-extra", (8,)),
        "Matched eight-paper extension": ("qasper-composition-matched", (8,)),
    }
    icl_coverage, paired = [], []
    for cohort, (prefix, loads) in cohorts.items():
        for size in loads:
            ids = [q for (dataset, q), row in truth.items()
                   if dataset == b and q.startswith(prefix + "/") and row["load_size"] == size]
            if not ids:
                continue
            outputs = sum((b, q, "ICL") in saved for q in ids)
            icl_coverage.append((cohort, size, len(ids), outputs, rate([icl[q] for q in ids if q in icl], False)))
            if not outputs:
                continue
            for method in ADAPTED:
                arms = {s: correct(grades, b, f"{method}-{s}") for s in STRATEGIES}
                matched = [q for q in ids if q in icl and all(q in scores for scores in arms.values())]
                if matched:
                    paired.append((cohort, size, method, len(matched), rate([icl[q] for q in matched], False),
                                   *(percent(mean(arms[s][q] for q in matched)) for s in STRATEGIES)))
    lines.extend(("", "### Full-context ICL baseline", "",
                  "The base model sees all papers accumulated at that load in arrival order. "
                  "Prompts exceeding the context window are unavailable. Accuracy uses determinate semantic grades. "
                  "Comparisons use the same questions for ICL and all six adapter strategies within each row."))
    table(lines, ["Sample", "Papers", "Planned questions", "Full-context outputs", "ICL accuracy"], icl_coverage)
    table(lines, ["Sample", "Papers", "Method", "Matched questions", "ICL accuracy", *STRATEGIES], paired)
    matched_eight = {
        q: row for (dataset, q), row in truth.items()
        if dataset == b and q.startswith("qasper-composition-matched/")
    }
    if matched_eight:
        four_by_source = {
            (row["collection"], row["source_question"]): q
            for (dataset,q), row in truth.items() if dataset == b
            and row["load_size"] == 4 and q.startswith("qasper-composition/")
        }
        two_by_source = {
            (row["collection"], row["source_question"]): q
            for (dataset,q), row in truth.items() if dataset == b
            and row["load_size"] == 2 and q.startswith("qasper-composition/")
        }
        coverage, contrasts, three_loads = [], [], []
        for method in ADAPTED:
            for strategy in STRATEGIES:
                condition = f"{method}-{strategy}"
                labels = correct(grades,b,condition)
                outputs = sum((b,q,condition) in saved for q in matched_eight)
                pairs = [
                    (four_by_source[row["collection"],row["source_question"]], q, row["collection"])
                    for q,row in sorted(matched_eight.items())
                ]
                pairs = [(four,eight,cluster) for four,eight,cluster in pairs if four in labels and eight in labels]
                coverage.append((method,strategy,outputs,len(pairs),len(matched_eight)))
                if pairs:
                    earlier = [labels[four] for four,_,_ in pairs]
                    later = [labels[eight] for _,eight,_ in pairs]
                    diff = [after-before for before,after in zip(earlier,later)]
                    contrasts.append((method,strategy,len({cluster for _,_,cluster in pairs}),
                                      rate(earlier,False),rate(later,False),
                                      fmt_ci(mean(diff),diff,[cluster for _,_,cluster in pairs],delta=True)))
                common_three = [
                    (two, four, eight, collection) for four,eight,collection in pairs
                    if (two := two_by_source.get((collection, matched_eight[eight]["source_question"]))) in labels
                ]
                if common_three:
                    three_loads.append((method,strategy,len({row[3] for row in common_three}),
                                        *(rate([labels[row[pos]] for row in common_three],False)
                                          for pos in (0,1,2))))
        lines.extend(("", "### Matched four- and eight-paper capacity comparison", "",
                      "The same 42 questions from the original eight four-paper collections are asked at both "
                      "loads. Four disjoint distractor papers extend each collection. Coverage and scores are "
                      "reported as each strategy becomes available."))
        table(lines, ["Method","Strategy","Eight-paper outputs","Determinate pairs","Planned pairs"],coverage)
        table(lines, ["Method","Strategy","Collections","Four papers","Eight papers","Eight minus four"],contrasts)
        lines.append("A second comparison uses the same questions at all three loads. Its planned cohort "
                     f"contains the {len(two_by_source)} original two-paper questions.")
        table(lines, ["Method","Strategy","Collections","Two papers","Four papers","Eight papers"],three_loads)
    partial = []
    for method in ADAPTED:
        ref = correct(grades,b,f"{method}-independent")
        for load_size in (2,4,8):
            ids = [q for (dataset,q),row in truth.items() if dataset==b and q.startswith("qasper-composition-extra/")
                   and row["load_size"]==load_size]
            row = []
            for strategy in STRATEGIES:
                candidate = correct(grades,b,f"{method}-{strategy}")
                eligible = [q for q in ids if q in ref and q in candidate]
                row.append(f"{len(eligible)}/{len(ids)}")
            partial.append((method,load_size,*row))
    table(lines, ["Expanded Qasper semantic coverage","Papers",*STRATEGIES],partial)
    lines.append("Coverage in this table means that the strategy and relevant-paper-only control both have determinate "
                 "grades. The accuracy table requires a determinate grade for all six conditions.")
    eight_paper = []
    for m in ADAPTED:
        independent = correct(grades,b,f"{m}-independent")
        for strategy in STRATEGIES[:-1]:
            answers = correct(grades,b,f"{m}-{strategy}")
            ids = [q for q in common([independent,answers]) if q.startswith("qasper-composition-extra/")
                   and truth[b,q]["load_size"] == 8]
            if ids:
                delta = mean(answers[q]-independent[q] for q in ids)
                eight_paper.append((m,strategy,len(ids),rate([answers[q] for q in ids]),
                                    rate([independent[q] for q in ids]),difference(delta)))
    table(lines, ["Eight-paper strategy at available coverage", "Strategy", "Matched questions", "Accuracy",
                  "Relevant paper only", "Accuracy Δ"],eight_paper)
    native = []
    for m in ADAPTED:
        per_strategy = {strategy: official[b,f"{m}-{strategy}","F1"] for strategy in STRATEGIES}
        for load_size in (1,2,4):
            ids = [q for q in common(list(per_strategy.values())) if truth[b,q]["load_size"] == load_size]
            if ids:
                native.append((m,load_size,len(ids),*[percent(mean(values[q] for q in ids))
                                                     for values in per_strategy.values()]))
    table(lines, ["Original token F1", "Papers", "Questions", *STRATEGIES], native)
    extra_native = []
    for m in ADAPTED:
        per_strategy = {strategy:correct(grades,b,f"{m}-{strategy}") for strategy in STRATEGIES}
        for load_size in (2,4,8):
            ids = [q for q in common(list(per_strategy.values())) if q.startswith("qasper-composition-extra/")
                   and truth[b,q]["load_size"] == load_size]
            if not ids:
                continue
            f1 = [percent(mean(longbench_f1(saved[b,q,f"{m}-{strategy}"][1]["raw"],truth[b,q]["answers"])
                               for q in ids)) for strategy in STRATEGIES]
            extra_native.append((m,load_size,len(ids),*f1))
    if extra_native:
        table(lines, ["Expanded native F1 on semantic sample", "Papers", "Questions", *STRATEGIES],extra_native)
        lines.append("The eight-paper pilot extends pairs of the original collections. Several questions may share "
                     "a paper or collection, so the two pilot collections are exploratory.")
    rows=[]
    for m in ADAPTED:
        joint,seq,arrival=(correct(grades,b,f"{m}-{s}") for s in ("joint","sequential","immediate"))
        candidates=[q for q in common([joint,seq]) if q.startswith("qasper-composition/") and truth[b,q]["load_size"]==4]
        for pos in range(4):
            subset=[q for q in candidates if truth[b,q]["arrival"]==pos]
            if not subset:
                continue
            values=[seq[q]-joint[q] for q in subset]
            paired=[q for q in subset if q in arrival]
            rows.append((m,pos+1,len(subset),rate([joint[q] for q in subset],False),
                         rate([seq[q] for q in subset],False),difference(mean(values)),
                         rate([arrival[q] for q in paired],False),rate([seq[q] for q in paired],False),
                         rate([not seq[q] for q in paired if arrival[q]])))
    table(lines,["Method","Position","Matched","Joint at four","Sequential at four","Sequential − Joint",
                 "Immediate checkpoint","Final on those questions","Initially correct lost"],rows)
    paired_summary = []
    for m in ADAPTED:
        earlier, final = (correct(grades,b,f"{m}-{stage}") for stage in ("immediate","sequential"))
        ids = [q for q in common([earlier,final]) if q.startswith("qasper-composition/")
               and truth[b,q]["load_size"] == 4]
        paired_summary.append((m,len(ids),rate([earlier[q] for q in ids]),rate([final[q] for q in ids]),
                               rate([not final[q] for q in ids if earlier[q]]),
                               rate([final[q] for q in ids if not earlier[q]])))
    table(lines,["Sequential checkpoints at four papers","Matched questions","Immediate","Final",
                 "Initially correct lost","Initially incorrect recovered"],paired_summary)
    arrival_icl = correct(grades, b, "ICL-immediate")
    original = {q: row for (dataset, q), row in truth.items()
                if dataset == b and q.startswith("qasper-composition/")}
    by_load = {(row["collection"], row["source_question"], row["load_size"]): q
               for q, row in original.items()}
    checkpoints = {m: (correct(grades, b, f"{m}-immediate"), correct(grades, b, f"{m}-sequential"))
                   for m in ADAPTED}
    matched = []
    for q, row in sorted(original.items()):
        if row["load_size"] != 4 or q not in icl:
            continue
        arrival_id = by_load.get((row["collection"], row["source_question"], row["arrival"] + 1))
        earlier_icl = icl.get(arrival_id, arrival_icl.get(q))
        if earlier_icl is not None and all(q in a and q in f for a, f in checkpoints.values()):
            matched.append((q, earlier_icl))
    lines.extend(("", "### Full-context ICL at arrival versus after four papers", "",
                  "The ICL prompt contains all papers through the target paper's arrival, then all four papers. "
                  "All methods use the same questions with determinate grades at both checkpoints. "
                  "Fourth-paper questions are unchanged for ICL because their two prompts are identical."))
    if matched:
        panels = [(m, [a[q] for q, _ in matched], [f[q] for q, _ in matched])
                  for m, (a, f) in checkpoints.items()]
        panels.append(("ICL", [a for _, a in matched], [icl[q] for q, _ in matched]))
        table(lines, ["Method", "Matched questions", "At arrival", "After four papers", "Initially correct lost"],
              [(m, len(matched), rate(a, False), rate(f, False),
                rate([not end for start, end in zip(a, f) if start], False)) for m, a, f in panels])
        lines.append("Matched questions by paper arrival: " +
                     ", ".join(f"{i}: {sum(original[q]['arrival'] == i-1 for q, _ in matched)}"
                               for i in range(1, 5)) + ".")
    rows=[]
    for m in ADAPTED:
        joint=official[b,f"{m}-joint","F1"]
        seq=official[b,f"{m}-sequential","F1"]
        independent=official[b,f"{m}-independent","F1"]
        for p in (False,True):
            ids=[q for q in common([joint,seq,independent]) if truth[b,q]["load_size"]==4 and (truth[b,q]["arrival"]==3)==p]
            rows.append((m,"4th" if p else "1st–3rd",len(ids),*[percent(mean(a[q] for q in ids)) for a in (joint,seq,independent)]))
    table(lines,["Original F1 by position","Positions","Questions","Joint","Sequential","Relevant paper only"],rows)
    lines.append("The saved four-paper aggregate uses eight collections and 42 questions. Its position breakdown has "
                 "34 earlier-paper questions and 8 fourth-paper questions, with the aggregate recovered by weighting "
                 "by these counts. "
                 "The intermediate checkpoint comparison uses each identical question after its own update and "
                 "after the final update.")
    for load_size in (2,4):
        failed=[(q,p) for (benchmark,q,c),(_,p) in saved.items() if benchmark==b and c=="GA-sum"
                and q.startswith("qasper-composition/") and truth[b,q]["load_size"]==load_size]
        if not failed:
            continue
        blank=sum(not p["raw"].strip() for _,p in failed)
        capped=sum(p["stop"]=="length" for _,p in failed)
        exact_patterns=Counter(p["raw"][:50].replace("\n"," ") for _,p in failed)
        lines.append(f"GA SUM at {load_size} papers produced {blank}/{len(failed)} blank outputs and "
                     f"{capped}/{len(failed)} length-capped outputs. "
                     f"The largest groups of identical first 50 characters contain "
                     f"{', '.join(map(str,[n for _,n in exact_patterns.most_common(3)]))} responses.")
    merges = defaultdict(dict)
    for path in (STUDY / "writes").glob("*ga*qasper_composition*.sqlite"):
        for record in records(path).values():
            if record.get("rule") in ("sum","mean") and record.get("layer_norms"):
                merges[tuple(record["parent_keys"])][record["rule"]] = record["layer_norms"]
    norms = defaultdict(list)
    for parents, operators in merges.items():
        if operators.keys() >= {"mean","sum"}:
            for layer, norm in operators["mean"].items():
                if norm > 0:
                    norms[len(parents)].append(operators["sum"][layer] / norm)
    if norms:
        table(lines, ["GA parent adapters", "Nonzero layer comparisons", "Median SUM ÷ mean norm", "Min to max"],
              [(n,len(values),f"{median(values):.4f}×",f"{min(values):.4f}×–{max(values):.4f}×")
               for n,values in sorted(norms.items())])
    lines.append("Across the original 42 four-paper questions, LIFT and PD show the largest losses from the "
                 "immediate to the final sequential checkpoint. The newest paper group has only eight questions. "
                 "The reserve retention and eight-paper results are sensitive to the available paper collections.")
    lines.append("SUM installs the unscaled sum of each adapter’s effective weight deltas. The same parent set therefore "
                 "produces an update N times its arithmetic mean before the BF16 write. The 19 merge and sequential "
                 "tests passed, including effective-delta arithmetic, exact restoration and global TIES. The output "
                 "degeneration and norm ratios are consistent with amplification of the adapter update.")


def independent_merges(lines, truth, saved, grades, official):
    original,_=mu_original_and_extra(truth)
    cross={e for e in original if truth["musique",e+"/joint"]["cross_group"]}
    lines.extend(("", "## 3.2 Combining independently written memories", "",
                  "The cross-group subset requires the two benchmark support passages to be in different title-based partitions. "
                  "The full set also includes episodes with both supporting passages in the same partition."))
    for name,cohort in (("All 64 original episodes",original),("32 cross-group episodes",cross)):
        lines.extend(("",f"### {name}",""))
        arms = [c for m in ADAPTED for c in (m,*(f"{m}-{s}" for s in ("A","B","sequential","mean","sum","TIES")))]
        data = {c:mu_episode_data(truth,grades,c,cohort) for c in arms}
        keys = common(list(data.values()))
        mu_table(lines,{c:[values[q] for q in keys] for c,values in data.items()})
        lines.append(f"All 21 conditions share the same {len(keys)} evaluable episodes.")
    rows=[]
    for m in ADAPTED:
        v=official["musique",m,"F1"]
        rows.append((m,*[percent(mean(v[e+"/joint"] for e in cohort)) for cohort in (original,cross)]))
    table(lines,["The same joint-adaptation outputs","Original 64 joint F1","Cross-group 32 joint F1"],rows)
    lines.append("The joint-adaptation rows reuse the same generation for an episode across these sections, including "
                 "the same source, distractors, prompt and native scorer. Changing from all episodes to the cross-group "
                 "episodes changes the cohort only. For PD the same generations score 16.0 F1 across 64 and 15.7 F1 "
                 "on the cross-group 32. The PD merge results below are keyed to the saved condition labels.")
    rows=[]
    for m in ADAPTED:
        rows.append((m,*[percent(mean(official["musique",c,"F1"][e+"/joint"] for e in cross))
                        for c in (m,*(f"{m}-{s}" for s in ("sequential","mean","sum","TIES")))]))
    table(lines,["Saved cross-group F1","Joint","Sequential","Mean","SUM","TIES"],rows)
    lines.append("The saved PD mean and SUM scores are 8.1 and 13.3 F1. The pinned scorer gives 16.7 F1 "
                 "for GA joint on the 32 saved outputs.")
    paired_rows = []
    for m in ADAPTED:
        joint = mu_episode_data(truth,grades,m,cross)
        for strategy in ("mean","sum","TIES","sequential"):
            alternate = mu_episode_data(truth,grades,f"{m}-{strategy}",cross)
            keys = common([joint,alternate])
            deltas = [alternate[e][2]-joint[e][2] for e in keys]
            both = [e for e in keys if all(joint[e][:2]) and all(alternate[e][:2])]
            paired_rows.append((m,strategy,len(keys),fmt_ci(mean(deltas),deltas,keys,delta=True),
                                rate([joint[e][2] for e in both]),rate([alternate[e][2] for e in both])))
    table(lines,["Cross-group paired contrast","Strategy","Matched episodes","Joint accuracy Δ vs joint writing",
                 "Joint accuracy when both setups recall both hops, joint writing",
                 "Joint accuracy when both setups recall both hops, tested strategy"],paired_rows)
    lines.append("The last two columns condition on both methods answering both facts on the same episode. "
                 "This controls the selection of episodes in that comparison. Some intersections are very small.")
    lines.append("For cross-group LIFT, mean merging and joint writing recall both facts on 12/28 episodes each, "
                 "while joint success conditional on both facts is 2/12 and 5/12 respectively. For GA, SUM records "
                 "no episodes with both hops correct. Those two observations separate poor recall from difficulty "
                 "using independently accessible facts to answer the original question. Small conditional samples "
                 "limit the precision of the comparison.")


def judge_validation(lines):
    path = FOLLOWUP / "validation_sample.json"
    if not path.exists():
        return
    cases = json.loads(path.read_text())
    grades = records(FOLLOWUP / "semantic.sqlite")
    for case in cases:
        grade = grades.get(case["grade_key"], {})
        case["judge"] = grade.get("label")
        case["judge_key"] = grade.get("judge_key")
    atomic(path, (json.dumps(cases, indent=2) + "\n").encode())
    restricted = "low-overlap accepted joint answer"
    unique = {case["grade_key"]: case for case in cases if case["stratum"] != restricted}
    audited = [case for case in unique.values() if case["judge"] is not None]
    agree = sum(case["judge"] == case["review"] for case in audited)
    lines.extend(("", "## Scoring checks", "",
                  "The semantic grader passed all 10 prespecified calibration cases.",
                  f"On a small independent, blinded review of {len(audited)} unique answer judgments "
                  f"covering Qasper, MuSiQue, nested detail and revised FictionalQA, "
                  f"the reviewer and grader agreed on {agree}/{len(audited)}. "
                  "The sample spans easy and disputed scoring cases and gives a reproducibility check. "
                  "One disagreement concerns whether a historically named tennis organization identifies the "
                  "same entity as the reference. The report retains the frozen judge output.", ""))
    difficult = [case for case in cases if case["stratum"] == restricted and case["judge"] is not None]
    if difficult:
        support = sum(case["judge"] == case["review"] for case in difficult)
        lines.append(f"A separate targeted audit confirmed {support}/{len(difficult)} of the sampled MuSiQue joint "
                     "answers that the semantic judge accepted despite native F1 of 25% or less. The borderline "
                     "response gave the North Pole region for an exact latitude. This one-sided sample tests why "
                     "the scores differ. The primary table uses the frozen judge labels.")


def progress_summary(lines, truth, saved, grades):
    original, extra = mu_original_and_extra(truth)
    original_data = {c: mu_episode_data(truth,grades,c,original) for c in ARMS}
    ids = common(list(original_data.values()))
    count = {c: sum(data[q][2] for q in ids) for c,data in original_data.items()}
    jointly_correct = {c: [data[q][2] for q in ids if all(data[q][:2])]
                       for c,data in original_data.items()}
    extra_data = {c:mu_episode_data(truth,grades,c,extra) for c in ARMS}
    extra_keys = common(list(extra_data.values()))
    extension = len(extra_keys)
    generated = sum(all(("musique",f"{e}/{role}",c) in saved
                    for c in ARMS for role in ("hop1","hop2","joint")) for e in extra)
    pooled = len(ids) + extension
    pooled_notes = []
    if extension:
        pooled_counts = {c:count[c] + sum(extra_data[c][q][2] for q in extra_keys) for c in ARMS}
        pooled_notes.append(f"- With {extension} reserve episodes available in all five conditions, pooled joint "
                            f"accuracy is " + ", ".join(f"{k}/{pooled} for {c}" for c,k in pooled_counts.items())
                            + ". See the sample-specific tables and item-screening sensitivity analysis below.")
    fid = {r["pair"] for r in read_jsonl(STUDY/"manifests/counterfactual/evaluator/queries.jsonl")}
    targets = defaultdict(list)
    for (b,q),row in truth.items():
        if b == "counterfactual" and row["role"] == "target":
            targets[row["pair"]].append(q)
    matched = set(common([correct(grades,"counterfactual",c) for c in ARMS]))
    stale = set(common([correct(grades,"counterfactual",c,"stale") for c in ARMS]))
    matched &= {q for _,qs in targets.items() for q in qs if q in stale or truth["counterfactual",q]["version"] == "original"}
    revised_complete = sum(len(qs)==2 and set(qs)<=matched for p,qs in targets.items() if p not in fid)
    qasper = {}
    for method in ADAPTED:
        columns = [correct(grades,"qasper_composition",f"{method}-{strategy}") for strategy in STRATEGIES]
        qasper[method] = len([q for q in common(columns) if q.startswith("qasper-composition-extra/")])
    planned_qasper = sum(b=="qasper_composition" and q.startswith("qasper-composition-extra/") for b,q in truth)
    present = len(targets) - len(fid)
    lines.extend(("## Main findings", "",
                  "- Qasper token F1 gave partial credit to incomplete answers and to question echoes. Semantic accuracy "
                  "shows substantially less of the Base-to-ICL gap recovered by weight adaptation.",
                  f"- On {len(ids)} matched original MuSiQue episodes, semantic joint accuracy was " +
                  ", ".join(f"{value}/{len(ids)} for {c}" for c,value in count.items()) +
                  ". The score changes reflect answer wording and verbosity as well as correctness.",
                  f"- Recalling each standalone fact left a composition gap. On those same episodes, LIFT answered "
                  f"{sum(jointly_correct['LIFT'])}/{len(jointly_correct['LIFT'])} joint questions correctly when both "
                  f"facts were right and PD answered {sum(jointly_correct['PD'])}/{len(jointly_correct['PD'])}.",
                  *pooled_notes,
                  "- Capability results use independently adapted papers and paired questions. Flexible extraction "
                  "recovers many GA and LIFT math answers, while their flexible GSM8K accuracy remains below Base.",
                  "- Latency gains are most pronounced before the first token. Cached ICL is fastest end-to-end on the "
                  "tested MultiFieldQA document. Adapter-only inference does not uniformly reduce total latency.",
                  "", "## Coverage at this report update", ""))
    table(lines, ["Work", "Coverage", "Source"],
          [("Original experimental questions", "All requested analysis sections below",
            "Saved predictions and rescoring"),
           ("MuSiQue extra", f"{generated}/{len(extra)} complete output sets, "
            f"{extension}/{len(extra)} match the semantic analysis eligibility",
            "New generations"),
           ("FictionalQA reserve", f"{revised_complete}/{present} judged with both versions in all five arms",
            "New generations and separately ranked MCQ"),
           ("Qasper extra, across available loads", ", ".join(f"{m} {n}/{planned_qasper}" for m,n in qasper.items()),
            "New reads and reused single-paper adapters"),
           ("Qasper immediate sequential checkpoints", "All three methods on the original four-paper sample",
            "Newly evaluated checkpoints"),
           ("Latency and decode profiles", "Both benchmarks, one source per benchmark",
            "New profiles on the same question cycles")])
    lines.append("Coverage counts use common evaluable examples. Further details distinguish questions with unavailable "
                 "runs, invalid references, or uncertain scoring. The FictionalQA reserve was limited to independent "
                 "eligible benchmark events.")


def main():
    FOLLOWUP.mkdir(exist_ok=True)
    truth,saved,grades,counts=load_grade_data()
    official=original_scores()
    lines=["# Research progress report","","Updated "+datetime.now(ZoneInfo("America/New_York")).strftime("%B %d, %Y at %H:%M Eastern")+".","",
           "Original benchmark F1 and rule/classification scores are retained. Semantic accuracy credits a complete "
           "answer in prose and rejects incidental overlap. The judge receives no method labels. "
           "The report labels new generations separately from rescoring. In rate tables, brackets show 95% Wilson "
           "intervals. They are marginal and descriptive when multiple rows share a document. "
           "Paired document/collection bootstrap intervals are used where indicated.","",
           "Judge result coverage by linked output is "+", ".join(f"{k} {v:,}" for k,v in sorted(counts.items()))+".", ""]
    progress_summary(lines,truth,saved,grades)
    lines.append("")
    acquisition(lines,truth,saved,grades,official)
    detail(lines,truth,grades,official)
    counterfactual(lines,truth,saved,grades)
    multihop(lines,truth,saved,grades,official)
    rules(lines,official)
    qasper_composition(lines,truth,saved,grades,official)
    independent_merges(lines,truth,saved,grades,official)
    from .progress16_controls import capability, efficiency
    capability(lines,official)
    efficiency(lines,truth,saved,grades,official)
    judge_validation(lines)
    lines.extend(("", "## Reproduction and coverage", "",
                  "- Original study and scores: [December benchmark report](benchmark72.md).",
                  "- Semantic labels, reply IDs, and validated option sets: `runs/benchmark72/progress16/`.",
                  "- New, frozen samples: `runs/benchmark72/manifests/{musique,counterfactual,qasper_composition}_extra/`.",
                  "- See [the reproduction notes](../protocol/progress16.md) for commands, validation and outputs.", ""))
    atomic(ROOT/"results/progress16.md",("\n".join(lines)+"\n").encode())


if __name__ == "__main__":
    main()
