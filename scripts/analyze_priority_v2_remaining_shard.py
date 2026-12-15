"""Official lexical metrics retained; semantic correctness is a separately audited output."""
import argparse,json,ast,collections,re,string,importlib.util,os
from priority_v2_remaining_common import *
from memory_study.evaluation.released_facts import generation_metrics,choice_metrics
p=argparse.ArgumentParser();p.add_argument('--method',required=True);p.add_argument('--shard',type=int,required=True);p.add_argument('--seed',type=int,default=42);a=p.parse_args();scope=os.environ['SIX_SCOPE']
label=a.method if a.seed==42 else f'{a.method}-seed{a.seed}'
if os.environ.get('SIX_SOURCE_IDS_JSON'):label+='-partial-'+digest(sorted(json.loads(os.environ['SIX_SOURCE_IDS_JSON'])))[:12]
study=BASE/scope/'shards'/f'{a.shard:04d}';status=json.loads((ROOT/f'reports/priority_v2_remaining/{scope}/{label}-{a.shard:04d}.json').read_text());out=ROOT/f'results/priority_v2_remaining/{scope}'/status['run_id']
qs={q['question_id']:q for q in rows(study/'evaluation.jsonl')}
spec=importlib.util.spec_from_file_location('qasper',ROOT/'third_party/qasper_evaluator/qasper_evaluator.py');qasper=importlib.util.module_from_spec(spec);spec.loader.exec_module(qasper)
path=ROOT/'third_party/longbench/LongBench/metrics.py';tree=ast.parse(path.read_text());ns={'re':re,'string':string,'Counter':collections.Counter};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'normalize_answer','f1_score','qa_f1_score'}],type_ignores=[]),str(path),'exec'),ns)
import sys
sys.path.insert(0,str(ROOT/'third_party/musique'))
from metrics.answer import AnswerMetric
scores=[]
for r in rows(out/'predictions.jsonl'):
 q=qs[r['question_id']];x=r|{k:q[k] for k in ['study_task','probe','version','pair_id','paired_question_id','changed','old_gold','queried_fact_count','block_count','added_distractor_tokens','evidence_position'] if k in q};x['method']=a.method
 x.update({k:q[k] for k in ['study_task','axis_item_id','hierarchy','coarse_answer','fine_aliases','recognition','question_role','old_answer','new_answer','version'] if k in q});x['seed']=a.seed;x['answers']=q['answers'];x['question']=q['question'];x['scoring_status']='lexical_only_semantic_review_pending'
 if r['resource_status']=='unsupported':x.update(exact_match=None,answer_f1=None)
 elif r['variant']=='multiple_choice':x.update(choice_metrics(q['options'],q['target_idx'],r['candidate_log_likelihoods']) if r['resource_status']=='ok' else dict(acc=0.,acc_norm=0.))
 else:
  vals=[generation_metrics(r.get('raw_output',''),g) for g in q['answers']]
  f=(qasper.token_f1_score if q['dataset']=='qasper' else ns['qa_f1_score'])
  x.update(exact_match=max(v['exact_match'] for v in vals),answer_f1=max(f(r.get('raw_output',''),g) for g in q['answers']))
  if q['dataset']=='musique':
   metric=AnswerMetric();metric(r.get('raw_output',''),q['answers']);em,f1=metric.get_metric();x.update(exact_match=em,answer_f1=f1)
  if r['resource_status']!='ok':x.update(exact_match=0.,answer_f1=0.)
 scores.append(x)
freeze(out/'scores.jsonl',scores)
print(scope,a.method,a.shard,len(scores),'lexical scores; semantic review remains separate')
