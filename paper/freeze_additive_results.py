"""Freeze completed summaries and additional descriptive aggregates for the additive PDF."""
import collections,datetime,json,hashlib,shutil,csv
from pathlib import Path
import numpy as np
from memory_study.analysis.robustness import cluster_summary
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'paper/data/update_20261118_1712';OUT.mkdir(parents=True,exist_ok=True)
assert not (OUT/'snapshot.json').exists(), 'Use the frozen snapshot; do not silently refresh it.'
reports={'released':'released_fact_evals/summary.json','edits':'natural_fact_edits/summary.json','natural':'natural_replacement_summary.json','robust':'robust_evals/summary.json','boundary_cost':'natural_partition_cost_summary.json','composition':'natural_axes/composition_audit.json'}
snapshot={'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'inputs':{},'reports':{}};refs={}
def record(path):
 path=Path(path);refs[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
for key,name in reports.items():
 p=ROOT/'reports'/name;snapshot['reports'][key]=json.loads(p.read_text());record(p);shutil.copyfile(p,OUT/(key+'.json'))
# Fixed-block maintenance, complete before report generation.
quality=[];comparison=[];costs=[];states=[]
for method in ['ga','d2l']:
 groups=collections.defaultdict(lambda:collections.defaultdict(list));cg=collections.defaultdict(lambda:collections.defaultdict(list));pairs=collections.defaultdict(dict);hashes=collections.defaultdict(dict);state=collections.Counter()
 for i in range(64):
  p=ROOT/f'reports/natural_axes/maintenance/{method}-{i:03d}.json';status=json.loads(p.read_text());state[status['status']]+=1;record(p)
  if status['status'] not in ['ok','completed_with_failures']:continue
  out=ROOT/'results/natural_axes'/status['run_id'];p=out/'maintenance_scores.jsonl';record(p)
  for row in map(json.loads,p.read_text().splitlines()):
   groups[row['transition'],row['mode']][row['family_id']].append(row['acc']);pairs[row['family_id'],row['transition'],row['question_id']][row['mode']]=row
  p=out/'maintenance_costs.json';record(p)
  for row in json.loads(p.read_text()):
   hashes[i,row['transition']][row['mode']]=row['weight_hash']
   for metric in ['seconds','memory_bytes','maintenance_new_write_seconds']:cg[row['transition'],row['mode'],metric][str(i)].append(row[metric])
 for (transition,mode),g in groups.items():
  assert len(g)==64 and sum(map(len,g.values()))==320
  quality.append(dict(method=method,transition=transition,mode=mode,**cluster_summary(g)))
 for (transition,mode,metric),g in cg.items():costs.append(dict(method=method,transition=transition,mode=mode,metric=metric,**cluster_summary(g)))
 diffs=collections.defaultdict(lambda:collections.defaultdict(list));flips=collections.defaultdict(lambda:collections.defaultdict(list));ll=collections.defaultdict(list)
 for (doc,t,q),v in pairs.items():
  assert set(v)=={'offline','online'};a,b=v['offline'],v['online'];diffs[t][doc].append(b['acc']-a['acc'])
  if a['resource_status']==b['resource_status']=='ok':
   aa=np.array(a['candidate_log_likelihoods']);bb=np.array(b['candidate_log_likelihoods']);flips[t][doc].append(float(aa.argmax()!=bb.argmax()));ll[t].append(float(abs(aa-bb).max()))
 for t,g in diffs.items():comparison.append(dict(method=method,transition=t,accuracy_change=cluster_summary(g),prediction_disagreement=cluster_summary(flips[t]),maximum_absolute_candidate_LL_difference=max(ll[t]) if ll[t] else None,exact_weight_hash_matches=sum(v['offline']==v['online'] for (i,tt),v in hashes.items() if tt==t),contexts=64))
 states.append(dict(method=method,states=dict(state)))
snapshot['maintenance']={'quality':quality,'comparison':comparison,'costs':costs,'coverage':states}
# Sufficient-information confusion counts and separated generation timers.
conf=collections.defaultdict(collections.Counter);timers=collections.defaultdict(lambda:collections.defaultdict(list));accnorm=collections.defaultdict(lambda:collections.defaultdict(list))
for method in ['ga','d2l','lift']:
 for i in list(range(8))+list(range(40,56)):
  p=ROOT/f'reports/robust_evals/{method}-{i:03d}.json';status=json.loads(p.read_text());assert status['status']=='ok';record(p);p=ROOT/'results/robust_evals'/status['run_id']/'scores.jsonl';record(p)
  for row in map(json.loads,p.read_text().splitlines()):
   if row.get('probe')=='sufficiency':
    c=conf[method,row['condition']];c['questions']+=1
    if row['resource_status']!='ok':c['failure']+=1
    else:c[('answerable' if row['answerable'] else 'unanswerable')+('_yes' if row['predicted_answerable'] else '_no')]+=1
   if row['study_task']=='prompt_robustness' and row['variant']=='generation' and row['condition']=='P':
    for metric in ['generation_seconds','diagnostic_likelihood_seconds','output_limit_hit','generated_tokens']:timers[method,row['prompt_form'],metric][row['family_id']].append(float(row[metric]))
   if row['study_task']=='prompt_robustness' and row['variant']=='multiple_choice':accnorm[method,row['prompt_form'],row['condition']][row['family_id']].append(row['acc_norm'])
snapshot['sufficiency_counts']=[dict(method=m,condition=c,**v) for (m,c),v in conf.items()]
snapshot['read_timers']=[dict(method=m,prompt=form,metric=metric,**cluster_summary(g)) for (m,form,metric),g in timers.items()]
snapshot['prompt_acc_norm']=[dict(method=m,prompt=form,condition=c,**cluster_summary(g)) for (m,form,c),g in accnorm.items()]
snapshot['merger_selection']={}
for m in ['ga','d2l','lift']:
 p=ROOT/f'reports/natural_axes/composition/selection-{m}.json'
 if p.exists():record(p);snapshot['merger_selection'][m]=json.loads(p.read_text())
snapshot['inputs']=refs;(OUT/'snapshot.json').write_text(json.dumps(snapshot,indent=2,sort_keys=True)+'\n')
# Full machine-readable summaries accompany the selective, readable PDF tables.
for name,data in list(snapshot['reports'].items())+[('maintenance',snapshot['maintenance'])]:
 for key,rows in data.items():
  if not isinstance(rows,list) or not rows or not isinstance(rows[0],dict):continue
  fields=sorted(set().union(*(x.keys() for x in rows)))
  with (OUT/f'{name}_{key}.csv').open('w') as f:
   w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
   for row in rows:w.writerow({k:json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else v for k,v in row.items()})
print('Snapshot',OUT,'source hashes',len(refs),'native maintenance questions',sum(x['observations'] for x in quality))
