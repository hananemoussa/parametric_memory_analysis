"""Capability preservation and computational efficiency for the progress report."""
import argparse
import io
import json
import math
import re
from collections import Counter, defaultdict
from statistics import mean

from .benchmark72 import STUDY
from .benchmark72_report import outputs, synthesis_gpu_seconds
from .benchmark72_write import index
from .progress16_grade import FOLLOWUP
from .report import observed, records, score
from .score import longbench_f1
from .store import ROOT, RUN, atomic, read_jsonl


CAPABILITIES = (
    ("mmlu_pro", "accuracy", "MMLU-Pro"),
    ("ifeval", "prompt_strict", "IFEval prompt strict"),
    ("ifeval", "prompt_loose", "IFEval prompt loose"),
    ("platinum", "strict", "GSM8K-Platinum strict"),
    ("platinum", "flexible", "GSM8K-Platinum flexible"),
)
CAPMETHODS = ("Base+article", "GA", "LIFT", "PD")


def capability(lines, official):
    from .progress16_report import common, difference, fmt_ci, percent, rate, table

    lines.extend(("", "## 4 Selective adaptation and general capabilities", "",
                  "Each comparison uses the same question and Qasper anchor for all four article/adaptation arms, "
                  "and the original Base answer on that question. The Base answer is reused across anchors. "
                  "The delta’s 95% interval bootstraps independently adapted anchor documents."))
    rows=[]
    for dataset,metric,display in CAPABILITIES:
        base=official[dataset,"Base",metric]
        anchor_ids=sorted({condition.split("@",1)[1] for b,condition,m in official
                           if b==dataset and m==metric and condition.startswith("GA@") and ":scale" not in condition})
        pairs={c:[] for c in CAPMETHODS}
        for anchor in anchor_ids:
            matched=common([base,*[official[dataset,f"{c}@{anchor}",metric] for c in CAPMETHODS]])
            for c in CAPMETHODS:
                column=official[dataset,f"{c}@{anchor}",metric]
                pairs[c].extend((anchor,q,int(base[q]),int(column[q])) for q in matched)
        for c, matched in pairs.items():
            if not matched:
                continue
            b=[r[2] for r in matched]; a=[r[3] for r in matched]
            diff=[after-before for before,after in zip(b,a)]
            rows.append((display,c,len(set(r[0] for r in matched)),len(set(r[1] for r in matched)),
                         len(matched),percent(mean(b)),percent(mean(a)),
                         fmt_ci(mean(diff),diff,[r[0] for r in matched],delta=True),
                         rate([not after for before,after in zip(b,a) if before]),
                         rate([after for before,after in zip(b,a) if not before])))
    table(lines,["Benchmark","Condition","Anchors","Unique questions","Paired reads","Base","After",
                 "After − Base","Regression among Base-correct","Recovery among Base-incorrect"],rows)
    lines.append("Each of GA, LIFT and PD was evaluated after separately adapting to six Qasper papers. "
                 "The article-only baseline adds the paper to the prompt. A check on equality of the complete "
                 "case sets is applied before all comparisons.")
    audit=FOLLOWUP/"capability_audit.json"
    if audit.is_file():
        metrics=json.loads(audit.read_text())
        table(lines,["Independent scoring replay","Checked metric values","Disagreements"],
              [(name,v["checks"],v["disagreements"]) for name,v in sorted(metrics["replay"].items())])
        table(lines,["MMLU-Pro extraction route","Readouts"],sorted(metrics["mmlu_routes"].items()))
        if "mmlu_regressions" in metrics:
            routes = ("First explicit answer", "Answer colon fallback",
                      "Last uppercase letter fallback", "No extracted answer")
            table(lines, ["MMLU errors on Base-correct items", *routes], [
                (method, *(values.get(route, 0) for route in routes))
                for method,values in sorted(metrics["mmlu_regressions"].items())
            ])
        lines.append("MMLU-Pro uses the pinned authors’ extractor. Its last-letter fallback can pick up an incidental letter. "
                     "The local metric counts missing extracted choices as incorrect. The authors’ standalone evaluation "
                     "script falls back to random guessing in that case. The table of regressions includes cases "
                     "with an explicitly formatted answer that selected a wrong option. "
                     "GSM8K-Platinum strict uses the first number following the four-hash marker. Flexible uses the final "
                     "numeric match, whether or not the marker occurs. Both strip dollar signs, commas and trailing periods "
                     "and count length-capped outputs as incorrect, unless a recognized textual stop precedes the cap. "
                     f"Removing the cap rule would rescue {metrics['cap_matches']['strict']} strict and "
                     f"{metrics['cap_matches']['flexible']} flexible responses in the replay. "
                     "IFEval uses the official prompt strict and loose rules. The replay also checks both instruction-level metrics.")



def capability_audit():
    from .preservation import platinum_score
    from .progress16_report import original_scores

    official=original_scores()
    wanted={key for key,v in official.items() if key[0] in ("mmlu_pro","platinum","ifeval") and
            (key[1]=="Base" or ("@" in key[1] and ":scale" not in key[1] and key[1].split("@")[0] in CAPMETHODS))}
    truth={(r["benchmark"],r["question_id"]):r for r in read_jsonl(STUDY/"manifests/preservation/evaluator/queries.jsonl")}
    earlier={(r["benchmark"],r["question_id"]):r for r in read_jsonl(RUN/"manifests/preservation/evaluator/queries.jsonl")}
    values={}
    for (b,q,c,mc),(pred,_) in observed().items():
        if not mc and c=="Base" and (b,q) in earlier and (b,q) in truth and all(
                earlier[b,q][field]==truth[b,q][field] for field in ("question","answers","limit")):
            values[b,q,c]=pred
    for link,pred in outputs():
        b,q,c=link["benchmark"],link["question_id"],link["condition"]
        if (b,q) in truth and not link["mc"] and (c=="Base" or ("@" in c and ":scale" not in c)):
            values[b,q,c]=pred
    checked=defaultdict(Counter)
    routes=Counter()
    regressions=defaultdict(Counter)
    cap=Counter({"strict":0,"flexible":0})
    for (b,q,c),pred in sorted(values.items()):
        if pred["status"]!="COMPLETE":
            continue
        row=truth[b,q]
        metrics=score(b,row,pred,False,c)
        for metric,value in metrics.items():
            key=b,c,metric
            if key in wanted and q in official[key]:
                checked[b]["checks"]+=1
                checked[b]["disagreements"]+=abs(value-official[key][q])>1e-9
        if b=="mmlu_pro":
            raw=pred["raw"]
            if re.search(r"answer is \(?([A-J])\)?",raw):
                route="First explicit answer"
            elif re.search(r".*[aA]nswer:\s*([A-J])",raw):
                route="Answer colon fallback"
            elif re.search(r"\b[A-J]\b(?!.*\b[A-J]\b)",raw,re.DOTALL):
                route="Last uppercase letter fallback"
            else:
                route="No extracted answer"
            routes[route]+=1
            method, separator, anchor = c.partition("@")
            paired = separator and method in CAPMETHODS and all(
                q in official[b,f"{other}@{anchor}","accuracy"] for other in CAPMETHODS)
            if paired and official[b,"Base","accuracy"].get(q) == 1 and metrics["accuracy"] == 0:
                regressions[method][route] += 1
        if b=="platinum" and pred["stop"]=="length":
            alternative=platinum_score(pred["raw"],row["answers"][0],"eos")
            for metric in ("strict","flexible"):
                cap[metric]+=alternative[metric]-metrics[metric]
    output=dict(replay=checked,mmlu_routes=routes,mmlu_regressions=regressions,cap_matches=cap)
    atomic(FOLLOWUP/"capability_audit.json",(json.dumps(output,indent=2)+"\n").encode())
    print(json.dumps(output),flush=True)


def efficiency_figure(lines, profiles, quality):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    colors = {"ICL":"#194C82", "Base+BM25":"#194C82", "GA":"#007D68", "LIFT":"#B45D26", "PD":"#72468D"}
    labels = {"Base+BM25":"BM25", "ICL":"Full ICL"}
    fig,axes = plt.subplots(1,2,figsize=(10,3.8),layout="constrained",sharex=True)
    pts = []
    for ax,dataset,title in zip(axes,("multifieldqa_en","qasper"),("MultiFieldQA-en","Qasper")):
        table = {}
        n = 0
        for row in profiles:
            if row["dataset"] != dataset:
                continue
            method,condition = row["method"].upper(),row["condition"]
            label = ("ICL" if condition=="full ICL" else "Base+BM25" if condition=="BM25"
                     else method if condition=="memory" else method+"+BM25" if condition=="memory + BM25"
                     else None)
            if label is not None:
                table[label] = row["read_seconds"] / row["count"]
        for label,x in sorted(table.items()):
            if (dataset,label) not in quality:
                continue
            y,n = quality[dataset,label]
            family = label.split("+")[0] if label!="Base+BM25" else label
            marker = "s" if "+BM25" in label else "o"
            color = colors[family]
            txt = labels.get(label,label.replace("+BM25"," + BM25"))
            ax.scatter(x,y,color=color,marker=marker,s=38,zorder=3)
            offset = {
                "ICL": (6,6), "Base+BM25":(-9,-11), "GA": (5,6), "LIFT":(-7,-12), "PD":(5,6),
                "GA+BM25":(5,6), "LIFT+BM25":(-6,6), "PD+BM25":(6,6),
            }[label]
            if dataset == "qasper" and label == "PD":
                offset = (-7,6)
            ha = "right" if offset[0] < 0 else "left"
            ax.annotate(txt,(x,y),xytext=offset,textcoords="offset points",color=color,fontsize=8,ha=ha)
            pts.append(label)
        ax.set_title(f"{title} · {n} matched QA",loc="left",fontsize=11,weight="bold")
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_xlabel("End-to-end latency (s)")
        ax.set_xlim(0.85,2.1)
        ax.set_ylim(0,1)
        ax.grid(color="#D7DDE3",alpha=.7)
        ax.set_axisbelow(True)
        ax.spines[["right","top"]].set_visible(False)
    if not pts:
        plt.close(fig)
        return
    axes[0].set_ylabel("Semantic QA accuracy")
    output = io.BytesIO()
    fig.savefig(output,format="png",dpi=216,facecolor="white")
    plt.close(fig)
    atomic(ROOT/"results/progress16_efficiency.png",output.getvalue())
    lines.extend(("", "![Semantic answer quality versus end-to-end latency](progress16_efficiency.png)",
                  "The figure combines broad held-out QA scores with representative one-document timing profiles. "
                  "The two measurements use the same conditions and benchmark, with different sample sizes.", ""))


def efficiency(lines, truth, saved, grades, official):
    from .progress16_report import RETRIEVAL, common, correct, fmt_ci, percent, rate, table

    lines.extend(("", "## 5 Computational efficiency", "",
                  "The quality table uses natural, standard-length generations on the same questions in all eight "
                  "conditions. Token counts include the complete prompt and generated token IDs, including an EOS "
                  "token when present. The timing workload uses fixed 32-token decoding on one document per benchmark."))
    rows=[]
    quality={}
    for dataset in ("multifieldqa_en","qasper"):
        values={c:correct(grades,dataset,c) for c in RETRIEVAL}
        qs=common(list(values.values()))
        clusters=[truth[dataset,q]["source_id"] for q in qs]
        for c in RETRIEVAL:
            preds=[saved[dataset,q,c][1] for q in qs]
            if not preds:
                continue
            sim=[values[c][q] for q in qs]
            quality[dataset,c] = (mean(sim),len(qs))
            acts=[longbench_f1(p["raw"],truth[dataset,q]["answers"]) for q,p in zip(qs,preds)]
            delta=[values[c][q]-values["Base+BM25"][q] for q in qs]
            lengths=[len(p["completion_ids"]) for p in preds]
            rows.append((dataset,c,len(qs),f"{mean(p['prompt_length'] for p in preds):.1f}",f"{mean(lengths):.1f}",
                         f"{mean(p['prompt_length']+n for p,n in zip(preds,lengths)):.1f}",
                         rate([p["stop"]=="length" for p in preds],False),percent(mean(acts)),rate(sim),
                         fmt_ci(mean(delta),delta,clusters,delta=True)))
    table(lines,["Benchmark","Condition","Questions","Mean prompt tokens","Mean generated tokens","Mean total tokens",
                 "At generation cap","Original F1","Semantic accuracy","Semantic Δ vs Base+BM25"],rows)

    cached_rows = []
    for dataset in ("multifieldqa_en", "qasper"):
        full = correct(grades,dataset,"ICL")
        cached = correct(grades,dataset,"ICL-prefix-cached")
        qs = common([full,cached])
        if not qs:
            continue
        delta = [cached[q] - full[q] for q in qs]
        clusters = [truth[dataset,q]["source_id"] for q in qs]
        exact = sum(saved[dataset,q,"ICL"][1]["raw"] == saved[dataset,q,"ICL-prefix-cached"][1]["raw"] for q in qs)
        cached_rows.append((dataset,len(qs),f"{exact}/{len(qs)}",rate([full[q] for q in qs]),
                            rate([cached[q] for q in qs]),fmt_ci(mean(delta),delta,clusters,delta=True)))
    if cached_rows:
        table(lines,["Independent cached-ICL quality readout","Matched questions","Identical response",
                     "Full ICL semantic accuracy","Cached ICL semantic accuracy","Cached − full"],cached_rows)
        lines.append("These saved quality comparisons used the released QA cohorts. The single-document latency "
                     "profiles below use a separate exact output-parity gate.")

    path=FOLLOWUP/"timing.sqlite"
    base={}
    profiles=[]
    if path.is_file():
        profiles=[r for r in records(path).values() if r["status"]=="COMPLETE" and r["count"]==100]
        def workload(r):
            info=r["hardware"]
            return (r["dataset"],r["source_id"],tuple(r["questions"]),
                    info["device"],info["precision"],info["batch_size"],info["fixed_output_tokens"])
        for r in profiles:
            if r["condition"]=="full ICL":
                base[workload(r)]=r
        rows=[]
        for r in sorted(profiles,key=lambda x:(x["dataset"],x["method"],x["condition"])):
            ref=base.get(workload(r),{})
            ttft=1000*r["total_prefill_seconds"]/r["count"]
            ttlt=r["read_seconds"]/r["count"]
            n=float(r["count"])
            rows.append((r["dataset"],r["method"].upper(),r["condition"],r["count"],
                         f"{r['total_input_tokens']/n:.0f}",
                         f"{r['total_input_tokens']/n-r.get('cached_prefix_tokens',0):.0f}",
                         f"{ttft:.1f} ms",f"{ttlt:.3f} s",f"{(r['total_generated_tokens']-n)/r['decode_seconds']:.2f}",
                         percent(1-r["total_prefill_seconds"]/ref["total_prefill_seconds"]) if ref else "—",
                         percent(1-r["read_seconds"]/ref["read_seconds"]) if ref else "—"))
        table(lines,["Benchmark","Reader","Prompt condition","Calls","Prompt tokens","Fresh input tokens",
                     "Model TTFT","End-to-end","Decode tokens/s after first","TTFT saving vs ICL",
                     "End-to-end saving vs ICL"],rows)
        lines.append("Timing profiles use the same A100 hardware, batch size, question cycle and fixed output length. "
                     "Model TTFT measures the first forward pass. End-to-end time includes retrieval where applicable. "
                     "The decoding rate uses explicitly timed steps 2–32. Each 100-call profile repeats the same "
                     "three questions for MultiFieldQA and two questions for Qasper, in batches of one. "
                     "Qasper’s tested prefix cache failed the token-parity check, so Qasper cached "
                     "latency is omitted.")

    if profiles and quality:
        efficiency_figure(lines,profiles,quality)
    legacy=records(STUDY/"timing.sqlite")
    completed=[r for r in legacy.values() if r["status"]=="COMPLETE"]
    previous=[r for r in completed if r["count"]==1000]
    checkpoints={(r["job"],r["dataset"],r["source_id"],r["condition"],r["count"]):r for r in completed}
    writes={}
    for directory in (RUN, STUDY):
        for file in (directory/"writes").glob("*ga*.sqlite"):
            writes.update({key:v for key,v in records(file).items() if "seconds" in v})
    for method in ("lift","pd"):
        writes.update({v["key"]:v for v in index(method).values()})
    rows=[]
    for dataset in ("multifieldqa_en","qasper"):
        for method in ("ga","lift","pd"):
            for variant in ("memory","memory + BM25"):
                target=[r for r in previous if (r["dataset"],r["method"],r["condition"])==(dataset,method,variant)]
                if not target:
                    continue
                run=sorted(target,key=lambda r:r["job"])[-1]
                refs=[r for r in previous if r["dataset"]==dataset and r["source_id"]==run["source_id"]
                      and r["condition"]=="full ICL" and r["hardware"]==run["hardware"] and r["questions"]==run["questions"]]
                if not refs:
                    continue
                ref=next((r for r in refs if r["job"]==run["job"]),sorted(refs,key=lambda r:r["job"])[0])
                write=writes.get(run["state"],{})
                if "seconds" not in write:
                    continue
                synthesis=synthesis_gpu_seconds(method,tuple(write.get("source_hashes",())))
                if synthesis is None:
                    continue
                upfront=synthesis+write["seconds"]*write.get("training_gpus",write.get("world_size",1))+run["setup_seconds"]
                saving=(ref["read_seconds"]-run["read_seconds"])/1000
                approx=max(1,math.ceil((upfront-ref["setup_seconds"])/saving)) if saving>0 else None
                measured = []
                for n in (1,10,100,1000):
                    after = checkpoints.get((run["job"],dataset,run["source_id"],variant,n))
                    before = checkpoints.get((ref["job"],dataset,run["source_id"],"full ICL",n))
                    if after and before and upfront+after["read_seconds"] <= before["setup_seconds"]+before["read_seconds"]:
                        measured.append(n)
                rows.append((dataset,method.upper(),variant,run["job"],ref["job"],f"{upfront:.1f} GPU-s",
                             f"{saving*1000:+.1f} ms",f"{approx:,}" if approx is not None else "None at measured rate",
                             f"{min(measured):,}" if measured else "None through 1,000"))
    table(lines,["Benchmark","Method","Condition","Memory job","Reference job","Upfront cost","Saving per read",
                 "Estimated break-even queries","First measured crossover"],rows)
    lines.append("The break-even estimate uses historical matched 1,000-call timings and includes per-source synthesis, "
                 "writing and setup. It assumes the measured per-query cost continues. The first measured crossover "
                 "uses the actual cumulative timings at 1, 10, 100 and 1,000 calls. GA values with the released "
                 "hypernetwork include the measured per-document adapter generation cost.")
    lines.append("End-to-end GA also incurs a shared hypernetwork training cost. The authors report about "
                 "20 hours on eight H100s for pretraining, or 160 H100 GPU-hours. They also report a separate "
                 "instruction-tuning stage without a runtime. If that pretraining is shared across D documents and an "
                 "H100 GPU-second costs ρ times an A100 GPU-second, add 576,000 × ρ / D to the per-document upfront "
                 "cost before dividing by the measured positive per-query saving. This gives a lower bound for "
                 "a from-scratch break-even because the tuning cost is unreported. "
                 "[GA Appendix B](https://arxiv.org/html/2411.05877#A2)")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-capability",action="store_true",required=True)
    parser.parse_args()
    capability_audit()
