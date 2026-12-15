"""Literal source-fact exposure in frozen synthetic corpora."""
import re
import unicodedata

from .export import parquet
from .store import RUN, digest, read_jsonl


def expose(read_records):
    sources = {}
    for cohort in ("controlled","c2","c3"):
        folder=RUN/"manifests"/cohort
        for row in read_jsonl(folder/"writer/sources.jsonl"):
            sources[row["source_hash"]]=row
    facts={}
    subject_re=re.compile(r"(?:Project|Component) ([A-Za-z]+)")
    object_re=re.compile(r"(?:station|vendor|component|in|at) ([A-Z][a-z]+)")
    date_re=re.compile(r"\d{4}-\d{2}-\d{2}")
    for key,row in sources.items():
        found=[]
        for i,line in enumerate(row["text"].splitlines()):
            subject=subject_re.search(line)
            if not subject:
                continue
            values=[*object_re.findall(line),*date_re.findall(line)]
            found.extend((i,subject[1],val) for val in values if val!=subject[1])
        facts[key]=found
    rows=[]
    for method in ("lift","entigraph"):
        database=RUN/"synthesis"/f"{method}.sqlite"
        if not database.is_file():
            continue
        for record in read_records(database).values():
            source_hash=record["source_hash"]
            if source_hash not in facts or record.get("status")!="COMPLETE":
                continue
            if method=="lift":
                passages=[pair["question"]+" "+pair["answer"] for sentence in record["sentences"] for pair in sentence["pairs"]]
            else:
                passages=[record["summary"],*[rel["raw"] for rel in record["relations"]]]
            normalized=[unicodedata.normalize("NFC",part).casefold() for part in passages]
            for index,subject,value in facts[source_hash]:
                def pattern(text):
                    return re.compile(r"(?<!\w)"+re.escape(text.casefold())+r"(?!\w)")
                a,b=pattern(subject),pattern(value)
                subject_hits=[bool(a.search(text)) for text in normalized]
                value_hits=[bool(b.search(text)) for text in normalized]
                rows.append(dict(fact_id=digest([source_hash,index,subject,value]),source_hash=source_hash,
                                 source_id=sources[source_hash]["source_id"],synthesis_key=record["key"],
                                 recipe_key=record["recipe"],method=method,subject=subject,value=value,
                                 subject_hits=sum(subject_hits),value_hits=sum(value_hits),
                                 cooccurrences=sum(a and b for a,b in zip(subject_hits,value_hits)),
                                 total_records=len(normalized)))
    if rows:
        parquet("synthesis_exposure.parquet",rows)
    return len(rows)
