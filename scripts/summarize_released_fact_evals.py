"""Summarize available new results without treating missing jobs as completed."""
import collections,datetime,json
from pathlib import Path
import numpy as np
from memory_study.core import write_json
root=Path(__file__).resolve().parents[1];tables=[];coverage=[]
for method in ['ga','d2l','lift']:
 rows=[];states=collections.Counter()
 for shard in range(16):
  path=root/f'reports/released_fact_evals/{method}-{shard:03d}.json'
  if not path.exists():states['not_started']+=1;continue
  report=json.loads(path.read_text());states[report['status']]+=1
  result=root/'results/released_fact_evals'/report['run_id']/'scores.jsonl'
  if result.exists():rows.extend(map(json.loads,result.read_text().splitlines()))
 coverage.append(dict(method=method,expected_shards=16,states=dict(states),scored_rows=len(rows),expected_rows=4495))
 groups=collections.defaultdict(list)
 for row in rows:
  for metric in ['exact_match','answer_f1','gold_answer_nll_mean','acc','acc_norm']:
   if metric not in row:continue
   for subset in ['all']+(['blind_sub_thresh_ex_dedup'] if row['blind_sub_thresh_ex_dedup'] else []):groups[row['dataset'],row['variant'],row['condition'],metric,subset].append(row)
 for key,values in groups.items():
  metric=key[3];by_context=collections.defaultdict(list)
  for row in values:by_context[row['family_id']].append(row[metric])
  sums=np.array([sum(v) for v in by_context.values()]);counts=np.array([len(v) for v in by_context.values()]);rng=np.random.default_rng(20261117)
  bootstrap=rng.integers(0,len(sums),size=(2000,len(sums)));means=sums[bootstrap].sum(1)/counts[bootstrap].sum(1)
  tables.append(dict(zip(['dataset','variant','condition','metric','subset'],key))|dict(method=method,contexts=len(sums),questions=len(values),question_weighted_mean=float(sums.sum()/counts.sum()),context_macro_mean=float((sums/counts).mean()),context_bootstrap_ci95=np.quantile(means,[.025,.975]).tolist(),failed_questions=sum(v['resource_status']!='ok' for v in values)))
complete=all(c['scored_rows']==c['expected_rows'] for c in coverage)
report=dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='processed' if complete else 'in_progress',coverage=coverage,table=tables,counts=json.loads((root/'manifests/released_fact_evals/selection.json').read_text()),limitations=['BioCite contexts are 17–98 tokens and FictionalQA documents 706–1379 tokens; this tests retention, not long-context scaling.','BioCite source-only writing and QA assessment are our memory protocol, not the original attribution experiment.','FictionalQA uses the authors March2026 improved MCQ release with Mistral chat framing.','LIFT generates training QA from source text using the unchanged official recipe; benchmark QA never reaches a writer.','NLL averages exclude failed reads; quality accuracy/F1 includes failed reads as zero.'])
write_json(root/'reports/released_fact_evals/summary.json',report)
lines=['Released benchmark evaluations',report['updated_utc'],report['status'],'BioCite: 64 contexts, 259 questions. FictionalQA: 64 documents, 320 questions (170 in the released blind-score subset).','']
for c in coverage:lines.append(f"{c['method']}: {c['scored_rows']}/4495 scored rows; {c['states']}")
lines.extend(['','Results (only available scored rows; denominators shown):'])
for r in tables:
 if r['subset']=='all' and r['metric'] in ['exact_match','acc','acc_norm']:lines.append(f"{r['method']} {r['dataset']} {r['condition']} {r['metric']}: {r['question_weighted_mean']:.4f} ({r['questions']} questions / {r['contexts']} contexts)")
lines.extend(['','Limitations:']+report['limitations']);(root/'reports/released_fact_evals/summary.txt').write_text('\n'.join(lines)+'\n')
print(json.dumps(coverage,indent=2))
