"""Live paired follow-up analysis, including only scored observations."""
import collections,datetime,json,sys
from pathlib import Path
from memory_study.core import write_json
from memory_study.analysis.robustness import cluster_summary,conditional_gap,crossed_summary
root=Path(__file__).resolve().parents[1];protocol=json.loads((root/'configs/robust_evals.protocol.json').read_text());coverage=[];absolute=[];contrasts=[];gaps=[];joint=[];prompt_changes=[];preservation=[];load_tables=[];seed_results=[];seed_rows={}
sys.path.insert(0,str(root/'third_party/musique'))
from metrics.group_answer_sufficiency import GroupAnswerSufficiencyMetric

def records(scope,label,indices):
 rows=[];qs={};states=collections.Counter();expected=0
 for i in indices:
  shard=root/f'manifests/{scope}/shards/{i:03d}';cfg=shard/'config.json'
  if cfg.exists():expected+=json.loads(cfg.read_text())['scheduled_reads']
  path=root/f'reports/{scope}/{label}-{i:03d}.json'
  if not path.exists():states['not_started']+=1;continue
  report=json.loads(path.read_text());states[report['status']]+=1;sp=root/f'results/{scope}'/report['run_id']/'scores.jsonl'
  if not sp.exists():continue
  new=list(map(json.loads,sp.read_text().splitlines()));rows.extend(new);qs.update({q['question_id']:q for q in map(json.loads,(shard/'evaluation.jsonl').read_text().splitlines())})
 coverage.append(dict(scope=scope,label=label,states=dict(states),expected_reads_in_prepared_shards=expected,scored_rows=len(rows),failed_rows=sum(r['resource_status']!='ok' for r in rows),partial=any(k not in ('ok','completed_with_failures') for k in states)))
 return rows,qs

def metric_of(row):
 if row.get('quality_score_applicable') is False:return None,None
 return ('acc',row['acc']) if 'acc' in row else ('answer_f1',row.get('answer_f1'))

for label in ['ga','d2l','lift','lift-seed43','lift-seed44']:
 indices=list(range(8)) if 'seed' in label else protocol['active_logical_shards'];rows,qs=records('robust_evals',label,indices);groups=collections.defaultdict(lambda:collections.defaultdict(list));paired=collections.defaultdict(lambda:collections.defaultdict(dict));lookup={}
 for row in rows:
  task=row['study_task'];probe=row.get('probe','fact');form=row['prompt_form'];condition=row['condition'];family=row['family_id'];q=qs[row['question_id']]
  lookup[row['source_id'],probe,form,condition,row.get('hop_index')]=row
  metric,value=metric_of(row)
  if value is None:continue
  metrics=[(metric,value)]+([('exact_match',row['exact_match'])] if 'exact_match' in row else [])
  for metric,value in metrics:
   groups[task,probe,form,row['variant'],condition,metric][family].append(value)
   paired[task,probe,form,row['variant'],metric][row['question_id']][condition]=(family,value)
 for key,g in groups.items():absolute.append(dict(label=label,**dict(zip(['study','probe','prompt','readout','condition','metric'],key)),**cluster_summary(g)))
 for key,questions in paired.items():
  for reference in ['B','M0','W','C','O']:
   g=collections.defaultdict(list)
   for conditions in questions.values():
    if 'P' in conditions and reference in conditions:family,value=conditions['P'];g[family].append(value-conditions[reference][1])
   if g:contrasts.append(dict(label=label,**dict(zip(['study','probe','prompt','readout','metric'],key)),contrast='P-'+reference,**cluster_summary(g)))
 # Difference in memory gain across prompt formats, using exactly matched questions.
 prompts=collections.defaultdict(dict)
 for row in rows:
  if row['study_task']!='prompt_robustness':continue
  metric,value=metric_of(row)
  if value is not None:prompts[row['base_question_id'],row['variant'],metric][row['prompt_form'],row['condition']]=(row['family_id'],value)
 changes=collections.defaultdict(lambda:collections.defaultdict(list))
 for (_,variant,metric),v in prompts.items():
  for form in ['memory_title','concise']:
   keys=[(form,'P'),(form,'B'),('official','P'),('official','B')]
   if all(k in v for k in keys):changes[form,variant,metric][v[keys[0]][0]].append(v[keys[0]][1]-v[keys[1]][1]-v[keys[2]][1]+v[keys[3]][1])
 for (form,variant,metric),g in changes.items():prompt_changes.append(dict(label=label,prompt=form,readout=variant,metric=metric,contrast='(P-B)format - (P-B)official',**cluster_summary(g)))
 # Conditional compositionality gap: all constituent questions must have been scored.
 grouped=collections.defaultdict(list)
 for row in rows:
  if row['study_task']=='musique' and row.get('answerable') and row.get('probe') in ['main','atomic']:grouped[row['family_id'],row['prompt_form'],row['condition']].append(row)
 gapgroups=collections.defaultdict(list)
 for (family,form,c),rs in grouped.items():
  main=[x for x in rs if x['probe']=='main'];atomic=[x for x in rs if x['probe']=='atomic']
  if len(main)==1 and len(atomic)==main[0]['hops']:gapgroups[form,c].append((all(x['exact_match']==1 for x in atomic),main[0]['exact_match']==1))
 for (form,c),v in gapgroups.items():gaps.append(dict(label=label,prompt=form,condition=c,**conditional_gap(v)))
 # Exact author joint metric on complete matched groups, then cluster intervals.
 families=collections.defaultdict(list)
 for row in rows:
  if row['study_task']=='musique' and row.get('probe')=='main':families[row['family_id'],row['prompt_form'],row['condition']].append(row)
 jointgroups=collections.defaultdict(lambda:collections.defaultdict(list))
 for (family,form,c),rs in families.items():
  if len(rs)!=2 or {x['answerable'] for x in rs}!={True,False}:continue
  suff=[lookup.get((x['source_id'],'sufficiency','sufficiency',c,None)) for x in rs]
  if any(x is None for x in suff):continue
  metric=GroupAnswerSufficiencyMetric()
  for row,s in zip(rs,suff):
   q=qs[row['question_id']];metric(row['raw_output'] if row['resource_status']=='ok' else '',q['answers'],s['predicted_answerable'],row['answerable'],q['official_id'])
  for name,value in metric.get_metric().items():jointgroups[form,c,name][family].append(value)
 for (form,c,name),g in jointgroups.items():joint.append(dict(label=label,prompt=form,condition=c,metric=name,**cluster_summary(g)))
 if label.startswith('lift'):seed_rows[label]={(r['question_id'],r['variant'],r['condition']):r for r in rows if r['study_task']=='prompt_robustness'}

for label in ['lift-seed43','lift-seed44']:
 g=collections.defaultdict(lambda:collections.defaultdict(list));other=seed_rows.get(label,{})
 for key,a in seed_rows.get('lift',{}).items():
  if key not in other or a['condition']!='P':continue
  b=other[key];metric,va=metric_of(a);_,vb=metric_of(b);family=a['family_id'];g[a['prompt_form'],a['variant'],metric,'score_difference'][family].append(vb-va)
  if a['resource_status']==b['resource_status']=='ok':
   disagree=a['choice_index']!=b['choice_index'] if a['variant']=='multiple_choice' else a['raw_output']!=b['raw_output'];g[a['prompt_form'],a['variant'],'prediction','disagreement'][family].append(float(disagree))
 for (form,variant,metric,kind),groups in g.items():seed_results.append(dict(comparison=label+' minus lift-seed42',prompt=form,readout=variant,metric=metric,statistic=kind,**cluster_summary(groups)))

for method in ['ga','d2l','lift']:
 rows,qs=records('natural_preservation',method,range(32));cells=collections.defaultdict(dict)
 for row in rows:
  if row.get('score') is not None:cells[row['dataset']][row['source_id'],row['probe_id'],row['condition']]=row['score']
 for dataset,data in cells.items():
  memories=sorted({k[0] for k in data});probes=sorted({k[1] for k in data})
  for reference in ['B','M0']:
   # Require a complete rectangle; report partial coverage instead of filling gaps.
   if not all((m,p,c) in data for m in memories for p in probes for c in ['P',reference]):continue
   matrix=[[data[m,p,'P']-data[m,p,reference] for p in probes] for m in memories]
   preservation.append(dict(method=method,dataset=dataset,contrast='P-'+reference,partial=len(memories)<64,**crossed_summary(matrix)))
 rows,qs=records('natural_load_recall',method,range(24));groups=collections.defaultdict(lambda:collections.defaultdict(list));pairs=collections.defaultdict(dict)
 for row in rows:
  if 'acc' not in row:continue
  q=qs[row['question_id']];groups[q['load'],q['question_role'],row['condition']][row['family_id']].append(row['acc']);pairs[row['question_id']][row['condition']]=(row,q)
 for (load,role,c),g in groups.items():load_tables.append(dict(method=method,load=load,role=role,condition=c,**cluster_summary(g)))
 for ref in ['B','C','O']:
  paired=collections.defaultdict(lambda:collections.defaultdict(list))
  for v in pairs.values():
   if 'P' not in v or ref not in v:continue
   row,q=v['P'];paired[q['load'],q['question_role']][row['family_id']].append(row['acc']-v[ref][0]['acc'])
  for (load,role),g in paired.items():load_tables.append(dict(method=method,load=load,role=role,contrast='P-'+ref,**cluster_summary(g)))

report=dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),coverage=coverage,absolute=absolute,paired_contrasts=contrasts,prompt_memory_gain_changes=prompt_changes,musique_compositionality_gap=gaps,musique_official_joint=joint,lift_same_source_seed_comparisons=seed_results,preservation_crossed_intervals=preservation,all_stored_document_recall=load_tables,notes=['Pointwise descriptive95% intervals; no best-setting or significance claim from multiple comparisons.','Only scored observations included. Partial coverage is not a final estimate.','Failures remain in unconditional quality scores and are counted separately.','Automatic FictionalQA span edits failed semantic review and were excluded before any GPU launch.','Seed disagreement excludes operational failures; quality differences include them.','Exact same source/teacher sampling across LIFT seeds; teacher variance not estimated.'])
write_json(root/'reports/robust_evals/summary.json',report)
lines=['Robustness follow-up: live coverage',report['updated_utc'],'']+[f"{c['scope']} {c['label']}: {c['scored_rows']} scored rows; {c['states']}; failures={c['failed_rows']}" for c in coverage]+['','Interpretation:']+report['notes'];(root/'reports/robust_evals/summary.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
