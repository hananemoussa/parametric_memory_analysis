"""Run preregistered source-sufficiency audits on frozen retriever text."""
import argparse

from .judge import Judge
from .report import manifest, observed, records
from .store import RUN, Records, digest, freeze, read_jsonl, seed_hash


def audit(dataset):
    truth,_=manifest()
    candidates=[q for b,q in truth if b==dataset]
    qids=sorted(candidates,key=lambda q:(seed_hash("retrieval-support",dataset,q),q))[:20]
    freeze(RUN/"evaluator_only"/f"retrieval_support_{dataset}_ids.jsonl",[dict(question_id=q) for q in qids])
    cache=RUN/"retrieval/cache.sqlite"
    if not cache.is_file():
        return
    retrieval=records(cache)
    reads=observed()
    sources={row["source_id"]:row["text"] for row in read_jsonl(RUN/"manifests"/dataset/"writer/sources.jsonl")}
    judge=Judge()
    output=Records(RUN/"evaluator_only/retrieval_support.sqlite")
    for qid in qids:
        row=truth[dataset,qid]
        texts={"full":sources[row["source_id"]]}
        for technique in ("BM25","E5"):
            reference=reads.get((dataset,qid,"Base+"+technique,dataset=="quality"))
            if reference:
                key=reference[1].get("retrieval_key")
                if key in retrieval:
                    texts[technique]=retrieval[key]["supplied"]
        for name,text in texts.items():
            key=digest(dict(dataset=dataset,qid=qid,source=text,condition=name,judge=judge.version))
            if output.get(key):
                continue
            values=dict(source=text,question=row["question"])
            if dataset=="quality":
                values["choices"]=row["options"]
            answer,first,_=judge.validated("DERIVE_ANSWER",values,0)
            label="unresolved"
            outcome=None
            if answer:
                outcome=judge.adjudicate("SOURCE_SUPPORT_AUDIT",dict(
                    values,reference=row["answers"],independent_answer=answer["answer"]))
                if outcome["status"]=="COMPLETE":
                    label="sufficient" if outcome["conservative"] else "insufficient"
            output.add(key,dict(dataset=dataset,question_id=qid,condition=name,label=label,
                                independent_call=first,verdict=outcome))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("dataset",choices=("multifieldqa_en","quality"))
    audit(parser.parse_args().dataset)
