"""Live coverage and descriptive results for natural replacements; no missing-as-zero."""
import collections,datetime,json
from pathlib import Path
import numpy as np
from memory_study.core import write_json
root=Path(__file__).resolve().parents[1];coverage=[];tables=[];wording_pairs=[]
targets={s['source_id'] for s in map(json.loads,(root/'manifests/released_fact_evals/sources.jsonl').read_text().splitlines()) if s['source_id'].startswith('rf-fictionalqa-')}
meta_path=root/'manifests/natural_axes/provenance.jsonl';meta={m['source_id']:m for m in map(json.loads,meta_path.read_text().splitlines())} if meta_path.exists() else {}
def interval(groups):
 values=np.array([sum(x)/len(x) for x in groups.values()]);rng=np.random.default_rng(20261118);means=values[rng.integers(0,len(values),(2000,len(values)))].mean(1)
 return dict(contexts=len(values),context_macro_mean=float(values.mean()),ci95=np.quantile(means,[.025,.975]).tolist())
for scope in ['natural_axes','natural_wording','natural_preservation']:
 manifest=root/'manifests'/scope
 for method in ['ga','d2l','lift']:
  states=collections.Counter();groups=collections.defaultdict(lambda:collections.defaultdict(list));processed=0;expected=0;scored=0;matched={};unavailable=0
  for shard in sorted((manifest/'shards').glob('*')):
   cfg=json.loads((shard/'config.json').read_text());expected+=cfg['scheduled_reads'];status_path=root/f'reports/{scope}/{method}-{shard.name}.json'
   if not status_path.exists():states['not_started']+=1;continue
   status=json.loads(status_path.read_text());states[status['status']]+=1;processed+=status.get('completed_predictions',0)
   path=root/'results'/scope/status['run_id']/'scores.jsonl'
   if not path.exists():continue
   qs={q['question_id']:q for q in map(json.loads,(shard/'evaluation.jsonl').read_text().splitlines())}
   for row in map(json.loads,path.read_text().splitlines()):
    scored+=1;q=qs[row['question_id']];sid=row['source_id'];condition=row['condition']
    if scope=='natural_axes':
     m=meta[sid]
     if m['target_document'] not in targets:continue
     setting=m['kind'];metric='acc';value=row.get(metric)
    elif scope=='natural_wording':
     setting=q['question_form'];metric='acc';value=row.get(metric);matched[q['paired_question_id'],setting,condition]=(row['family_id'],value)
    else:setting=row['dataset'];metric=row['metric'];value=row.get('score')
    if value is None:unavailable+=1;continue
    groups[setting,condition,metric][row['family_id']].append(value)
  coverage.append(dict(scope=scope,method=method,states=dict(states),expected_scheduled_reads=expected,successful_predictions=processed,scored_rows=scored,unavailable_scores=unavailable))
  for (setting,condition,metric),families in groups.items():
   tables.append(dict(scope=scope,method=method,setting=setting,condition=condition,metric=metric,**interval(families),questions_or_repeated_probes=sum(map(len,families.values())),partial=bool(states['not_started'] or states['running'] or states['failed']),interval_note='Context-only bootstrap. For preservation, descriptive only; crossed question/context intervals are still required.'))
  if scope=='natural_wording':
   paired=collections.defaultdict(lambda:collections.defaultdict(list))
   for (qid,form,c),(family,value) in matched.items():
    if form=='alternate' and (qid,'original',c) in matched:
     _,old=matched[qid,'original',c];paired[c][family].append(value-old)
   for c,groups in paired.items():wording_pairs.append(dict(method=method,condition=c,paired_questions=sum(map(len,groups.values())),**interval(groups)))
composition=[]
for method in ['ga','d2l','lift']:
 for split,count in [('dev',8),('test',64)]:
  states=collections.Counter()
  for i in range(count):
   path=root/f'reports/natural_axes/composition/{split}/{method}/{i:03d}.json';states[json.loads(path.read_text())['status'] if path.exists() else 'not_started']+=1
  composition.append(dict(method=method,split=split,expected_target_events=count,states=dict(states)))
report=dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),coverage=coverage,table=tables,wording_paired_differences=wording_pairs,composition_coverage=composition,limitations=['All partial results explicitly provisional.','Preservation uncertainty must cross resample questions and contexts; descriptive context-only intervals are not final preservation claims.','Context packing varies document count, not exact fact count.','End-to-end cost accounting and native partition-robustness replacements are not complete.'])
write_json(root/'reports/natural_replacement_summary.json',report)
lines=['Natural benchmark replacement coverage',report['updated_utc'],'']
for c in coverage:lines.append(f"{c['scope']} {c['method']}: {c['successful_predictions']}/{c['expected_scheduled_reads']} successful reads; {c['states']}")
lines.extend(['','Composition:']+[str(x) for x in composition]+['','Remaining limitations:']+report['limitations']);(root/'reports/natural_replacement_summary.txt').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
