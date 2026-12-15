"""Live coverage, before/after counts, and failure-inclusive sensitivity summaries."""
import collections,datetime,json
from pathlib import Path
from memory_study.core import write_json
from memory_study.analysis.natural_fact_edits import paired_summary
root=Path(__file__).resolve().parents[1];coverage=[];results=[];initial=[]
for method,seed in [('ga',42),('d2l',42),('lift',42),('lift',43),('lift',44)]:
 scope='natural_fact_edits' if seed==42 else f'natural_fact_edits/seeds/seed{seed}';expected=list(range(32)) if seed==42 else [0,8,16,24];rows=[];states=collections.Counter()
 for shard in expected:
  f=root/f'reports/{scope}/{method}-{shard:03d}.json'
  if not f.exists():states['not_started']+=1;continue
  r=json.loads(f.read_text());states[r['status']]+=1;p=root/'results/natural_fact_edits'/r['run_id']/'scores.jsonl'
  if p.exists():rows.extend(map(json.loads,p.read_text().splitlines()))
 coverage.append(dict(method=method,seed=seed,expected_shards=len(expected),states=dict(states),scored_rows=len(rows),expected_rows=len(expected)*288))
 for condition in ['B','M0','P','W','C','O']:
  before=[r for r in rows if r['edit_count']==0 and r['condition']==condition]
  initial.append(dict(method=method,seed=seed,condition=condition,questions=len(before),correct=sum(int(r['exact_match']) for r in before),mean_f1=sum(r['answer_f1'] for r in before)/len(before) if before else None,failed=sum(r['resource_status']!='ok' for r in before)))
  for count in [1,2,3]:
   after=[r for r in rows if r['edit_count']==count and r['condition']==condition];paired=paired_summary(before,after)
   results.append(dict(method=method,seed=seed,condition=condition,facts_changed=count,expected_contexts=64 if seed==42 else 8,available_edited_questions=len(after),**paired))
report=dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='processed' if all(r['scored_rows']==r['expected_rows'] for r in coverage) else 'in_progress',coverage=coverage,initial_accuracy=initial,paired_results=results,interpretation='All results use fixed prespecified contexts, not selection by baseline accuracy. Conditional initially-correct subset is descriptive and method-specific. A zero denominator is unavailable, not zero success. LIFT seed repeats reuse fixed source-specific teacher QA and do not isolate teacher randomness. Contexts are short; not a long-context result.')
write_json(root/'reports/natural_fact_edits/summary.json',report)
lines=['Natural-language fact changes: 64 released BioCite contexts; six questions each.','Original, then 1/2/3 cumulative changes; all 384 question wordings fixed.',report['updated_utc'],report['status'],'']
for c in coverage:lines.append(f"{c['method']} seed{c['seed']}: {c['scored_rows']}/{c['expected_rows']} rows; {c['states']}")
lines+=['','Parametric-memory results on available paired data (counts, not percentages):']
for r in results:
 if r['condition']!='P' or not r['matched_questions']:continue
 c=r['changed_facts'];u=r['unchanged_facts'];lines.append(f"{r['method']} seed{r['seed']}, {r['facts_changed']} edits: changed facts correct {c['correct_before']} -> {c['correct_after']} / {c['questions']}; both correct {c['retained_correct']}; stale {c['old_answer_after']}; unchanged correct {u['correct_before']} -> {u['correct_after']} / {u['questions']}, lost {u['lost_correct']}, gained {u['gained_correct']}.")
lines+=['',report['interpretation']];(root/'reports/natural_fact_edits/summary.txt').write_text('\n'.join(lines)+'\n');print(json.dumps(coverage,indent=2))
