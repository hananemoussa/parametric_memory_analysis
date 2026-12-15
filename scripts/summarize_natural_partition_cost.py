"""Paired boundary results and measured cost components, without end-to-end claims."""
import collections,datetime,json
from pathlib import Path
from memory_study.core import write_json
from memory_study.analysis.robustness import cluster_summary
root=Path(__file__).resolve().parents[1];meta={x['source_id']:x for x in map(json.loads,(root/'manifests/natural_axes/provenance.jsonl').read_text().splitlines())};targets={s['source_id'] for s in map(json.loads,(root/'manifests/released_fact_evals/sources.jsonl').read_text().splitlines()) if s['source_id'].startswith('rf-fictionalqa-')};native={};costs=[];coverage=[]
for method in ['ga','d2l','lift']:
 g=collections.defaultdict(lambda:collections.defaultdict(list));seen=set()
 for status_path in sorted((root/'reports/natural_axes').glob(method+'-[0-9][0-9][0-9].json')):
  status=json.loads(status_path.read_text());out=root/'results/natural_axes'/status['run_id'];score=out/'scores.jsonl'
  if score.exists():
   for row in map(json.loads,score.read_text().splitlines()):
    if row['condition']=='P' and row['variant']=='multiple_choice':native[method,row['question_id']]=row
  shard=root/f"manifests/natural_axes/shards/{status['shard']:03d}"
  for source in map(json.loads,(shard/'sources.jsonl').read_text().splitlines()):
   sid=source['source_id'];m=meta[sid]
   if m['target_document'] not in targets:continue
   pointer=root/'artifacts/lift_handles'/f'{sid}.json' if method=='lift' else out/f'write-{sid}.json'
   if not pointer.exists():continue
   pointer=json.loads(pointer.read_text())
   if 'handle' not in pointer:continue
   h=pointer['handle'];assert h['source_id']==sid
   if (sid,h['artifact_hash']) in seen:continue
   seen.add((sid,h['artifact_hash']));record=json.loads((Path(h['artifact_path']).parent/'record.json').read_text())
   for k in ['serialized_bytes','statistics_bytes','write_inference_seconds','write_total_seconds','training_seconds_cached_qa','load_and_training_seconds','teacher_generation_seconds','peak_allocated_bytes']:
    if k in record:g[m['kind'],k][source['family_id']].append(record[k])
 for (setting,metric),values in g.items():costs.append(dict(method=method,setting=setting,metric=metric,**cluster_summary(values)))
 coverage.append(dict(method=method,available_source_memories=len(seen)))
boundary=[];boundary_coverage=[]
for method in ['ga','d2l']:
 groups=collections.defaultdict(lambda:collections.defaultdict(list));states=collections.Counter();matched=0;failures=0
 for i in range(16):
  p=root/f'reports/natural_partitions/{method}-{i:03d}.json'
  if not p.exists():states['not_started']+=1;continue
  report=json.loads(p.read_text());states[report['status']]+=1;p=root/'results/natural_partitions'/report['run_id']/'scores.jsonl'
  if not p.exists():continue
  for row in map(json.loads,p.read_text().splitlines()):
   ref=native.get((method,row['question_id']))
   if not ref:continue
   assert row['source_id']==ref['source_id'];matched+=1;failures+=int(row['resource_status']!='ok' or ref['resource_status']!='ok');family=row['family_id']
   groups['native_accuracy'][family].append(ref['acc']);groups['shifted_accuracy'][family].append(row['acc']);groups['shifted_minus_native'][family].append(row['acc']-ref['acc'])
 for metric,g in groups.items():boundary.append(dict(method=method,metric=metric,**cluster_summary(g)))
 boundary_coverage.append(dict(method=method,states=dict(states),matched_questions=matched,expected_questions=320,paired_questions_with_failure=failures))
write_json(root/'reports/natural_partition_cost_summary.json',dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),boundary=boundary,boundary_coverage=boundary_coverage,cost_components=costs,cost_coverage=coverage,limitations=['Component timings differ in scope; do not sum overlapping timers. Teacher timings may include source/cache accounting and are not a new exclusive allocation estimate.','End-to-end loading/activation/indexing/amortization and retry allocation remain unmeasured in this summary.','Serialized bytes and cached native statistics are separate. Rank or adapter-file bytes exclude the writer checkpoint.','Boundary comparison requires both versions scored; missing native references are not zeros.','All component results are descriptive on available completed memories; partial results may be biased by completion time.']))
print('Boundary coverage',boundary_coverage,'measured cost groups',len(costs))
