"""Read already-validated natural probes and score coarse/fine outputs separately."""
import argparse
from collections import defaultdict

from .judge import Judge
from .report import observed
from .store import RUN, Records, digest, read_jsonl, seed_hash


def probe_inputs():
    probes = read_jsonl(RUN/"evaluator_only/detail_probes.jsonl")
    sources = {}
    for name in ("qasper","multifieldqa_en","fictionalqa"):
        folder=RUN/"manifests"/name/"writer/sources.jsonl"
        sources.update({r["source_id"]:r["text"] for r in read_jsonl(folder)})
    return probes,sources


def prompts(method):
    from .reader import Reader
    probes,sources=probe_inputs()
    worker=Reader(f"detail-{method}",ga=method=="ga")
    batches=defaultdict(list)
    for probe in probes:
        row=dict(benchmark="detail",question_id=probe["item_id"],source_id=probe["source_id"],limit=128,
                 question="Answer the question concisely and as specifically as you can.\n\n"+probe["question"])
        batches[probe["source_id"]].append((row,probe))
    for sid, records in batches.items():
        source=sources[sid]
        if method=="ga":
            active=worker.write(source,cached_only=True)
            if active is None:
                continue
        else:
            active=None
        jobs=[]
        for row,_ in records:
            if method=="base":
                jobs.extend([(row,"Base",None,False),(row,"ICL",source,False)])
            else:
                jobs.append((row,"GA",None,False))
        worker.read(jobs,active)
    chosen=defaultdict(list)
    for probe in probes:
        chosen[probe["category"]].append(probe)
    for group in chosen.values():
        for probe in sorted(group,key=lambda p:seed_hash("detail-rescue",p["item_id"]))[:4]:
            sid=probe["source_id"]
            row=next(r for r,p in batches[sid] if p["item_id"]==probe["item_id"])
            source=sources[sid]
            offsets=sorted({tuple(span) for span in probe["evidence_offsets"]})
            import unicodedata
            normalized=unicodedata.normalize("NFC",source)
            evidence="\n".join(normalized[start:end] for start,end in offsets)
            state=worker.write(source,cached_only=True) if method=="ga" else None
            if method=="base" or state:
                worker.read([(row,"Base+quotes" if method=="base" else "GA+quotes",evidence,False)],state)


def score():
    probes,sources=probe_inputs()
    index={p["item_id"]:p for p in probes}
    judgement=Judge()
    grades=Records(RUN/"evaluator_only/detail_grades.sqlite")
    for (dataset,qid,condition,mc),(prediction,_) in observed().items():
        if dataset!="detail" or mc or prediction["status"]!="COMPLETE":
            continue
        probe=index[qid]
        key=digest(dict(task="DETAIL_SCORE",prediction=prediction["key"],probe=probe,version=judgement.version))
        if grades.get(key):
            continue
        result=judgement.adjudicate("DETAIL_SCORE",dict(
            source=sources[probe["source_id"]],question=probe["question"],rules=probe,
            response=prediction["raw"]))
        grades.add(key,dict(result,question_id=qid,condition=condition,dataset=probe["dataset"],
                           category=probe["category"],prediction_key=prediction["key"]))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices=("base","ga","score"))
    argument=cli.parse_args().action
    if argument=="score":
        score()
    else:
        prompts(argument)
