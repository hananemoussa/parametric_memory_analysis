"""Native composition of independently written blocks; unchanged verified accumulation code."""
import argparse,json,time,os,gc
from pathlib import Path
import torch
from six_axis_common import *
from memory_study.core import MemoryHandle
from memory_study.evaluation.released_facts import continuation_score,choice_metrics,generation_metrics
p=argparse.ArgumentParser();p.add_argument('--method',choices=['ga','d2l'],required=True);p.add_argument('--group',type=int,required=True);a=p.parse_args();root=ROOT

group=rows(BASE/'composition_groups.jsonl')[a.group];sources={s['source_id']:s for s in rows(BASE/'sources.jsonl')};found={}
found,failures=composition_handles(group,a.method,sources)
if failures:
 group=valid_composition_prefix(group,a.method,failures,native=True)
 if group is None:raise SystemExit(0)
handles=[found[sid] for sid in group['blocks']]
for h in handles:
 h.verify();assert h.source_hash==SourceEpisode(**sources[h.source_id]).source_hash
run=digest([group,a.method,[h.artifact_hash for h in handles],file_hash(__file__),file_hash(ROOT/'scripts/six_axis_common.py')])[:20];out=ROOT/'results/six_axis/composition'/run;out.mkdir(parents=True,exist_ok=True)
if (out/'scores.jsonl').exists():raise SystemExit(0)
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

import sys
sys.path.insert(0,str(ROOT/'third_party/musique'))
from metrics.answer import AnswerMetric
results=[]
for count in group['counts']:
 start=time.perf_counter();weights,state=build(list(range(count)));reader,kw=activate(weights);torch.cuda.synchronize();construction_seconds=time.perf_counter()-start
 for q in group['questions']:
  source=sources[group['target']]
  for r in make_reads(tok,source,q,['P']):
   ids=torch.tensor([r['prompt_token_ids']],device=reader.device);x=dict(group=a.group,method=a.method,source_id=group['target'],family_id=source['family_id'],dataset=group['dataset'],kind=group['kind'],question_id=q['question_id'],question=q['question'],answers=q['answers'],probe=q.get('probe','released'),rule='native_fixed_blocks',blocks=count,variant=r['variant'],resource_status='ok',condition='P',construction_seconds=construction_seconds,native_components=[h.artifact_hash for h in handles[:count]],native_rule='GA pre-normalization statistics sum and native SVD' if a.method=='ga' else 'D2L official combine_lora concatenation with head bias once')
   try:
    torch.cuda.synchronize();t=time.perf_counter()
    if r['variant']=='multiple_choice':
     ll=[continuation_score(reader,ids,c,kw)['log_likelihood'] for c in r['continuation_token_ids']];x.update(candidate_log_likelihoods=ll,**choice_metrics(q['options'],q['target_idx'],ll))
    else:
     with torch.inference_mode():generated=reader.generate(inputs=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=256,pad_token_id=tok.eos_token_id,use_cache=True,**kw)
     raw=tok.decode(generated[0,ids.shape[1]:],skip_special_tokens=True);x['raw_output']=raw
     vals=[generation_metrics(raw,gold) for gold in q['answers']];x.update(exact_match=max(v['exact_match'] for v in vals),answer_f1=official_natural_f1(raw,q))
     if group['dataset']=='musique':
      metric=AnswerMetric();metric(raw,q['answers']);em,f1=metric.get_metric();x.update(exact_match=em,answer_f1=f1)
    torch.cuda.synchronize();x['seconds']=time.perf_counter()-t
   except Exception as e:x.update(resource_status='reader_error',exception=type(e).__name__+': '+str(e),raw_output='',exact_match=0.,answer_f1=0.);torch.cuda.empty_cache()
   results.append(x)
 del weights,state;gc.collect();torch.cuda.empty_cache()
freeze(out/'scores.jsonl',results)
write_json(ROOT/f'reports/six_axis/composition/native-{a.method}-{a.group:04d}.json',dict(status='ok' if all(x['resource_status']=='ok' for x in results) else 'completed_with_failures',run_id=run,group=a.group,method=a.method,rows=len(results),procedure='Native accumulation of independently encoded fixed blocks, separate from whole-source rebalancing'))
