"""Paired isolated HF deployment costs; no historical EntiGraph training-cost claims."""
import argparse,ast,copy,gc,gzip,json,time,os
from pathlib import Path
import numpy as np,torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from memory_study.core import digest,file_hash,write_json
from memory_study.evaluation.entigraph import prompt_for
p=argparse.ArgumentParser();p.add_argument('--role',required=True,choices=['entigraph_base','entigraph']);a=p.parse_args();root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'configs/entigraph_extensions.json').read_text());assets=json.loads((root/'reports/entigraph_artifact_preparation.json').read_text());torch.manual_seed(42)
# Reuse the exact local timing implementation already used for Panel A.
timing_path=root/'scripts/profile_read_cost.py';tree=ast.parse(timing_path.read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['kv_bytes','run']];assert len(functions)==2;exec(compile(ast.Module(body=functions,type_ignores=[]),str(timing_path),'exec'))
qs={q['question_id']:q for q in map(json.loads,(root/'manifests/entigraph_evaluation.jsonl').read_text().splitlines()) if q['split']=='dev'}
with gzip.open(root/'manifests/entigraph_extensions/dev_retrieval.jsonl.gz','rt') as f:reads=list(map(json.loads,f))
eligible={r['question_id'] for r in reads if r['retriever']=='full_source' and r['status']=='scheduled'};qid=sorted(eligible,key=lambda q:digest(['cost',q]))[0]
chosen=[r for r in reads if r['question_id']==qid and (r['retriever']=='full_source' or r['budget']==1024)]
workloads=[{'condition':'closed_book','prompt':prompt_for(qs[qid])}]+[{'condition':r['retriever'],'prompt':r['prompt']} for r in chosen]
start=time.perf_counter();tok=AutoTokenizer.from_pretrained(assets['models']['entigraph_base']['local_path'],local_files_only=True);reader=AutoModelForCausalLM.from_pretrained(assets['models'][a.role]['local_path'],torch_dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).cuda().eval();reader.requires_grad_(False);torch.cuda.synchronize();load_seconds=time.perf_counter()-start;resident=torch.cuda.memory_allocated();records=[];checks=[]
for w in workloads:
 for batch in [1,4]:
  prompt=w['prompt'];ids=torch.tensor([tok.encode(prompt)],device='cuda').repeat(batch,1);reference=None
  for cached in ([False] if w['condition']=='closed_book' else [False,True]):
   prefix=None;prefix_len=0;setup=0.;bytes_=0
   if cached:
    boundary=prompt.rindex('### Question');enc=tok(prompt,return_offsets_mapping=True);assert enc.input_ids==ids[0].tolist();prefix_len=sum(1 for start,end in enc.offset_mapping if end<=boundary);assert 0<prefix_len<ids.shape[1]
    start=time.perf_counter()
    with torch.inference_mode():prefix=reader(input_ids=ids[:,:prefix_len],use_cache=True).past_key_values
    torch.cuda.synchronize();setup=time.perf_counter()-start;bytes_=kv_bytes(prefix)
   for repeat in range(35):
    result,logits=run(ids,{},prefix,prefix_len)
    if repeat==0:
     if not cached:reference=(result['generated_token_ids'],logits)
     else:checks.append({'condition':w['condition'],'batch':batch,'generated_tokens_equal':result['generated_token_ids']==reference[0],'initial_logit_max_abs':float((logits-reference[1]).abs().max())})
    records.append(result|{'condition':w['condition'],'batch_size':batch,'prefix_cache':cached,'prefix_tokens':prefix_len,'prefix_cache_bytes':bytes_,'prefix_setup_seconds':setup,'repeat':repeat,'warmup':repeat<5,'prompt_tokens':ids.shape[1]})
   del prefix;gc.collect();torch.cuda.empty_cache()
summary=[]
for key in sorted({(r['condition'],r['batch_size'],r['prefix_cache']) for r in records}):
 rows=[r for r in records if (r['condition'],r['batch_size'],r['prefix_cache'])==key and not r['warmup']];median=float(np.median([r['seconds'] for r in rows]));summary.append({'condition':key[0],'batch_size':key[1],'prefix_cache':key[2],'median_seconds':median,'p95_seconds':float(np.quantile([r['seconds'] for r in rows],.95)),'median_prefill_seconds':float(np.median([r['prefill_seconds'] for r in rows])),'median_decode_seconds':float(np.median([r['decode_seconds'] for r in rows])),'output_tokens_per_second':key[1]*64/median,'amortized_seconds_per_query':{str(q):(rows[0]['prefix_setup_seconds']+q*median/key[1])/q for q in [1,10,100,1000]}})
checkpoint=Path(assets['models'][a.role]['local_path']);report={'status':'ok','role':a.role,'panel':'B','question_id':qid,'source':'fixed development workload, no test-output selection','runtime':'Transformers BF16 SDPA, explicit alternative deployment to native vLLM scientific scoring','model_load_seconds':load_seconds,'load_definition':'new process, OS/disk cache uncontrolled','resident_after_load_bytes':resident,'checkpoint_serialized_weight_bytes':sum(f.stat().st_size for f in checkpoint.glob('*.safetensors')),'loaded_parameter_bytes':sum(p.numel()*p.element_size() for p in reader.parameters()),'source_corpus_utf8_bytes':sum(len(s['text'].encode()) for s in {s['text_sha256']:s for s in map(json.loads,(root/'manifests/entigraph_sources.jsonl').read_text().splitlines())}.values()),'index_costs':'reports/entigraph/extensions_preparation.json','hardware':torch.cuda.get_device_name(),'decode_workload':'64 forced greedy steps, ignoring EOS; accuracy-generation timing stays separate','kv_cache_validation':checks,'measurements':records,'summary':summary,'historical_writing_cost_measured':False,'checkpoint':assets['models'][a.role],'script_sha256':file_hash(Path(__file__)),'shared_timing_sha256':file_hash(timing_path),'environment':file_hash(root/'environments/ga.lock')};write_json(root/'reports/entigraph'/f'cost-{a.role}.json',report);print('Cost complete',a.role,len(records))
