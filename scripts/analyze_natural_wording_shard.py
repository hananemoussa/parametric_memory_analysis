"""Score released benchmark predictions with pinned upstream metric functions."""
import argparse,collections,json
from pathlib import Path
from memory_study.core import write_json,file_hash
from memory_study.evaluation.released_facts import generation_metrics,choice_metrics
p=argparse.ArgumentParser();p.add_argument('--method',required=True);p.add_argument('--shard',type=int,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1]
study=root/'manifests/natural_wording/shards'/f'{a.shard:03d}'
report=json.loads((root/f'reports/natural_wording/{a.method}-{a.shard:03d}.json').read_text());out=root/'results/natural_wording'/report['run_id']
qs={q['question_id']:q for q in map(json.loads,(study/'evaluation.jsonl').read_text().splitlines())}
rows=list(map(json.loads,(out/'predictions.jsonl').read_text().splitlines()));scores=[];groups=collections.defaultdict(list)
for r in rows:
 q=qs[r['question_id']];v={k:r[k] for k in ['source_id','family_id','question_id','dataset','variant','condition','resource_status']};v['method']=a.method
 if r['variant']=='multiple_choice':
  metrics=choice_metrics(q['options'],q['target_idx'],r['candidate_log_likelihoods']) if r['resource_status']=='ok' else {'acc':0.,'acc_norm':0.}
 else:
  metrics=generation_metrics(r['raw_output'],q['gold']) if r['resource_status']=='ok' else {'exact_match':0.,'answer_f1':0.}
  if r['resource_status']=='ok':metrics['gold_answer_nll_mean']=r['gold_answer_nll_mean']
 v.update(metrics);v['blind_sub_thresh_ex_dedup']=q.get('blind_sub_thresh_ex_dedup',False) and q.get('question_form')=='original';scores.append(v)
 for metric,value in metrics.items():
  for subset in ['all']+(['blind_sub_thresh_ex_dedup'] if v['blind_sub_thresh_ex_dedup'] else []):groups[q['dataset'],r['variant'],r['condition'],metric,subset].append(value)
(out/'scores.jsonl').write_text(''.join(json.dumps(v,sort_keys=True)+'\n' for v in scores))
table=[dict(zip(['dataset','variant','condition','metric','subset'],key))|{'n':len(values),'mean':sum(values)/len(values)} for key,values in groups.items()]
write_json(out/'analysis.json',{'method':a.method,'shard':a.shard,'table':table,'failures':sum(r['resource_status']!='ok' for r in rows),'scorers':{str(f.relative_to(root)):file_hash(f) for f in [root/'third_party/biocite/utils/qa_eval.py',root/'third_party/biocite/utils/eval.py',root/'third_party/lm_eval/lm_eval/api/task.py',root/'src/memory_study/evaluation/released_facts.py']},'controlled_pairing':'Alternate wordings retain original choices. Authors blind-score subset applies only to original questions; alternate conditions have no released blind-score grade.','analysis_script_sha256':file_hash(__file__),'note':'Failure-inclusive accuracy/F1; NLL only available successful rows; intervals must cluster by context/event across shards.'})
print(a.method,a.shard,len(rows),'scored')
