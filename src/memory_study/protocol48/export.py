"""Publish analysis artifacts from completed, checksummed evidence."""
import csv
import io
import json
from collections import defaultdict

from .store import ROOT, RUN, atomic, canonical, digest


def parquet(name, rows):
    import pyarrow as pa
    import pyarrow.parquet as pq
    output = io.BytesIO()
    table = pa.Table.from_pylist(rows)
    pq.write_table(table, output, compression="zstd")
    atomic(RUN / name, output.getvalue())


def data_exports(available, truth, writes, scores):
    metrics = defaultdict(list)
    for (benchmark, question, condition, mc), (raw, link) in sorted(available.items()):
        row = truth.get((benchmark, question))
        if row is None:
            continue
        parsed = scores(benchmark, row, raw, mc, condition) if raw["status"] == "COMPLETE" else {}
        method = {"GA": "ga", "Base": "base", "ICL": "base", "LIFT": "lift", "EntiGraph": "entigraph"}
        identity = next((value for prefix, value in method.items() if condition.startswith(prefix)), "base")
        metrics[benchmark].append(dict(
            dataset=benchmark, question_id=question, source_id=link["source_id"], prediction_key=raw["key"],
            method=identity, condition=condition, state_hash=link["state"], prompt_hash=raw.get("prompt_hash"),
            completion_ids=raw.get("completion_ids"), raw_completion=raw.get("raw"), scores=canonical(parsed),
            status=raw["status"], world=row.get("world"), episode=row.get("episode"),
            order=row.get("direction"), variant=row.get("variant"), mc=mc,
            stop=raw.get("stop"), prompt_length=raw.get("prompt_length"), inference_seconds=raw.get("seconds"),
        ))
    for benchmark, records in metrics.items():
        parquet(f"predictions_{benchmark}.parquet", records)
    parquet("writes.parquet", [
        dict(state_hash=r["key"], method=r["method"], source_hash=r.get("source_hash"), parent=r.get("parent"),
             seconds=r.get("seconds"), disk_bytes=r.get("disk_bytes"), payload=canonical(r))
        for r in {w["key"]: w for w in writes}.values()
    ])


PALETTE = {"GA": ("#1f77b4", "o"), "LIFT": ("#ff7f0e", "s"), "EntiGraph": ("#2ca02c", "^"),
           "Base": ("#777777", "D"), "ICL": ("#222222", "x")}


def plot_results(records):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    root = ROOT / "results"
    for name in ("F02", "F03", "F05"):
        rows = records[{"F02": "F02", "F03": "T06", "F05": "T09"}[name]]
        grouped = defaultdict(list)
        modes = ("free:wording0", "MC:wording0") if name == "F02" else ("free", "MC")
        wording = "canonical wording" if name == "F02" else "both wordings"
        for r in rows:
            condition = r.get("condition", "")
            values = condition.rsplit("@", 1)
            if len(values) != 2 or not values[1].isdigit() or r.get("subgroup") not in modes:
                continue
            if r.get("metric") not in ("EM","accuracy"):
                continue
            if name == "F03" and int(values[1]) not in (8,16,32,64,128):
                continue
            composition_arms = ("GA-mean", "GA-sum", "GA-TIES", "GA-current", "GA-frozen", "ICL",
                                "LIFT-mean", "LIFT-sum", "LIFT-TIES", "LIFT-pooled", "LIFT-sequential",
                                "EntiGraph-mean", "EntiGraph-sum", "EntiGraph-TIES", "EntiGraph-pooled",
                                "EntiGraph-sequential")
            if name == "F03" and values[0] not in composition_arms:
                continue
            grouped[r["subgroup"], values[0]].append((int(values[1]), float(r["value"])))
        if not grouped:
            continue
        fig, axes = plt.subplots(1, 2, figsize=(9, 4.3), sharey=True)
        for axis, group, label in zip(axes, modes, ("Exact match", "Multiple-choice accuracy")):
            for (mode, method), points in sorted(grouped.items()):
                if mode != group:
                    continue
                family = method.split("-", 1)[0]
                color, marker = PALETTE.get(family, ("#555555","o"))
                variant = method.partition("-")[2]
                markers = {"TIES": "^", "mean": "v", "sum": "P", "current": "o",
                           "frozen": "x", "pooled": "D", "sequential": "s"}
                marker = markers.get(variant, marker)
                x, y = zip(*sorted(points))
                if name == "F03":
                    x = [value // 8 for value in x]
                axis.plot(x, [100*v for v in y], marker=marker, color=color, linestyle="none", label=method)
            axis.set_title(label)
            axis.set_xlabel({"F02":"Facts written", "F03":"Blocks composed", "F05":"Facts seen after arrival"}[name])
            axis.set_ylim(-2, 102)
            axis.grid(axis="y", alpha=.2)
        axes[0].set_ylabel("Correct (%)")
        handles, labels = axes[1].get_legend_handles_labels()
        if handles:
            columns = min(4, len(labels))
            fig.legend(handles, labels, loc="lower center", ncols=columns, frameon=False)
            legend_rows = (len(labels) + columns - 1) // columns
            fig.tight_layout(rect=(0, .04 + .046 * legend_rows, 1, .93))
        else:
            fig.tight_layout(rect=(0, 0, 1, .93))
        title = {"F02": "Operational capacity", "F03": "Delta composition", "F05": "Stream recurrence"}[name]
        fig.suptitle(f"{title} ({wording}) | Partial coverage")
        for suffix in ("pdf", "png", "svg"):
            output = io.BytesIO()
            fig.savefig(output, format=suffix, dpi=180, bbox_inches="tight")
            atomic(root / f"figure_{name}.{suffix}", output.getvalue())
        plt.close(fig)


    utility = [row for row in records["T11"] if row.get("metric") in ("F1","accuracy")
               and row.get("subgroup") in ("free","MC") and row.get("denominator")]
    if utility:
        labels = sorted({row["dataset"] for row in utility})
        fig, axes = plt.subplots(1,len(labels),figsize=(5*len(labels),4.5),squeeze=False)
        for axis,dataset in zip(axes[0],labels):
            data = [(row["condition"],100*float(row["value"])) for row in utility if row["dataset"]==dataset]
            data.sort()
            for i,(condition,value) in enumerate(data):
                color = PALETTE.get(condition.split("+")[0],("#555555","o"))[0]
                axis.bar(i,value,color=color)
            axis.set_xticks(range(len(data)),[name for name,_ in data],rotation=35,ha="right")
            axis.set_ylabel("Strict accuracy (%)" if dataset=="quality" else "LongBench F1 (%)")
            axis.set_title(dataset)
            axis.set_ylim(0,100)
        fig.suptitle("Known-source retrieval at 1,024 tokens | Partial coverage")
        fig.tight_layout()
        for suffix in ("pdf","png","svg"):
            output=io.BytesIO()
            fig.savefig(output,format=suffix,dpi=180,bbox_inches="tight")
            atomic(root/f"figure_F07.{suffix}",output.getvalue())
        plt.close(fig)


def jobs_status():
    import subprocess
    listed = RUN / "jobs.csv"
    if not listed.is_file():
        return []
    with listed.open() as handle:
        jobs = [{"job_id": r[0].split(";")[0], "method": r[1], "cohort": r[2]} for r in csv.reader(handle)]
    if not jobs:
        return jobs
    try:
        cmd = ["sacct", "-X", "-n", "-P", "-j", ",".join(j["job_id"] for j in jobs),
               "-o", "JobIDRaw,State,ExitCode,ElapsedRaw,AllocTRES"]
        output = subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=10).stdout
        status = {line.split("|", 1)[0]: line.split("|")[1:5] for line in output.splitlines() if "|" in line}
    except (OSError, subprocess.SubprocessError):
        status = {}
    for job in jobs:
        values = status.get(job["job_id"], ["UNKNOWN", "", "", ""])
        job.update(zip(("state","exit_code","elapsed_seconds","allocation"), values))
    return jobs
