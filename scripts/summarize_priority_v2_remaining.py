"""Document-paired summaries; seed replication never inflates document n."""
import argparse,json,collections,random
from pathlib import Path
from memory_study.core import write_json,digest
ROOT=Path(__file__).resolve().parents[1]
def estimate(values):
 if not values:return dict(n_documents=0,mean=None,ci95=None)
 r=random.Random(42);n=len(values);means=sorted(sum(r.choices(values,k=n))/n for _ in range(2000))
 return dict(n_documents=n,mean=sum(values)/n,ci95=[means[49],means[1949]])
def summarize(data,include_success_subset=True):
 groups=collections.defaultdict(list)
 for r in data:groups[r['study_task'],r['dataset'],r['method'],r['condition']].append(r)
 output=[]
 for key,rr in sorted(groups.items()):
  task,ds,method,condition=key;docs=collections.defaultdict(list)
  for r in rr:docs[r['family_id']].append(r)
  metrics=collections.defaultdict(list);seed_metrics=collections.defaultdict(lambda:collections.defaultdict(list));counts=collections.Counter()
  for family,items in docs.items():
   values=collections.defaultdict(list)
   for seed in sorted({r['seed'] for r in items}):
    ss=[r for r in items if r['seed']==seed]
    if task=='granularity_v2':
     gg=[r for r in ss if r['variant']=='generation'];assert len(gg)==1
     r=gg[0]
     values['coarse_correct'].append(float(r['coarse_correct']));values['fine_correct'].append(float(r['fine_correct']));values['coarse_minus_fine'].append(float(r['coarse_correct'])-float(r['fine_correct']))
     counts['fine_given_coarse_denominator']+=int(r['coarse_correct']);counts['fine_given_coarse_numerator']+=int(r['fine_correct'])
     for r in ss:
      if r['variant']=='multiple_choice':values['recognition_'+r['recognition']].append(r['acc'])
    else:
     by={(r['version'],r['question_role']):r for r in ss};b=by['original','target'];e=by['edited','target']
     values['original_correct'].append(float(b['correct']));values['new_correct'].append(float(e['correct']));values['correct_before_and_after'].append(float(b['correct'] and e['correct']));values['obsolete_answer_after_edit'].append(float(e['old_asserted']))
     counts['initially_correct_denominator']+=int(b['correct']);counts['successful_switch_numerator']+=int(b['correct'] and e['correct'])
     ub=[by['original','unchanged'+str(i)] for i in range(2)];ue=[by['edited','unchanged'+str(i)] for i in range(2)]
     values['unchanged_original_correct'].append(sum(r['correct'] for r in ub)/2);values['unchanged_edited_correct'].append(sum(r['correct'] for r in ue)/2)
     values['unchanged_accuracy_delta'].append(sum(y['correct']-x['correct'] for x,y in zip(ub,ue))/2);values['unchanged_lost_correct_unconditional'].append(sum(x['correct'] and not y['correct'] for x,y in zip(ub,ue))/2)
     if ('repeat','target') in by:values['same_text_target_disagreement'].append(float(b['raw_output']!=by['repeat','target']['raw_output']))
    for metric,v in values.items():
     if v:seed_metrics[seed][metric].append(v[-1])
   for metric,v in values.items():metrics[metric].append(sum(v)/len(v))
   if task=='single_fact_edit_v2' and len({r['seed'] for r in items})>1:
    original=[r for r in items if r['question_role']=='target' and r['version']=='original'];pairs=[(a,b) for i,a in enumerate(original) for b in original[i+1:]]
    metrics['same_text_between_seed_correctness_disagreement'].append(sum(a['correct']!=b['correct'] for a,b in pairs)/len(pairs))
  successful=[r for items in docs.values() if all(x['resource_status']=='ok' for x in items) for r in items]
  valid_summary=summarize(successful,False) if include_success_subset and successful else []
  output.append(dict(metric_denominator_policy='Fixed documents; operational metrics include failed writes/reads as incorrect. Inference-only metrics are separately shown for documents with every required read successful.',metrics_successful_documents_only=(valid_summary[0]['metrics'] if valid_summary else {}),successful_documents=len({r['family_id'] for r in successful}),study_task=task,dataset=ds,method=method,condition=condition,documents=len(docs),target_documents=64,metrics={k:estimate(v) for k,v in metrics.items()},per_seed={str(s):{k:dict(n_documents=len(v),mean=sum(v)/len(v)) for k,v in m.items()} for s,m in seed_metrics.items()},conditional_counts=dict(counts),resource_status_counts=dict(collections.Counter(r['resource_status'] for r in rr)),human_review_status='pending',provisional=True))
 return output
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--label',default='all');a=p.parse_args();data=[]
 for f in (ROOT/'results/priority_v2_remaining/assessed').glob('*/scores.jsonl'):data.extend(map(json.loads,f.read_text().splitlines()))
 # One canonical run per immutable source/read/seed; reject conflicting reruns.
 seen={}
 for r in data:
  key=(r['method'],r['seed'],r['read_id'])
  if key in seen:assert seen[key]['raw_output']==r['raw_output'],'conflicting duplicate run'
  else:seen[key]=r
 data=list(seen.values())
 def group(r):return (r['study_task'],r['dataset'],r['method'],r['condition'],r['family_id'],r['seed'])
 unresolved={group(r) for r in data if r.get('scoring_status')=='assessment_error'}
 usable=[r for r in data if group(r) not in unresolved]
 report=dict(rows=len(seen),unresolved_document_condition_seed_groups=[list(g) for g in sorted(unresolved)],unresolved_policy='Unresolved judgments excluded from paired content scores, never counted as incorrect; all raw rows retained.',results=summarize(usable),human_review='pending',intervals='2000 paired document bootstrap replicates; seeds averaged within documents, not counted as independent documents',conditional_counts='LIFT denominators count paired document-seed observations; primary means weight each document equally')
 write_json(ROOT/'reports/priority_v2_remaining'/('summary-'+a.label+'.json'),report)
 print('Summarized',len(seen),'rows')
