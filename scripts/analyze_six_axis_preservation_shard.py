"""Score frozen round shards with official natural metrics and declared derivatives."""
import argparse,ast,collections,json,re,string,importlib.util
from pathlib import Path
from memory_study.core import *
from memory_study.evaluation.metrics import structured_score,paired_cluster_interval
from memory_study.evaluation.recognition import selected_option
from grade_school_math.dataset import extract_answer
from instruction_following_eval.evaluation_lib import InputExample,test_instruction_following_strict,test_instruction_following_loose
from memory_study.evaluation.gsm8k_audit import OfficialGSM8KScorers

p=argparse.ArgumentParser();p.add_argument('--method',required=True);p.add_argument('--shard',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];study=root/'manifests/six_axis/preservation/shards'/f'{a.shard:04d}';status=json.loads((root/f'reports/six_axis/preservation/{a.method}-{a.shard:04d}.json').read_text());out=root/'results/six_axis/preservation'/status['run_id']
if status['status'] not in ['ok','completed_with_failures']:raise ValueError('Incomplete shard')
spec=importlib.util.spec_from_file_location('official_qasper',root/'third_party/qasper_evaluator/qasper_evaluator.py');qasper=importlib.util.module_from_spec(spec);spec.loader.exec_module(qasper)
path=root/'third_party/longbench/LongBench/metrics.py';tree=ast.parse(path.read_text());ns={'re':re,'string':string,'Counter':collections.Counter};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'normalize_answer','f1_score','qa_f1_score'}],type_ignores=[]),str(path),'exec'),ns)
def load(name):return [json.loads(l) for l in (study/name).read_text().splitlines()]
qs={q['question_id']:q for q in load('evaluation.jsonl')};choices={q['question_id']:q for q in load('choice_gold.jsonl')};scores=[]
gsm8k_scorers=OfficialGSM8KScorers(root)
write_json(out/'gsm8k_scoring_provenance.json',gsm8k_scorers.provenance)
for r in [json.loads(l) for l in (out/'predictions.jsonl').read_text().splitlines()]:
 q=qs[r['question_id']];v={k:r[k] for k in ['run_id','method','condition','source_id','family_id','question_id','dataset','variant','resource_status','read_id','retrieval_budget','retriever']};v.update(answer_type=q['answer_type'],score=None)
 if r['resource_status'] not in ['not_applicable','unsupported']:
  if r['variant']=='choice':
   c=choices[r['question_id']];index=selected_option(r['raw_output'],c['options']);v.update(score=float(index is not None and index==ord(c['correct_letter'])-65),selected_index=index,strict_letter_correct=float(r['raw_output'].strip()==c['correct_letter']),parsing_status='ok' if index is not None else 'invalid_output',metric='recognition_accuracy')
  elif q['dataset']=='synthetic':v.update(structured_score(r['raw_output'],q['gold'],q['answer_type']));v.update(score=v['exact_match'],metric='exact_match')
  elif q['dataset']=='mmlu_pro':v.update(score=float(r['raw_output'].strip()==q['answers'][0]),metric='constrained_letter_accuracy',probe_id=q['probe_id'],category=q['category'])
  elif q['dataset']=='gsm8k':
   diagnostics=gsm8k_scorers.score(r['raw_output'],q['answers'][0],r['resource_status'])
   v.update(score=float(diagnostics['original_strict']),metric='official_final_answer_exact_match',probe_id=q['probe_id'],gsm8k_extraction=diagnostics)
  elif q['dataset']=='ifeval':
   example=InputExample(**q['ifeval_input']);responses={example.prompt:r['raw_output']};strict=test_instruction_following_strict(example,responses);loose=test_instruction_following_loose(example,responses)
   v.update(score=float(strict.follow_all_instructions),metric='official_ifeval_prompt_strict',probe_id=q['probe_id'],prompt_level_loose=float(loose.follow_all_instructions),instruction_strict=strict.follow_instruction_list,instruction_loose=loose.follow_instruction_list)
  else:v.update(score=max((qasper.token_f1_score if q['dataset']=='qasper' else ns['qa_f1_score'])(r['raw_output'],g) for g in q['answers']),metric='answer_f1')
  if r['resource_status']!='ok':v['score']=0.
 if 'gold_answer_nll_mean' in r:v['gold_answer_nll_mean']=r['gold_answer_nll_mean']
 scores.append(v)
(out/'scores.jsonl').write_text(''.join(json.dumps(s,sort_keys=True)+'\n' for s in scores));groups=collections.defaultdict(list)
for s in scores:groups[s['dataset'],s['answer_type'],s['variant'],s['condition'],s['retrieval_budget']].append(s)
table=[]
for k,rows in groups.items():
 available=[s for s in rows if s['score'] is not None];table.append(dict(zip(['dataset','answer_type','variant','condition','retrieval_budget'],k))|{'n':len(available),'unavailable':len(rows)-len(available),'score':sum(s['score'] for s in available)/len(available) if available else None,'invalid':sum(s.get('parsing_status')=='invalid_output' for s in available),'failed':sum(s['resource_status']!='ok' for s in available)})
write_json(out/'analysis.json',{'scope':'analysis_round1','shard':a.shard,'method':a.method,'table':table,'scorers':{'qasper':file_hash(root/'third_party/qasper_evaluator/qasper_evaluator.py'),'longbench':file_hash(path),'recognition':file_hash(root/'src/memory_study/evaluation/recognition.py')},'family_intervals':'Computed across all completed shards in the round aggregator, not falsely pooled per-shard intervals.'});print(a.method,a.shard,len(scores))
