"""Snapshot all available replacement results, keeping metric availability explicit."""
import json,collections,datetime,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATASETS=['qasper','multifieldqa','fictionalqa'];METHODS=['in_context','unadapted','ga','d2l','lift']
raw=[];graded=[];inputs=[]
for wave in ['priority_v2_ready','priority_v2_remaining']:
 for scope in ['granularity','edits']:
  for status in sorted((ROOT/'reports'/wave/scope).glob('*.json')):
   s=json.loads(status.read_text())
   if s.get('status') not in ['ok','completed_with_failures']:continue
   directory=ROOT/'results'/wave/scope/s['run_id'];f=directory/'scores.jsonl'
   if not f.exists():continue
   rows=list(map(json.loads,f.read_text().splitlines()));raw.extend(rows);inputs.append({'path':str(f.relative_to(ROOT)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
   g=ROOT/'results'/wave/'assessed'/s['run_id']/'scores.jsonl'
   if g.exists():
    graded.extend(map(json.loads,g.read_text().splitlines()));inputs.append({'path':str(g.relative_to(ROOT)),'sha256':hashlib.sha256(g.read_bytes()).hexdigest()})
def dedup(data):
 seen={}
 for r in data:
  k=(r['method'],r['seed'],r['read_id'])
  if k in seen:assert seen[k]['raw_output']==r['raw_output']
  else:seen[k]=r
 return list(seen.values())
raw=dedup(raw);graded=dedup(graded);baseline_sources={}
def select(data,task,method,ds,variant='generation'):
 rr=[r for r in data if r['study_task']==task and r['dataset']==ds and r['seed']==42 and r['variant']==variant]
 if method in ['in_context','unadapted']:
  condition={'in_context':'C','unadapted':'B'}[method];rr=[r for r in rr if r['condition']==condition]
  chosen=next((m for m in ['ga','d2l','lift'] if any(r['method']==m for r in rr)),None)
  baseline_sources[('graded' if data is graded else 'raw')+'/'+task+'/'+method+'/'+ds+'/'+variant]=chosen
  return [r for r in rr if r['method']==chosen]
 return [r for r in rr if r['condition']=='P' and r['method']==method]
def average(values):return 100*sum(values)/len(values) if values else None
def metric(data,keys):return {k:average([r[k] for r in data]) for k in keys}
report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'annotation_and_semantic_grading':'provisional; human review pending','seed_policy':'Primary tables use seed42 only; no extra seed counted as another document.','target_documents_per_cell':64,'inputs':inputs,'primary_precision':{},'recognition':{},'edit_content':{},'edit_lexical_f1':{},'same_text_control':{},'completed_documents':{}}
for method in METHODS:
 for ds in DATASETS:
  key=method+'/'+ds
  rr=select(graded,'granularity_v2',method,ds);good=[r for r in rr if r.get('scoring_status')=='ok']
  report['primary_precision'][key]={'n':len(good),'unresolved':len(rr)-len(good),**metric(good,['coarse_correct','fine_correct'])}
  cc=select(raw,'granularity_v2',method,ds,'multiple_choice');b=[r for r in cc if r['recognition']=='broad'];c=[r for r in cc if r['recognition']=='close'];assert len(b)==len(c)
  report['recognition'][key]={'n':len(b),'broad':average([r['acc'] for r in b]),'close':average([r['acc'] for r in c]),'broad_length_normalized':average([r['acc_norm'] for r in b]),'close_length_normalized':average([r['acc_norm'] for r in c])}
  for data,section,score in [(graded,'edit_content','correct'),(raw,'edit_lexical_f1','answer_f1')]:
   rr=select(data,'single_fact_edit_v2',method,ds);docs=collections.defaultdict(dict)
   for r in rr:docs[r['family_id']][r['version'],r['question_role']]=r
   values=collections.defaultdict(list);n=0;unresolved=0
   for family,by in docs.items():
    req=[(v,role) for v in ['original','edited'] for role in ['target','unchanged0','unchanged1']]
    if not all(k in by for k in req):continue
    if data is graded and any(by[k].get('scoring_status')!='ok' for k in req):unresolved+=1;continue
    n+=1;b=by['original','target'];e=by['edited','target'];values['original'].append(b[score]);values['edited'].append(e[score])
    ub=[by['original','unchanged'+str(i)] for i in range(2)];ue=[by['edited','unchanged'+str(i)] for i in range(2)]
    values['unchanged_original'].append(sum(r[score] for r in ub)/2);values['unchanged_edited'].append(sum(r[score] for r in ue)/2);values['unchanged_delta_pp'].append(sum(y[score]-x[score] for x,y in zip(ub,ue))/2)
    if data is graded:
     values['switch_both_correct'].append(b['correct'] and e['correct']);values['obsolete_after_edit'].append(e['old_asserted']);values['unchanged_lost_correct'].append(sum(x['correct'] and not y['correct'] for x,y in zip(ub,ue))/2)
     if b['correct']:values['new_given_original_correct'].append(e['correct'])
   report[section][key]={'n':n,'unresolved_documents':unresolved,**{k:average(v) for k,v in values.items()},'originally_correct_denominator':len(values.get('new_given_original_correct',[])) if data is graded else None}
  # Exact generated-response stability of actual fresh identical-text writes.
  rr=select(raw,'single_fact_edit_v2',method,ds);docs=collections.defaultdict(dict)
  for r in rr:docs[r['family_id']][r['version'],r['question_role']]=r
  disagreements=[]
  for by in docs.values():
   if ('original','target') in by and ('repeat','target') in by:disagreements.append(by['original','target']['raw_output']!=by['repeat','target']['raw_output'])
  report['same_text_control'][key]={'n':len(disagreements),'target_output_disagreement':average(disagreements)}
report['baseline_sources']=baseline_sources
for task in ['granularity_v2','single_fact_edit_v2']:
 for ds in DATASETS:
  for method in ['ga','d2l','lift']:
   rr=select(raw,task,method,ds);report['completed_documents'][task+'/'+method+'/'+ds]=len({r['family_id'] for r in rr})
report['graded_run_count']=len([x for x in inputs if '/assessed/' in x['path']]);report['raw_rows']=len(raw);report['graded_rows']=len(graded)
out=ROOT/'reports/priority_v2/results_snapshot.json';out.write_text(json.dumps(report,indent=2)+'\n')
for section in ['primary_precision','recognition','edit_content','edit_lexical_f1','same_text_control']:
 print('\n'+section)
 for method in METHODS:print(method,{ds:report[section][method+'/'+ds] for ds in DATASETS})
print('SNAPSHOT',report['created_utc'],'graded_rows',len(graded))
