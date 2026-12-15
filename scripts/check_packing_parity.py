import json,random,time
from pathlib import Path
from transformers import AutoTokenizer
from memory_study.core import write_json,file_hash
from memory_study.retrieval.bm25 import chunks,pack
from memory_study.retrieval.packing import pack_batched
root=Path(__file__).resolve().parents[1];prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);sources=list(map(json.loads,(root/'manifests/analysis_round1/sources.jsonl').read_text().splitlines()));checks=[]
for index in [0,64,128]:
 ids=tok.encode(sources[index]['text'],add_special_tokens=False);ranked=chunks(ids,tok,512,64);random.Random(42).shuffle(ranked)
 for budget in [17,512,1024,2048]:
  start=time.perf_counter();a=pack(ranked,ids,tok,budget);old=time.perf_counter()-start;start=time.perf_counter();b=pack_batched(ranked,ids,tok,budget);new=time.perf_counter()-start;assert a==b,(index,budget)
  checks.append({'source_id':sources[index]['source_id'],'budget':budget,'old_seconds':old,'batched_seconds':new,'evidence_and_spans_byte_equal':True})
write_json(root/'reports/packing_parity.json',{'checks':checks,'status':'ok','implementation_sha256':file_hash(root/'src/memory_study/retrieval/packing.py')});print('PASS',len(checks),'exact real-tokenizer packing checks')
