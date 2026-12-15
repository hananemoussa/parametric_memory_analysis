"""Rebuild the first write-up from completed scored shards; never fill missing cells."""
import argparse,collections,datetime,json,subprocess,sys
from pathlib import Path
from memory_study.core import write_json,file_hash
from memory_study.evaluation.metrics import paired_cluster_interval,crossed_cluster_interval
p=argparse.ArgumentParser();p.add_argument('--output-stem',default='analysis_round1_writeup');a=p.parse_args();root=Path(__file__).resolve().parents[1];reports=root/'reports/analysis_round1';groups=collections.defaultdict(list);progress=[];completed=[];scopes=['primary','variants','benchmarks','retrieval','read_extensions','preservation','partitions','incremental','controlled_babilong','seeds/seed43','seeds/seed44']
variant_metadata={}
vpath=root/'manifests/analysis_round1/variants/construction.jsonl'
if vpath.exists():variant_metadata={r['source_id']:r.get('variant','original') for r in map(json.loads,vpath.read_text().splitlines())}
for scope in scopes:
 folder=reports if scope=='primary' else reports/scope
 for method in ['ga','d2l','lift']:
  statuses=[]
  for path in sorted(folder.glob(method+'-*.json')):
   status=json.loads(path.read_text());statuses.append(status);out=root/'results/analysis_round1'/status['run_id'];scorefile=out/'scores.jsonl'
   if status['status'] not in ['ok','completed_with_failures'] or not scorefile.exists():continue
   completed.append({'scope':scope,'method':method,'run_id':status['run_id'],'score_sha256':file_hash(scorefile)})
   for score in map(json.loads,scorefile.read_text().splitlines()):
    key=(scope,method,score['dataset'],score['answer_type'],score['variant'],variant_metadata.get(score['source_id'],'original') if scope=='variants' else 'original',score['condition'],score.get('retrieval_budget'),score.get('retriever'))
    groups[key].append(score)
  progress.append({'scope':scope,'method':method,'reported_shards':len(statuses),'states':dict(collections.Counter(s['status'] for s in statuses)),'completed_predictions':sum(s.get('completed_predictions',0) for s in statuses),'planned_reads_in_reported_shards':sum(s.get('planned_reads',0) for s in statuses)})
table=[];by_condition={}
columns=['scope','method','dataset','answer_type','probe_variant','source_variant','condition','retrieval_budget','retriever']
for key,rows in sorted(groups.items(),key=lambda item:str(item[0])):
 available=[r for r in rows if r.get('score') is not None];families=collections.defaultdict(list)
 for r in available:families[r['family_id']].append(r['score'])
 means=[sum(values)/len(values) for values in families.values()]
 row=dict(zip(columns,key))|{'scored_rows':len(available),'source_families':len(families),'unavailable_rows':len(rows)-len(available),'completed_rows':sum(r['resource_status']=='ok' for r in available),'failed_rows':sum(r['resource_status']!='ok' for r in available),'mean_over_families':sum(means)/len(means) if means else None,'question_weighted_mean':sum(r['score'] for r in available)/len(available) if available else None}
 table.append(row);by_condition[key]={ (r['family_id'],r['question_id']):r for r in available }
contrasts=[]
for key,current in by_condition.items():
 if key[6] not in ['P','H']:continue
 for control in (['M0','W'] if key[6]=='P' else ['R']):
  other=key[:6]+(control,)+key[7:]
  if other not in by_condition:continue
  reference=by_condition[other];pairs=collections.defaultdict(list)
  for identity,row in current.items():
   if identity in reference:pairs[identity[0]].append(row['score']-reference[identity]['score'])
  if key[0]=='preservation':
   crossed=collections.defaultdict(dict)
   for identity,row in current.items():
    if identity in reference:crossed[identity[0]][row['probe_id']]=row['score']-reference[identity]['score']
   result=crossed_cluster_interval(crossed)
   result['practical_degradation_margin']=.03
   result['excludes_more_than_3pp_harm']=bool(result.get('ci95') and result['ci95'][0]>-.03)
  else:result=paired_cluster_interval(pairs)
  contrasts.append(dict(zip(columns,key))|{'contrast':key[6]+'-'+control,'estimate':result})
from memory_study.analysis.round_axes import collect_axes
axis_details=collect_axes(root)
# Fixed-checkpoint Llama results remain a separate panel, never Mistral ranking rows.
if (root/'configs/entigraph_extensions.json').exists():subprocess.run([sys.executable,str(root/'scripts/summarize_entigraph_extensions.py')],cwd=root,check=True)
if (root/'reports/entigraph/results.json').exists():axis_details['panel_b_entigraph']=json.loads((root/'reports/entigraph/results.json').read_text())
if (root/'reports/entigraph/extensions_results.json').exists():axis_details['panel_b_entigraph_extensions']=json.loads((root/'reports/entigraph/extensions_results.json').read_text())
from memory_study.analysis.lift_coverage import collect_coverage
axis_details['lift_supervision_coverage']=collect_coverage(root)
from memory_study.analysis.progress_archive import snapshot_training_progress
axis_details['training_progress_archive']=snapshot_training_progress(root)
now=datetime.datetime.now(datetime.timezone.utc).isoformat();result={'generated_utc':now,'scope':'test analysis round only; completed development runs excluded','axis_details':axis_details,'progress':progress,'table':table,'paired_contrasts':contrasts,'completed_scored_shards':completed,'missing_cells':'Missing/unscored/infrastructure-interrupted shards are not silently counted as completed. Availability bias remains until full registered family counts finish.','source_family_intervals':'10000 paired bootstrap resamples; source family is the unit. Preservation uses crossed source/probe resampling.'};write_json(root/'reports'/(a.output_stem+'.json'),result)
lines=['# Parametric-memory analysis: first results write-up','',f'Generated {now}.','', 'This report contains completed frozen test shards only. Development and technical-check results are excluded. Incomplete cells remain incomplete; partial results must not be interpreted as the full64-family experiment.','', '## Completion','', '| Scope | Method | Reported shards | States | Completed reads |','|---|---|---:|---|---:|']
for r in progress:lines.append(f"| {r['scope']} | {r['method']} | {r['reported_shards']} | {r['states']} | {r['completed_predictions']} |")
lines+=['','## Paired contrasts','', '| Scope | Method | Dataset / probe / source variant | Contrast | Families | Difference |95% interval|','|---|---|---|---|---:|---:|---|']
for r in contrasts:
 e=r['estimate'];lines.append(f"|{r['scope']}|{r['method']}|{r['dataset']} / {r['answer_type']} / {r['probe_variant']} / {r['source_variant']}|{r['contrast']}|{e['families']}|{e['mean']}|{e.get('ci95')}|")
if not contrasts:lines.append('| No completed scored contrasts yet |||||||')
lines+=['','## Interpretation limits','', 'These are recipe-level comparisons. A low score does not establish that LoRA cannot represent the information. C/O reading, recognition, and NLL controls must be considered before interpreting a bottleneck. Merger parameters must be frozen using development data. Natural released-writer exposure is not established. EntiGraph uses its specified Llama3 base/adapted pair and is reported separately in reports/entigraph/results.json when available.','', 'Official implementations and local construction/training are listed in `configs/implementation_registry.json`. Exact active and superseded jobs are in `reports/analysis_round1_pipeline.json`. Remaining required work is listed in `reports/implementation_status.md`.','', 'Preservation confidence intervals require crossed resampling over memory and probe questions. The relevant interval must exclude degradation larger than3 percentage points before a no-material-harm claim; partial completion remains a limitation.']
lines+=['','## Cross-axis paired results','','| Axis | Method | Contrast | Families | Difference or joint success |95% interval|','|---|---|---|---:|---:|---|']
for r in axis_details['cross_axis_contrasts']:
 e=r['estimate'];lines.append(f"|{r['axis']}|{r['method']}|{r['contrast']}|{e['families']}|{e['mean']}|{e.get('ci95')}|")
lines+=['','Composition, native maintenance, conditional integration and cost records are included in the accompanying JSON. Missing results remain explicit.']
(root/'reports'/(a.output_stem+'.md')).write_text('\n'.join(lines)+'\n');print('Generated',len(completed),'completed shard summaries',len(contrasts),'contrasts')

# Dated snapshots also publish the current aggregate consumed by tables and figures.
if a.output_stem != 'analysis_round1_writeup':
 write_json(root/'reports/analysis_round1_writeup.json',result)
 (root/'reports/analysis_round1_writeup.md').write_text('\n'.join(lines)+'\n')
subprocess.run([sys.executable,str(root/'scripts/export_review_tables.py')],cwd=root,check=True)
subprocess.run([sys.executable,str(root/'scripts/audit_analysis_coverage.py')],cwd=root,check=True)
subprocess.run([str(root/'.venvs/d2l/bin/python'),str(root/'scripts/plot_analysis_progress.py')],cwd=root,check=True)
