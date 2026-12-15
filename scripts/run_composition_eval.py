"""Development-selected effective-operator mergers; source-only exports precede probes."""
import argparse,json,time,os,traceback,gc
from pathlib import Path
import torch
from memory_study.core import *
from memory_study.composition.operators import export_native
from memory_study.composition.deployment import canonical_layout,GlobalTies,deploy
from memory_study.readers.loading import load_plain
from memory_study.evaluation.metrics import structured_score
p=argparse.ArgumentParser();p.add_argument('--method',required=True,choices=['ga','d2l','lift']);p.add_argument('--split',required=True,choices=['dev','test']);p.add_argument('--family',type=int,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];scope='composition_dev' if a.split=='dev' else 'variants';shard=a.family if a.split=='dev' else a.family//2
study=root/'manifests/analysis_round1'/scope/'shards'/f'{shard:03d}'
sources=[SourceEpisode(**json.loads(l)) for l in (study/'sources.jsonl').read_text().splitlines()]
family_prefix=f'composition-dev-{a.family:02d}' if a.split=='dev' else f'round1-synthetic-{a.family:03d}'
blocks=[next(s for s in sources if s.source_id==family_prefix+f'--block{i}') for i in range(4)]
assert all(s.split==a.split for s in blocks)
report_dir=root/'reports/analysis_round1/composition'/a.split/a.method;report_dir.mkdir(parents=True,exist_ok=True)
source_run=json.loads((root/'reports/analysis_round1'/scope/f'{a.method}-{shard:03d}.json').read_text())
handles=[]
for s in blocks:
 path=root/'artifacts/lift_handles'/f'{s.source_id}.json' if a.method=='lift' else root/'results/analysis_round1'/source_run['run_id']/f'write-{s.source_id}.json'
 h=MemoryHandle(**json.loads(path.read_text())['handle']);assert h.source_hash==s.source_hash;h.verify();handles.append(h)
# No evaluation files opened until every memory is verified and canonically exported.
exports=[export_native(h,a.method) for h in handles];updates=[e[0] for e in exports];statics=[e[1] for e in exports]
code={str(f.relative_to(root)):file_hash(f) for f in [Path(__file__),*sorted((root/'src/memory_study/composition').glob('*.py'))]}
selection_path=root/'reports/analysis_round1/composition'/f'selection-{a.method}.json'
selection=None if a.split=='dev' else json.loads(selection_path.read_text())
run=digest({'scope':'effective_operator_composition','split':a.split,'method':a.method,'family':a.family,'memories':[h.artifact_hash for h in handles],'selection':selection,'code':code})[:20]
out=root/'results/analysis_round1'/run;out.mkdir(parents=True,exist_ok=True)
cache=root/'work/analysis_round1/composition'/run;cache.mkdir(parents=True,exist_ok=True)
report={'run_id':run,'status':'running','family_id':blocks[0].family_id,'split':a.split,'method':a.method,'job_id':os.environ.get('SLURM_JOB_ID')}
write_json(out/'run_manifest.json',{k:v for k,v in report.items() if k not in ['job_id','status']}|{'code':code,'exports':[e[2] for e in exports],'selection':selection,'definition':'FP32 effective-operator merge with official PEFT read port; native reads and singleton port control reported separately'},immutable=True)
qs=[json.loads(l) for l in (study/'evaluation.jsonl').read_text().splitlines()]
reads=[json.loads(l) for l in (study/'reads.jsonl').read_text().splitlines()]
questions={q['question_id']:q for q in qs}
block_reads=[[r for r in reads if r['source_id']==s.source_id and r['condition']=='P' and r['variant']=='generation'] for s in blocks]
configs=[]
if a.split=='dev':
 for rule in ['sum','mean','svd_sum','ties']:
  for strength in [.25,.5,1.,2.]:
   for density in ([.2,.5,1.] if rule=='ties' else [None]):configs.append({'rule':rule,'strength':strength,'density':density,'rank':128,'blocks':4})
else:
 # Singletons use the same deployment port and native capacity for the retention contrast.
 for i in range(4):configs.append({'rule':'singleton','strength':1.,'density':None,'rank':None,'blocks':1,'block_index':i})
 for rule in ['sum','mean','svd_sum','ties']:
  chosen=selection['selected'][rule]
  for count in [1,2,4]:
   for rank in [None,8,32,128]:configs.append({'rule':rule,'strength':chosen['strength'],'density':chosen['density'],'rank':rank,'blocks':count})
# Group TIES by block count and density; share its expensive canonical construction.
configs.sort(key=lambda c:(c['rule']=='ties',c['blocks'],c['density'] or 0,c['rule'],c['strength'],c['rank'] or 99999))
rows=[];ties=None;ties_key=None;base=None
try:
 base,tok,_=load_plain(root);layout,_=canonical_layout(base)
 for cfg in configs:
  key=digest(cfg);dest=cache/(key+'.json')
  if dest.exists():rows.extend(json.loads(dest.read_text()));continue
  indices=[cfg['block_index']] if cfg['rule']=='singleton' else list(range(cfg['blocks']))
  uu=[updates[i] for i in indices];ss=[statics[i] for i in indices];selected_reads=[r for i in indices for r in block_reads[i]]
  if cfg['rule']=='ties':
   tk=(cfg['blocks'],cfg['density'])
   if ties_key!=tk:
    if ties:ties.close()
    ties=GlobalTies(root,uu,layout,cfg['density'],cache/'dense_workspace');ties_key=tk
  model=None;batch=[];t=time.perf_counter()
  try:
   model,meta=deploy(base,uu,ss,'sum' if cfg['rule']=='singleton' else cfg['rule'],cfg['strength'],cfg['rank'],ties)
   for r in selected_reads:
    q=questions[r['question_id']];row={'run_id':run,'method':a.method,'family_id':r['family_id'],'source_id':r['source_id'],'question_id':r['question_id'],'answer_type':q['answer_type'],'config':cfg,'resource_status':'ok','raw_output':'','deployment':meta,'ties_provenance':ties.provenance if cfg['rule']=='ties' else None}
    try:
     ids=torch.tensor([r['prompt_token_ids']],device=model.device);torch.cuda.synchronize();start=time.perf_counter()
     with torch.inference_mode():gen=model.generate(inputs=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=r['request']['max_new_tokens'],pad_token_id=tok.eos_token_id)
     torch.cuda.synchronize();row.update(raw_output=tok.decode(gen[0,ids.shape[1]:],skip_special_tokens=True),seconds=time.perf_counter()-start,prompt_hash=digest(r['prompt_token_ids']))
     row.update(structured_score(row['raw_output'],q['gold'],q['answer_type']))
    except Exception as e:row.update(resource_status='oom' if 'out of memory' in str(e).lower() else 'reader_error',exception=str(e),exact_match=0)
    batch.append(row)
  except Exception as e:
   batch=[{'run_id':run,'method':a.method,'family_id':r['family_id'],'source_id':r['source_id'],'question_id':r['question_id'],'answer_type':questions[r['question_id']]['answer_type'],'config':cfg,'resource_status':'merger_error','exception':str(e),'traceback':traceback.format_exc(),'exact_match':0} for r in selected_reads]
   # PEFT attachment/construction failures may leave partially replaced modules.
   raise
  finally:
   if model is not None:base=model.unload();del model
   gc.collect();torch.cuda.empty_cache()
  write_json(dest,batch,immutable=True);rows.extend(batch)
  report.update(completed_configs=len({digest(r['config']) for r in rows}),planned_configs=len(configs),processed_rows=len(rows));write_json(report_dir/f'{a.family:03d}.json',report)
 (out/'composition_scores.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
 report.update(status='ok' if all(r['resource_status']=='ok' for r in rows) else 'completed_with_failures',processed_rows=len(rows));write_json(report_dir/f'{a.family:03d}.json',report)
except Exception as e:
 report.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(report_dir/f'{a.family:03d}.json',report);raise
finally:
 if ties:ties.close()
