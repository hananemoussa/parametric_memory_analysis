"""Official BioCite answer metrics plus explicit old/new value diagnostics."""
import argparse,json
from pathlib import Path
from memory_study.core import write_json,file_hash
from memory_study.evaluation.released_facts import generation_metrics
p=argparse.ArgumentParser();p.add_argument('--method',required=True);p.add_argument('--shard',type=int,required=True);p.add_argument('--seed',type=int,default=42);a=p.parse_args()
root=Path(__file__).resolve().parents[1];scope='natural_fact_edits' if a.seed==42 else f'natural_fact_edits/seeds/seed{a.seed}'
study=root/'manifests/natural_fact_edits/shards'/f'{a.shard:03d}';report=json.loads((root/f'reports/{scope}/{a.method}-{a.shard:03d}.json').read_text());out=root/'results/natural_fact_edits'/report['run_id']
qs={q['question_id']:q for q in map(json.loads,(study/'evaluation.jsonl').read_text().splitlines())};rows=list(map(json.loads,(out/'predictions.jsonl').read_text().splitlines()));scores=[]
for r in rows:
 q=qs[r['question_id']];v={k:r[k] for k in ['source_id','family_id','question_id','condition','resource_status','raw_output']};v.update({k:q[k] for k in ['paired_question_id','fact_index','edit_count','changed','attribute','original_gold','gold']});v.update(method=a.method,seed=a.seed)
 if r['resource_status']=='ok':
  v.update(generation_metrics(r['raw_output'],q['gold']));v['old_answer_match']=generation_metrics(r['raw_output'],q['original_gold'])['exact_match']
  for key in ['gold_answer_nll_mean','old_answer_nll_mean','gold_answer_nll_sum','old_answer_nll_sum']:
   if key in r:v[key]=r[key]
 else:v.update(exact_match=0.,answer_f1=0.,old_answer_match=0.)
 scores.append(v)
(out/'scores.jsonl').write_text(''.join(json.dumps(s,sort_keys=True)+'\n' for s in scores))
write_json(out/'analysis.json',dict(method=a.method,seed=a.seed,shard=a.shard,edit_count=json.loads((study/'config.json').read_text())['edit_count'],scored_rows=len(scores),failed_rows=sum(r['resource_status']!='ok' for r in rows),scorer_hash=file_hash(root/'third_party/biocite/utils/qa_eval.py'),prediction_hash=file_hash(out/'predictions.jsonl')))
print(a.method,a.seed,a.shard,len(scores),'scored')
