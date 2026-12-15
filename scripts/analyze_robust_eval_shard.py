"""Use pinned author scorers; keep quality, answerability and diagnostics separate."""
import argparse,collections,json,math,sys
from pathlib import Path
from memory_study.core import write_json,file_hash
from memory_study.evaluation.released_facts import generation_metrics,choice_metrics
p=argparse.ArgumentParser();p.add_argument('--method',required=True);p.add_argument('--shard',type=int,required=True);p.add_argument('--seed',type=int,choices=[42,43,44],default=42);a=p.parse_args();root=Path(__file__).resolve().parents[1]
label=a.method if a.seed==42 else f'{a.method}-seed{a.seed}'
sys.path.insert(0,str(root/'third_party/musique'))
from metrics.answer import AnswerMetric
from metrics.group_answer_sufficiency import GroupAnswerSufficiencyMetric
study=root/'manifests/robust_evals/shards'/f'{a.shard:03d}';report=json.loads((root/f'reports/robust_evals/{label}-{a.shard:03d}.json').read_text());out=root/'results/robust_evals'/report['run_id']
qs={q['question_id']:q for q in map(json.loads,(study/'evaluation.jsonl').read_text().splitlines())};rows=list(map(json.loads,(out/'predictions.jsonl').read_text().splitlines()));scores=[]
for row in rows:
 q=qs[row['question_id']]
 if row['resource_status'] in ('unsupported','not_applicable'):continue
 v={k:row[k] for k in ['source_id','family_id','question_id','dataset','variant','condition','resource_status']};v['method']=a.method;v['seed']=a.seed
 v.update({k:q[k] for k in ['study_task','prompt_form','base_question_id','probe','version','changed','old_target_idx','target_idx','paired_question_id','official_id','answerable','hop_index','hops'] if k in q});v['raw_output']=row.get('raw_output','')
 if row['variant']=='multiple_choice':
  if row['resource_status']=='ok':
   ll=row['candidate_log_likelihoods'];v.update(choice_metrics(q['options'],q['target_idx'],ll));v['choice_index']=max(range(len(ll)),key=ll.__getitem__);v['candidate_log_likelihoods']=ll
   logz=max(ll)+math.log(sum(math.exp(x-max(ll)) for x in ll));v['correct_choice_log_probability']=ll[q['target_idx']]-logz
   if q.get('probe')=='sufficiency':v['predicted_answerable']=v['choice_index']==0;v['answerability_log_odds']=ll[0]-ll[1]
  else:
   v.update(acc=0.,acc_norm=0.,choice_index=None)
   if q.get('probe')=='sufficiency':v['predicted_answerable']=-1
 elif q['dataset']=='musique':
  metric=AnswerMetric();metric(row.get('raw_output',''),q['answers']);em,f1=metric.get_metric();v.update(exact_match=em if row['resource_status']=='ok' else 0.,answer_f1=f1 if row['resource_status']=='ok' else 0.)
  v['quality_score_applicable']=bool(q['answerable'])
 else:v.update(generation_metrics(row['raw_output'],q['gold']) if row['resource_status']=='ok' else {'exact_match':0.,'answer_f1':0.})
 for k in ['generated_tokens','output_limit_hit','generation_seconds','diagnostic_likelihood_seconds','gold_answer_nll_mean']:
  if k in row:v[k]=row[k]
 scores.append(v)
(out/'scores.jsonl').write_text(''.join(json.dumps(v,sort_keys=True)+'\n' for v in scores))
# Every MuSiQue pair lies inside one shard. Compute the exact authors' joint metric.
lookup={(s['source_id'],s.get('probe'),s['prompt_form'],s['condition']):s for s in scores if s['dataset']=='musique' and s.get('probe') in ('main','sufficiency')};joint=[]
for form in ['memory_title','longbench']:
 for condition in ['B','M0','P','W','C']:
  metric=GroupAnswerSufficiencyMetric();n=0
  for q in qs.values():
   if q['dataset']!='musique' or q.get('probe')!='main' or q['prompt_form']!=form:continue
   ans=lookup[q['source_id'],'main',form,condition];suff=lookup[q['source_id'],'sufficiency','sufficiency',condition]
   metric(ans['raw_output'] if ans['resource_status']=='ok' else '',q['answers'],suff['predicted_answerable'],q['answerable'],q['official_id']);n+=1
  if n:joint.append(dict(prompt_form=form,condition=condition,question_groups=n//2,**metric.get_metric()))
write_json(out/'analysis.json',{'method':a.method,'shard':a.shard,'scheduled_rows':len(scores),'failed_rows':sum(r['resource_status'] not in ('ok','not_applicable','unsupported') for r in rows),'unavailable_rows':sum(r['resource_status'] in ('not_applicable','unsupported') for r in rows),'musique_official_group_answer_sufficiency':joint,'scorers':{str(p.relative_to(root)):file_hash(p) for p in [Path(__file__),root/'third_party/musique/metrics/answer.py',root/'third_party/musique/metrics/group_answer_sufficiency.py',root/'third_party/musique/metrics/group.py',root/'src/memory_study/evaluation/released_facts.py']},'notes':['No best-prompt selection.','MuSiQue answer quality is interpreted on answerable contexts only; evidence-sufficiency and paired joint quality are separate.','Unanswerable predictions that fail operationally are never credited as successful abstention.','Character-normalized MC score is secondary; restricted-choice log probability is a diagnostic, not calibrated confidence.']})
print(a.method,a.shard,len(scores),'scored')
