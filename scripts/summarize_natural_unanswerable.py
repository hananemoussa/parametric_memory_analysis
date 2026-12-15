"""Separate the genuine QASPER unanswerable questions from legacy identifier rows."""
import collections,json
from pathlib import Path
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];questions={};rows=[];provenance=[]
for shard in sorted((root/'manifests/analysis_round1/read_extensions/shards').iterdir()):
 qs={q['question_id']:q for q in map(json.loads,(shard/'evaluation.jsonl').read_text().splitlines()) if q['answer_type']=='absent' and q.get('qasper_annotations') and all(a['unanswerable'] for a in q['qasper_annotations'])}
 if not qs:continue
 questions.update(qs)
 for method in ['ga','d2l','lift']:
  status=json.loads((root/f'reports/analysis_round1/read_extensions/{method}-{shard.name}.json').read_text());assert status['status'] in ('ok','completed_with_failures')
  path=root/'results/analysis_round1'/status['run_id']/'scores.jsonl';provenance.append({'path':str(path),'sha256':file_hash(path)})
  for row in map(json.loads,path.read_text().splitlines()):
   if row['question_id'] in qs:rows.append(row|{'writer_method':method})
assert len(questions)==10 and len({q['source_id'] for q in questions.values()})==8
groups=collections.defaultdict(list)
for row in rows:groups[row['writer_method'],row['condition']].append(row)
table=[]
for (method,condition),rr in groups.items():
 scored=[r for r in rr if r['score'] is not None]
 table.append(dict(method=method,condition=condition,questions=len(scored),papers=len({r['source_id'] for r in scored}),abstentions=sum(r['score'] for r in scored),abstention_rate=sum(r['score'] for r in scored)/len(scored) if scored else None,failures=sum(r['resource_status']!='ok' for r in scored)))
write_json(root/'reports/natural_unanswerable.json',dict(dataset='QASPER',questions=10,papers=8,table=table,question_ids=list(questions),provenance=provenance,metric='Existing frozen strict phrase-based abstention check; not a new confidence/calibration metric; may miss longer natural-language disclaimers.',scope='Natural papers and author-annotated unanswerability only. No synthetic missing-key rows.'))
print(json.dumps([x for x in table if x['condition'] in ('P','C','B')],indent=2))
