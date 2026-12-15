"""Score saved predictions with pinned official natural-QA functions."""
import argparse,ast,collections,json,re,string,importlib.util
from pathlib import Path
from memory_study.core import *
from memory_study.evaluation.metrics import structured_score
p=argparse.ArgumentParser();p.add_argument('--method',choices=['ga','d2l','lift','d2l_static'],required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1]
status=json.loads((root/f'reports/stage1_{a.method}.json').read_text());out=root/'results'/status['run_id']
if status['status'] not in ['ok','completed_with_failures']:raise ValueError('Run is not complete')
spec=importlib.util.spec_from_file_location('official_qasper',root/'third_party/qasper_evaluator/qasper_evaluator.py');qasper=importlib.util.module_from_spec(spec);spec.loader.exec_module(qasper)
# Compile only the unmodified English QA functions from the pinned official file.
# This avoids importing unused Chinese/ROUGE dependencies in every writer environment.
path=root/'third_party/longbench/LongBench/metrics.py';tree=ast.parse(path.read_text());names={'normalize_answer','f1_score','qa_f1_score'}
selected=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[])
ns={'re':re,'string':string,'Counter':collections.Counter};exec(compile(selected,str(path),'exec'),ns)
assert ns['qa_f1_score']('The red fox','red fox')==1 and qasper.token_f1_score('The red fox','red fox')==1
qs={q['question_id']:q for q in [json.loads(l) for l in (root/'manifests/stage1_evaluation.jsonl').read_text().splitlines()]}
choices={q['question_id']:q for q in [json.loads(l) for l in (root/'manifests/stage1_choice_gold.jsonl').read_text().splitlines()]}
rows=[json.loads(l) for l in (out/'predictions.jsonl').read_text().splitlines()];scores=[]
for r in rows:
 q=qs[r['question_id']];v={k:r[k] for k in ['run_id','method','condition','source_id','family_id','question_id','dataset','variant','resource_status','read_id']};v['answer_type']=q['answer_type'];v['metric']='choice_accuracy' if r['variant']=='choice' else 'exact_match' if q['dataset']=='synthetic' else 'answer_f1';v['score']=None
 if r['resource_status']!='not_applicable':
  if r['variant']=='choice':
   text=r['raw_output'].strip();v.update(score=float(text==choices[q['question_id']]['correct_letter']),parsing_status='ok' if re.fullmatch('[A-H]',text) else 'invalid_output')
  elif q['dataset']=='synthetic':
   v.update(structured_score(r['raw_output'],q['gold'],q['answer_type']));v['score']=v['exact_match']
  else:
   f=qasper.token_f1_score if q['dataset']=='qasper' else ns['qa_f1_score'];v['score']=max(f(r['raw_output'],gold) for gold in q['answers'])
  if r['resource_status']!='ok':v['score']=0
 if 'gold_answer_nll_mean' in r:v['gold_answer_nll_mean']=r['gold_answer_nll_mean']
 scores.append(v)
(out/'scores.jsonl').write_text(''.join(json.dumps(v,sort_keys=True)+'\n' for v in scores))
groups=collections.defaultdict(list)
for s in scores:groups[s['dataset'],s['answer_type'],s['variant'],s['condition'],s['metric']].append(s)
table=[]
for key,group in sorted(groups.items()):
 eligible=[s for s in group if s['score'] is not None];nll=[s['gold_answer_nll_mean'] for s in eligible if 'gold_answer_nll_mean' in s]
 table.append(dict(zip(['dataset','answer_type','variant','condition','metric'],key))|{'n':len(eligible),'unavailable':len(group)-len(eligible),'score':sum(s['score'] for s in eligible)/len(eligible) if eligible else None,'failed':sum(s['resource_status']!='ok' for s in eligible),'invalid':sum(s.get('parsing_status')=='invalid_output' for s in eligible),'gold_answer_nll_mean':sum(nll)/len(nll) if nll else None})
from memory_study.evaluation.metrics import paired_cluster_interval
contrasts=[]
lookup={(s['question_id'],s['variant'],s['condition']):s for s in scores}
for dataset,answer_type,variant in sorted({(s['dataset'],s['answer_type'],s['variant']) for s in scores}):
 for positive,reference in [('P','M0'),('P','W'),('H','R'),('R','B'),('C','B')]:
  pairs=collections.defaultdict(list)
  for s in scores:
   if (s['dataset'],s['answer_type'],s['variant'],s['condition'])!=(dataset,answer_type,variant,positive) or s['score'] is None:continue
   other=lookup.get((s['question_id'],variant,reference))
   if other is not None and other['score'] is not None:pairs[s['family_id']].append(s['score']-other['score'])
  if pairs:contrasts.append({'dataset':dataset,'answer_type':answer_type,'variant':variant,'contrast':positive+'-'+reference,**paired_cluster_interval(pairs)})
write_json(root/f'reports/stage1_{a.method}_contrasts.json',{'contrasts':contrasts,'caution':'Development pilot has only four synthetic and two families per natural task; intervals are descriptive.'})
write_json(root/f'reports/stage1_{a.method}_analysis.json',{'run_id':status['run_id'],'scope':'eight-source development pilot, not test-set conclusions','table':table,'scorer_hashes':{'qasper':file_hash(root/'third_party/qasper_evaluator/qasper_evaluator.py'),'longbench':file_hash(path)},'status_counts':dict(collections.Counter(r['resource_status'] for r in rows))})
lines=[f'# Stage 1 {a.method}: eight development sources','', 'These are development measurements. The three-method comparison is complete only after every method finishes.','', '| Dataset | Answer | Variant | Condition | Metric | N | Score | Failed |','|---|---|---|---|---|---:|---:|---:|']
for t in table:lines.append('| '+' | '.join(str(t[k]) if k!='score' or t[k] is None else f'{t[k]:.4f}' for k in ['dataset','answer_type','variant','condition','metric','n','score','failed'])+' |')
(root/f'reports/stage1_{a.method}_results.md').write_text('\n'.join(lines)+'\n');print(json.dumps({'run_id':status['run_id'],'rows':len(rows),'table_rows':len(table)}))
if a.method=='lift':
 # Post-hoc only: no generation or training is invoked here, and unconditional scores above stay primary.
 coverage=[]
 for q in qs.values():
  if q['dataset']!='synthetic' or q['answer_type']!='value':continue
  record=json.loads((root/'artifacts/lift_handles'/f"{q['source_id']}.json").read_text());MemoryHandle(**record['handle']).verify()
  qa=[pair for line in Path(record['qa_cache']).read_text().splitlines() for pair in json.loads(line)['qa_list']]
  identifier=re.search(r'registry entry ([A-Z0-9]+)',q['question']).group(1)
  values=[i for i,pair in enumerate(qa) if q['gold'] in pair['answer']]
  linked=[i for i in values if identifier in qa[i]['question']+' '+qa[i]['answer']]
  coverage.append({'question_id':q['question_id'],'source_id':q['source_id'],'record_index':q['record_index'],'value_in_answer':bool(values),'identifier_and_value_same_pair':bool(linked),'answer_matches':values,'linked_matches':linked})
 write_json(root/'reports/stage1_lift_training_coverage.json',{'post_hoc':True,'coverage':coverage,'interpretation':'Literal occurrence diagnostics; linked pairs require semantic inspection. No QA filtering or regeneration; unconditional performance remains primary.'})
