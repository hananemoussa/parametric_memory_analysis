"""Paired fixed-checkpoint PanelB; official inference and scoring, no training."""
import argparse,json,os,time,traceback,importlib.metadata
from pathlib import Path
from memory_study.core import digest,file_hash,write_json
from memory_study.evaluation.entigraph import prompt_for,native_score,RecordingModel
from inference.llama import llama_forward
from vllm import LLM
def main():
    p=argparse.ArgumentParser();p.add_argument('--role',choices=['entigraph_base','entigraph'],required=True);p.add_argument('--phase',choices=['dev','native_dev','test'],required=True);p.add_argument('--shard',type=int,default=0);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'configs/entigraph_eval.json').read_text());assets=json.loads((root/'reports/entigraph_artifact_preparation.json').read_text());mapping=json.loads((root/'reports/entigraph_mapping.json').read_text())
    assert file_hash(root/'manifests/entigraph_evaluation.jsonl')==mapping['evaluation_manifest_hash']
    assert file_hash(root/'manifests/entigraph_sources.jsonl')==mapping['source_manifest_hash']
    allq=list(map(json.loads,(root/'manifests/entigraph_evaluation.jsonl').read_text().splitlines()));questions=[q for q in allq if q['split']==('test' if a.phase=='test' else 'dev')]
    if a.phase=='native_dev':
     ids=set(cfg['native_dev_question_ids']);questions=[q for q in questions if q['question_id'] in ids];assert len(questions)==64
    if a.phase=='test':
     gate=json.loads((root/'reports/entigraph/dev_gate.json').read_text());assert gate['status']=='ok' and gate['config_sha256']==file_hash(root/'configs/entigraph_eval.json')
     sources=[s for s in map(json.loads,(root/'manifests/entigraph_sources.jsonl').read_text().splitlines()) if s['split']=='test'];chosen={s['source_id'] for i,s in enumerate(sources) if i%cfg['test_shards']==a.shard};questions=[q for q in questions if q['source_id'] in chosen]
    variants=['original','option_rotation'] if a.phase=='test' else ['original'];native=a.phase=='native_dev';samples=8 if native else 1;temperature=.1 if native else 0.;max_tokens=cfg.get('native_max_new_tokens',300) if native else cfg['max_new_tokens']
    # Global order fixes approximately equal target answer positions without selecting on outputs.
    position={q['question_id']:i%4 for i,q in enumerate(allq)}
    reads=[]
    for q in questions:
     for variant in variants:
      rotation=(ord(q['gold'])-65-position[q['question_id']])%4 if variant=='option_rotation' else 0
      reads.append((q,variant,rotation,prompt_for(q,rotation)))
    code={str(f.relative_to(root)):file_hash(f) for f in [Path(__file__),root/'src/memory_study/evaluation/entigraph.py',root/'third_party/entigraph/inference/llama.py',root/'third_party/entigraph/tasks/quality.py',root/'third_party/entigraph/utils/prompt_utils.py']}
    run=digest({'role':a.role,'phase':a.phase,'shard':a.shard,'code':code,'config':cfg,'mapping':mapping['evaluation_manifest_hash'],'revision':assets['models'][a.role]['revision']})[:20]
    out=root/'results/entigraph'/run;out.mkdir(parents=True,exist_ok=True);cache=root/'work/analysis_round1/entigraph'/run;cache.mkdir(parents=True,exist_ok=True);status=root/'reports/entigraph'/f'{a.phase}-{a.role}-{a.shard:02d}.json'
    report={'status':'running','run_id':run,'phase':a.phase,'role':a.role,'shard':a.shard,'questions':len(questions),'reads':len(reads),'job_id':os.environ.get('SLURM_JOB_ID'),'config_sha256':file_hash(root/'configs/entigraph_eval.json')};write_json(status,report)
    manifest={**report,'code':code,'checkpoint':assets['models'][a.role],'tokenizer':assets['models']['entigraph_base']['local_path'],'temperature':temperature,'samples':samples,'max_new_tokens':max_tokens,'dtype':'bfloat16','seed':20261113,'vllm_version':importlib.metadata.version('vllm'),'environment_lock_sha256':file_hash(root/'environments/lift_runtime.lock'),'engine_settings':{'max_model_len':8192,'gpu_memory_utilization':.85,'max_num_seqs':64,'enable_prefix_caching':True,'generation_config':'vllm'},'prompt_scope':'Official metadata-only closed-book; no article body','local_changes':['Pinned local checkpoint/tokenizer paths,one GPU,BF16,seed,bounded batches','Preserve all raw samples omitted by native return; unconditional invalid-as-wrong metric','Deterministic counterbalanced option rotation for transfer'],'unsupported':['source_edits','new_source_writes','mergers','per_document_write_cost']}
    # Operational job id can differ after preemption, so do not include it in the immutable scientific manifest.
    manifest.pop('job_id');manifest.pop('status');write_json(out/'run_manifest.json',manifest,immutable=True)
    start=time.perf_counter()
    try:
     model=LLM(model=assets['models'][a.role]['local_path'],tokenizer=assets['models']['entigraph_base']['local_path'],dtype='bfloat16',tensor_parallel_size=1,max_model_len=8192,gpu_memory_utilization=.85,max_num_seqs=64,seed=20261113,enable_prefix_caching=True,generation_config='vllm')
     tokenizer=model.get_tokenizer();proxy=RecordingModel(model);rows=[]
     for q,v,rotation,prompt in reads:
      assert len(tokenizer.encode(prompt))+max_tokens<=8192,'Never truncate a question prompt'
     for first in range(0,len(reads),32):
      batch=reads[first:first+32];key=digest([(q['question_id'],v) for q,v,_,_ in batch]);path=cache/(key+'.json')
      if path.exists():rows.extend(json.loads(path.read_text()));continue
      t=time.perf_counter();outputs=llama_forward(prefix_or_prefixes=None,prompts=[r[3] for r in batch],model=proxy,max_length=max_tokens,temperature=temperature,n_samples=samples,n_gpus=1);elapsed=time.perf_counter()-t
      assert len(outputs)==len(proxy.outputs)==len(batch);scored=[]
      for (q,variant,rotation,prompt),accepted,raw in zip(batch,outputs,proxy.outputs):
       assert len(raw.outputs)==samples
       record={'question_id':q['question_id'],'source_id':q['source_id'],'family_id':q['family_id'],'hard':q['hard'],'variant':variant,'rotation':rotation,'prompt_sha256':digest(prompt),'prompt_tokens':len(raw.prompt_token_ids),'raw_outputs':[{'text':x.text,'stop_reason':x.stop_reason,'finish_reason':x.finish_reason,'token_ids':list(x.token_ids)} for x in raw.outputs],'batch_seconds':elapsed,'batch_size':len(batch),**native_score(q,accepted,samples,rotation)}
       record['output_limit_samples']=sum(x.finish_reason=='length' for x in raw.outputs);scored.append(record)
      write_json(path,scored,immutable=True);rows.extend(scored);report['completed_reads']=len(rows);write_json(status,report)
     text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows);(out/'predictions.jsonl').write_text(text)
     summaries=[]
     for variant in variants:
      subset=[r for r in rows if r['variant']==variant];valid=sum(r['valid'] for r in subset);correct=sum(r['correct'] for r in subset)
      summaries.append({'variant':variant,'questions':len(subset),'correct':correct,'valid':valid,'accuracy_all_questions':correct/len(subset),'native_accuracy_attempted':correct/valid if valid else None,'invalid_rate':1-valid/len(subset),'output_limit_rate':sum(r['output_limit_samples'] for r in subset)/(len(subset)*samples)})
     report.update(status='ok',completed_reads=len(rows),wall_seconds=time.perf_counter()-start,summaries=summaries,predictions_sha256=file_hash(out/'predictions.jsonl'));write_json(out/'summary.json',report);write_json(status,report)
    except Exception as e:
     report.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(status,report);raise

if __name__=='__main__':
    main()
