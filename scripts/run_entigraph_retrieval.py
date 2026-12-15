"""Paired full-corpus R/H plus eligible full-context reads, unchanged native inference/scoring."""
import argparse,gzip,json,os,time,traceback
from pathlib import Path
from memory_study.core import digest,file_hash,write_json
from memory_study.evaluation.entigraph import RecordingModel,native_score

def main():
 from vllm import LLM
 from inference.llama import llama_forward
 p=argparse.ArgumentParser();p.add_argument('--role',required=True,choices=['entigraph_base','entigraph']);p.add_argument('--split',required=True,choices=['dev','test']);p.add_argument('--shard',type=int,default=0);a=p.parse_args();root=Path(__file__).resolve().parents[1]
 cfg=json.loads((root/'configs/entigraph_extensions.json').read_text());prep=json.loads((root/'reports/entigraph/extensions_preparation.json').read_text());assert prep['status']=='ok' and prep['config_sha256']==file_hash(root/'configs/entigraph_extensions.json')
 manifest=root/'manifests/entigraph_extensions'/(a.split+'_retrieval.jsonl.gz');assert file_hash(manifest)==prep['read_manifest_hashes'][a.split]
 qs={q['question_id']:q for q in map(json.loads,(root/'manifests/entigraph_evaluation.jsonl').read_text().splitlines())}
 selected=sorted([q for q in qs if qs[q]['split']==a.split],key=lambda q:digest(['entigraph-read-dev',q]))[:64] if a.split=='dev' else [q for q in qs if qs[q]['split']=='test' and int(digest(qs[q]['family_id'])[:8],16)%cfg['retrieval_shards']==a.shard]
 selected=set(selected)
 if a.split=='test':
  gate=json.loads((root/'reports/entigraph/extensions_dev_gate.json').read_text());assert gate['status']=='ok' and gate['config_sha256']==prep['config_sha256']
 with gzip.open(manifest,'rt') as f:reads=[r for r in map(json.loads,f) if r['question_id'] in selected]
 assets=json.loads((root/'reports/entigraph_artifact_preparation.json').read_text());code={str(f.relative_to(root)):file_hash(f) for f in [Path(__file__),root/'src/memory_study/evaluation/entigraph.py',root/'src/memory_study/evaluation/entigraph_extensions.py',root/'third_party/entigraph/inference/llama.py']}
 run=digest({'role':a.role,'split':a.split,'shard':a.shard,'config':cfg,'manifest':file_hash(manifest),'code':code,'revision':assets['models'][a.role]['revision']})[:20];out=root/'results/entigraph_extensions'/run;out.mkdir(parents=True,exist_ok=True);cache=root/'work/analysis_round1/entigraph_extensions/reads'/run;cache.mkdir(parents=True,exist_ok=True);status=root/'reports/entigraph'/f'retrieval-{a.split}-{a.role}-{a.shard:02d}.json'
 report={'status':'running','role':a.role,'split':a.split,'shard':a.shard,'run_id':run,'planned_reads':len(reads),'job_id':os.environ.get('SLURM_JOB_ID')};write_json(status,report)
 write_json(out/'run_manifest.json',{'role':a.role,'split':a.split,'shard':a.shard,'config':cfg,'code':code,'input_sha256':file_hash(manifest),'checkpoint':assets['models'][a.role],'source_index':prep,'dtype':'bfloat16','backend':'vLLM; unchanged official llama_forward and native parser','seed':20261113,'environment':file_hash(root/'environments/lift_runtime.lock')},immutable=True)
 try:
  model=LLM(model=assets['models'][a.role]['local_path'],tokenizer=assets['models']['entigraph_base']['local_path'],dtype='bfloat16',tensor_parallel_size=1,max_model_len=8192,gpu_memory_utilization=.85,max_num_seqs=32,seed=20261113,enable_prefix_caching=True,generation_config='vllm');proxy=RecordingModel(model);rows=[];start=time.perf_counter()
  for first in range(0,len(reads),32):
   batch=reads[first:first+32];path=cache/(digest([(r['question_id'],r['retriever'],r['budget']) for r in batch])+'.json')
   if path.exists():rows.extend(json.loads(path.read_text()));continue
   valid=[r for r in batch if r['status']=='scheduled'];t=time.perf_counter()
   output=llama_forward(None,[r['prompt'] for r in valid],model=proxy,max_length=cfg['max_new_tokens'],temperature=0.,n_samples=1,n_gpus=1) if valid else []
   elapsed=time.perf_counter()-t;answers=iter(zip(output,proxy.outputs if valid else []));records=[]
   for r in batch:
    row={k:v for k,v in r.items() if k!='prompt'};row.update(role=a.role,condition=('C_base' if a.role=='entigraph_base' else 'C_adapted') if r['retriever']=='full_source' else ('R' if a.role=='entigraph_base' else 'H'),batch_seconds=elapsed,batch_size=len(valid))
    if r['status']=='scheduled':
     accepted,raw=next(answers);assert len(raw.prompt_token_ids)==r['prompt_tokens']
     row.update(status='ok',**native_score(qs[r['question_id']],accepted,1),raw_outputs=[{'text':x.text,'stop_reason':x.stop_reason,'finish_reason':x.finish_reason,'token_ids':list(x.token_ids)} for x in raw.outputs],output_limit_samples=sum(x.finish_reason=='length' for x in raw.outputs))
    else:row.update(correct=None,valid=False,raw_outputs=[])
    records.append(row)
   write_json(path,records,immutable=True);rows.extend(records);report.update(completed_reads=len(rows));write_json(status,report)
  (out/'predictions.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows));report.update(status='ok',completed_reads=len(rows),wall_seconds=time.perf_counter()-start,predictions_sha256=file_hash(out/'predictions.jsonl'),length_limited=sum(r.get('output_limit_samples',0) for r in rows),unsupported=sum(r['status']=='unsupported' for r in rows));write_json(status,report)
 except Exception as e:report.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(status,report);raise
if __name__=='__main__':main()
