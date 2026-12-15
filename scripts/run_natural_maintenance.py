"""Official fixed-block accumulation; explicitly separate from whole-source rebalancing."""
import argparse,json,time,os,traceback,gc
from pathlib import Path
import torch
from memory_study.core import *
from memory_study.writers.ga import weights_hash
from memory_study.evaluation.released_facts import continuation_score,choice_metrics
p=argparse.ArgumentParser();p.add_argument('--method',choices=['ga','d2l'],required=True);p.add_argument('--family',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1]
groups=list(map(json.loads,(root/'manifests/natural_axes/composition_groups.jsonl').read_text().splitlines()));group=next(g for g in groups if g['split']=='test' and g['index']==a.family)
family=group['target'];shards=json.loads((root/'manifests/natural_axes/source_shards.json').read_text());shard=shards[family]
handles=[]
for sid in group['blocks']+[group['replacement']]:
 report=json.loads((root/f'reports/natural_axes/{a.method}-{shards[sid]:03d}.json').read_text());entry=root/'results/natural_axes'/report['run_id']/f'write-{sid}.json';h=MemoryHandle(**json.loads(entry.read_text())['handle']);h.verify();handles.append(h)
run=digest({'scope':'natural_fixed_document_native_maintenance','method':a.method,'family':family,'memories':[h.artifact_hash for h in handles],'script_hash':file_hash(__file__),'ga_native_wrapper':file_hash(root/'src/memory_study/writers/ga_sequential.py'),'d2l_wrapper':file_hash(root/'src/memory_study/writers/d2l.py')})[:20];out=root/'results/natural_axes'/run;out.mkdir(parents=True,exist_ok=True);cache=root/'work/natural_axes/maintenance'/run;cache.mkdir(parents=True,exist_ok=True);status={'run_id':run,'family_id':family,'method':a.method,'status':'running','job_id':os.environ.get('SLURM_JOB_ID')};status_path=root/f'reports/natural_axes/maintenance/{a.method}-{a.family:03d}.json';write_json(status_path,status)
# Source-only sealed statistics/components are loaded before opening downstream probes.
records=[json.loads((Path(h.artifact_path).parent/'record.json').read_text()) for h in handles]
if a.method=='ga':
 from memory_study.readers.loading import load_plain,attach_ga
 from memory_study.writers.ga_sequential import replay_statistics
 base,tok,prep=load_plain(root);model=attach_ga(base,prep)
 native=[]
 for r in records:
  assert file_hash(r['statistics_path'])==r['statistics_hash'];native.append(torch.load(r['statistics_path'],map_location='cpu',weights_only=True))
 components=[n['statistics'] for n in native];rng=native[0]['rng']
 def prepare_online(indices,replace):
  previous=indices if replace else indices[:2] if len(indices)==4 else indices[:1] if len(indices)==2 else []
  combined={k:torch.zeros_like(v) for k,v in components[0].items()}
  for i in previous:
   for k in combined:combined[k].add_(components[i][k])
  return combined,len(previous)
 def build(indices,online=False,replace=False):
  if online:
   combined=prestate
   for i in indices[previous_count:]:
    for k in combined:combined[k].add_(components[i][k])
   if replace:
    for k in combined:combined[k].sub_(components[1][k]).add_(components[4][k])
  else:combined={k:torch.stack([components[i][k] for i in indices]).sum(0) for k in components[0]}
  return replay_statistics(model,combined,rng),combined
 def activate(weights):return model,{'fastlora_weights':{k:{n:t.to(model.device) for n,t in v.items()} for k,v in weights.items()}}
else:
 from memory_study.writers.d2l import load_d2l
 from ctx_to_lora.modeling.lora_merger import combine_lora
 from ctx_to_lora.modeling.lora_layer import apply_lora_to_layers
 model,tok,ctx_tok,gate=load_d2l(root);components=[];bias=None
 for h,r in zip(handles,records):
  weights=torch.load(h.artifact_path,map_location='cpu',weights_only=True);dynamic={};current={}
  for name,values in weights.items():
   dynamic[name]={};current[name]={}
   for key,t in values.items():
    n=(t.shape[2]-8)//8;dynamic[name][key]=t[0,:,:n*8,:].reshape(32,n,8,t.shape[-1]).permute(1,0,2,3).contiguous();current[name][key]=t[0,:,-8:,:]
  if bias is None:bias=current
  else:assert all(torch.equal(bias[m][k],current[m][k]) for m in bias for k in bias[m])
  components.append(dynamic)
 def build(indices,online=False,replace=False):
  # Retain a counted list of native chunk factors; replace exactly one block.
  active=list(indices)
  if replace:active[1]=4
  raw={m:{k:torch.cat([components[i][m][k] for i in active],0) for k in components[0][m]} for m in components[0]}
  count=next(iter(raw.values()))['A'].shape[0];return combine_lora(raw,torch.tensor([count],dtype=torch.int32),lora_bias=bias),raw
 def activate(weights):
  model.reset();model.patch_lora_forward();apply_lora_to_layers(model.base_model,model.hypernet.layer_indices,{k:{n:t.to(model.device) for n,t in v.items()} for k,v in weights.items()},torch.ones(1,dtype=torch.int32,device=model.device));return model.base_model,{}
path=root/'manifests/natural_axes/shards'/f'{shard:03d}'
qs={q['question_id']:q for q in map(json.loads,(path/'evaluation.jsonl').read_text().splitlines())};reads=[r for r in map(json.loads,(path/'reads.jsonl').read_text().splitlines()) if r['condition']=='P' and r['variant']=='multiple_choice' and r['source_id']==family]
rows=[];construction=[]
try:
 for label,indices,replace in [('append1',[0],False),('append2',[0,1],False),('append4',[0,1,2,3],False),('replace4',[0,1,2,3],True)]:
  target=[0,4,2,3] if replace else indices
  # Offline and online use the same fixed blocks and normalization RNG.
  for mode in ['offline','online']:
   dest=cache/(label+'-'+mode+'.json')
   if dest.exists():saved=json.loads(dest.read_text());rows.extend(saved['rows']);construction.append(saved['construction']);continue
   if a.method=='ga' and mode=='online':prestate,previous_count=prepare_online(indices,replace)
   start=time.perf_counter();weights,state=build(indices if mode=='online' else target,online=mode=='online',replace=replace and mode=='online');torch.cuda.synchronize();seconds=time.perf_counter()-start
   record={'transition':label,'mode':mode,'seconds':seconds,'weight_hash':weights_hash(weights),'component_indices':target,'memory_bytes':sum(t.numel()*t.element_size() for v in weights.values() for t in v.values()),'full_source_retokenization':False,'timing_excludes_cached_previous_state_restore':True,'component_creation_seconds':[records[i]['write_inference_seconds'] for i in target],'maintenance_new_write_seconds':records[4]['write_inference_seconds'] if replace else sum(records[i]['write_inference_seconds'] for i in (indices[2:] if label=='append4' else indices[1:])) if label!='append1' else records[0]['write_inference_seconds'],'procedure':'Official native accumulation of independently encoded fixed blocks; native whole-source recomputation is a separate condition'}
   reader,kw=activate(weights);selected={handles[i].source_id for i in target};batch=[]
   for r in reads:
    if r['source_id'] not in selected:continue
    q=qs[r['question_id']];row={'run_id':run,'method':a.method,'family_id':family,'source_id':r['source_id'],'question_id':r['question_id'],'paired_question_id':q['official_question_id'],'answer_type':q['answer_type'],'transition':label,'mode':mode,'resource_status':'ok','raw_output':''}
    try:
     ids=torch.tensor([r['prompt_token_ids']],device=reader.device)
     scores=[continuation_score(reader,ids,suffix,kw)['log_likelihood'] for suffix in r['continuation_token_ids']]
     row.update(candidate_log_likelihoods=scores);row.update(choice_metrics(q['options'],q['target_idx'],scores))
    except Exception as e:row.update(resource_status='reader_error',exception=str(e),acc=0.,acc_norm=0.)
    batch.append(row)
   write_json(dest,{'rows':batch,'construction':record},immutable=True);rows.extend(batch);construction.append(record);del weights,state;gc.collect();torch.cuda.empty_cache()
 (out/'maintenance_scores.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows));write_json(out/'maintenance_costs.json',construction,immutable=True);status.update(status='ok' if all(r['resource_status']=='ok' for r in rows) else 'completed_with_failures',rows=len(rows));write_json(status_path,status)
except Exception as e:status.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(status_path,status);raise
