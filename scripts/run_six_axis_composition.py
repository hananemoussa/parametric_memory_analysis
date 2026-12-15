"""Fixed-rule source-memory composition using pinned PEFT and authors' TIES implementation."""
import argparse,os,json,time,gc
import torch
from six_axis_common import *
from memory_study.core import MemoryHandle
from memory_study.composition.operators import export_native
from memory_study.composition.deployment import canonical_layout,GlobalTies,deploy
from memory_study.readers.loading import load_plain
from memory_study.evaluation.released_facts import continuation_score,choice_metrics,generation_metrics
import sys
sys.path.insert(0,str(ROOT/'third_party/musique'))
from metrics.answer import AnswerMetric
p=argparse.ArgumentParser();p.add_argument('--method',required=True);p.add_argument('--group',type=int,required=True);a=p.parse_args()
g=rows(BASE/'composition_groups.jsonl')[a.group];sources={s['source_id']:s for s in rows(BASE/'sources.jsonl')}
handles,failures=composition_handles(g,a.method,sources)
if failures:
 g=valid_composition_prefix(g,a.method,failures,native=False)
 if g is None:raise SystemExit(0)
for sid in g['blocks']:
 h=handles[sid];h.verify();from memory_study.core import SourceEpisode
 assert h.source_hash==SourceEpisode(**sources[sid]).source_hash
exports=[export_native(handles[sid],a.method) for sid in g['blocks']];updates=[x[0] for x in exports];static=[x[1] for x in exports]
run=digest([g,a.method,[handles[sid].artifact_hash for sid in g['blocks']],file_hash(__file__),file_hash(ROOT/'scripts/six_axis_common.py'),{str(p):file_hash(p) for p in (ROOT/'src/memory_study/composition').glob('*.py')}])[:20];out=ROOT/'results/six_axis/composition'/run;out.mkdir(parents=True,exist_ok=True)
status=ROOT/f'reports/six_axis/composition/{a.method}-{a.group:04d}.json';write_json(status,dict(status='running',run_id=run,group=a.group,method=a.method,job_id=os.environ.get('SLURM_JOB_ID')))
base,tok,_=load_plain(ROOT);layout,_=canonical_layout(base);results=[]
for count in g['counts']:
 for rule in ['singleton','sum_concat','mean','sum_rank128','mean_rank128','ties_rank128']:
  if rule=='singleton' and count!=g['counts'][0]:continue
  indices=[0] if rule=='singleton' else list(range(count));uu=[updates[i] for i in indices];st=[static[i] for i in indices]
  key=f'{count}-{rule}';dest=out/(key+'.json')
  if dest.exists():results.extend(json.loads(dest.read_text()));continue
  tie=None;model=None;batch=[]
  try:
   if rule=='ties_rank128':tie=GlobalTies(ROOT,uu,layout,.2,ROOT/'work/six_axis/composition'/run/key)
   effective='sum' if rule in ['singleton','sum_concat','sum_rank128'] else 'mean' if rule in ['mean','mean_rank128'] else 'ties'
   model,meta=deploy(base,uu,st,effective,1.,128 if rule.endswith('rank128') else None,tie)
   for q in g['questions']:
    s=sources[g['target']];q=q|dict(source_id=s['source_id']);rr=make_reads(tok,s,q,['P'])
    for r in rr:
     t=time.perf_counter();ids=torch.tensor([r['prompt_token_ids']],device=model.device)
     x=dict(group=a.group,method=a.method,source_id=g['target'],family_id=s['family_id'],dataset=g['dataset'],kind=g['kind'],question_id=q['question_id'],question=q['question'],answers=q['answers'],probe=q.get('probe','released'),rule=rule,blocks=count,variant=r['variant'],deployment=meta,memory_hashes=[handles[g['blocks'][i]].artifact_hash for i in indices],resource_status='ok',condition='P')
     try:
      if r['variant']=='multiple_choice':
       ll=[continuation_score(model,ids,c,{})['log_likelihood'] for c in r['continuation_token_ids']];x.update(candidate_log_likelihoods=ll,**choice_metrics(q['options'],q['target_idx'],ll))
      else:
       with torch.inference_mode():generated=model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=256,pad_token_id=tok.eos_token_id)
       raw=tok.decode(generated[0,ids.shape[1]:],skip_special_tokens=True);x['raw_output']=raw
       vals=[generation_metrics(raw,gold) for gold in q['answers']];x.update(exact_match=max(v['exact_match'] for v in vals),answer_f1=official_natural_f1(raw,q))
       if g['dataset']=='musique':
        metric=AnswerMetric();metric(raw,q['answers']);em,f1=metric.get_metric();x.update(exact_match=em,answer_f1=f1)
      torch.cuda.synchronize();x['seconds']=time.perf_counter()-t
     except Exception as e:x.update(resource_status='reader_error',exception=str(e),raw_output='',exact_match=0.,answer_f1=0.);torch.cuda.empty_cache()
     if tie:x['ties_provenance']=tie.provenance
     batch.append(x)
  finally:
   if model is not None:base=model.unload();del model
   if tie:tie.close()
   gc.collect();torch.cuda.empty_cache()
  write_json(dest,batch,immutable=True);results+=batch
freeze(out/'scores.jsonl',results)
write_json(status,dict(status='ok' if all(x['resource_status']=='ok' for x in results) else 'completed_with_failures',run_id=run,group=a.group,method=a.method,rows=len(results),note='sum/concat are the same exact effective update; fixed scale 1, TIES density .2; rank128 matched sum/mean/TIES plus uncompressed sum/concat and mean; native-combined and per-piece controls in pieces scope; semantic review pending'))
