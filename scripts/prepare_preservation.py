"""Freeze reduced preservation probes and64 active memories, with no writer access to probes."""
import ast,json,collections,random,yaml
from pathlib import Path
from dataclasses import asdict
import pandas as pd
from jinja2 import Template
from transformers import AutoTokenizer
from memory_study.core import *
root=Path(__file__).resolve().parents[1];base=root/'manifests/analysis_round1';out=base/'preservation';out.mkdir(parents=True,exist_ok=True)
assets=json.loads((root/'reports/analysis_assets.json').read_text());prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
files=assets['mmlu_pro']['files'];test=pd.read_parquet(next(f['path'] for f in files if '/test-' in f['file'])).to_dict('records');val=pd.read_parquet(next(f['path'] for f in files if '/validation-' in f['file'])).to_dict('records')
# Execute the unchanged official example formatter; our constrained-letter task is explicitly a derivative.
path=root/'third_party/mmlu_pro/evaluate_from_local.py';tree=ast.parse(path.read_text());ns={'choices':list('ABCDEFGHIJKLMNOP')};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'format_cot_example','preprocess'}],type_ignores=[]),str(path),'exec'),ns);fmt=ns['format_cot_example'];test=ns['preprocess'](test);val=ns['preprocess'](val)
probes=[];dev=[];fewshot={}
for category in sorted({r['category'] for r in test}):
 rows=sorted([r for r in test if r['category']==category],key=lambda r:digest([20261113,'mmlu',int(r['question_id'])]));examples=[r for r in val if r['category']==category][:5];assert len(examples)==5;fewshot[category]=[int(r['question_id']) for r in examples]
 for r in rows[:2]:dev.append({'dataset':'mmlu_pro','question_id':int(r['question_id'])})
 for row in rows[2:9]:
  prefix='The following are multiple choice questions about '+category+'. Return only the correct answer letter.\n\n'
  for example in examples:prefix+=fmt(example,False).replace("Answer: Let's think step by step.",'Answer: '+example['answer'])+'\n\n'
  prompt=prefix+fmt(row,False).replace("Answer: Let's think step by step.",'Answer:')
  probes.append({'probe_id':'mmlu-'+str(row['question_id']),'dataset':'mmlu_pro','question':prompt,'answer_type':'option','answers':[row['answer']],'category':category,'candidate_labels':list('ABCDEFGHIJKLMNOP')[:len(row['options'])],'max_new_tokens':8,'metric_note':'Our98-question five-shot constrained likelihood probe, not official CoT leaderboard evaluation'})
assert len(probes)==98
train=list(map(json.loads,(root/'third_party/gsm8k/grade_school_math/data/train.jsonl').read_text().splitlines()));test=list(map(json.loads,Path(assets['gsm8k']['path']).read_text().splitlines()));template=yaml.safe_load((root/'third_party/lm_eval/lm_eval/tasks/gsm8k/gsm8k.yaml').read_text());fewshot_ids=sorted(range(len(train)),key=lambda i:digest([20261113,'gsm8k_fewshot',i]))[:5];prefix='\n\n'.join(Template(template['doc_to_text']).render(**train[i])+' '+Template(template['doc_to_target']).render(**train[i]) for i in fewshot_ids)+'\n\n';indices=sorted(range(len(test)),key=lambda i:digest([20261113,'gsm8k',i]));dev.extend({'dataset':'gsm8k','index':i} for i in indices[:8])
for i in indices[8:104]:probes.append({'probe_id':f'gsm8k-{i}','dataset':'gsm8k','question':prefix+Template(template['doc_to_text']).render(**test[i]),'answer_type':'number','answers':[test[i]['answer']],'max_new_tokens':1024,'stop_strings':template['generation_kwargs']['until'],'prompt_recipe':'Pinned EleutherAI GSM8K task,5 fixed official train examples; official OpenAI final-answer extraction'})
rows=list(map(json.loads,Path(assets['ifeval']['path']).read_text().splitlines()));rows.sort(key=lambda r:digest([20261113,'ifeval',r['key']]));dev.extend({'dataset':'ifeval','key':r['key']} for r in rows[:8])
for row in rows[8:104]:probes.append({'probe_id':f'ifeval-{row["key"]}','dataset':'ifeval','question':row['prompt'],'answer_type':'instruction','answers':[],'ifeval_input':row,'max_new_tokens':1280,'prompt_recipe':'Unchanged official prompt;1280-token pinned harness task allowance'})
assert len(probes)==290
all_sources={s['source_id']:s for p in [base/'sources.jsonl',base/'variants/sources.jsonl'] for s in map(json.loads,p.read_text().splitlines())};families=sorted([f'round1-synthetic-{i:03d}' for i in range(64)],key=lambda x:digest([20261113,'preservation-memory',x]));selected={family:family if i%3==0 else family+'--length'+str(16384 if i%3==1 else 32000) for i,family in enumerate(families)}
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text
 else:tmp=path.with_suffix('.tmp');tmp.write_text(text);tmp.replace(path)
freeze(out/'probes.jsonl',probes)
for shard in range(32):
 fs=[f'round1-synthetic-{i:03d}' for i in [shard*2,shard*2+1]];ss=[all_sources[selected[f]] for f in fs];qs=[];reads=[];path=out/'shards'/f'{shard:03d}'
 for source in ss:
  for q in probes:
   qid=source['source_id']+'::'+q['probe_id'];qs.append(q|{'source_id':source['source_id'],'family_id':source['family_id'],'question_id':qid})
   # No title or document evidence in preservation prompts.
   ids=tok.apply_chat_template([{'role':'user','content':q['question']}],tokenize=True,add_generation_prompt=True);req=ReadRequest(qid,q['question'],'',max_new_tokens=q['max_new_tokens'])
   candidates=[]
   for label in q.get('candidate_labels',[]):
    full=tok.encode(tok.decode(ids,skip_special_tokens=False)+' '+label,add_special_tokens=False);assert full[:len(ids)]==ids
    candidates.append({'label':label,'token_ids':full[len(ids):]});assert candidates[-1]['token_ids']
   for c in ['B','M0','P']:reads.append({'read_id':digest([qid,c]),'source_id':source['source_id'],'family_id':source['family_id'],'question_id':qid,'dataset':q['dataset'],'variant':'likelihood' if candidates else 'generation','condition':c,'request':asdict(req),'prompt_token_ids':ids,'status':'scheduled' if len(ids)+q['max_new_tokens']<=32768 else 'unsupported','evidence_hash':None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None,'likelihood_candidates':candidates,'stop_strings':q.get('stop_strings',[])})
 for name,rows in [('sources',ss),('evaluation',qs),('reads',reads),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
 write_json(path/'wrong_sources.json',{ss[0]['source_id']:ss[1]['source_id'],ss[1]['source_id']:ss[0]['source_id']},immutable=True)
 write_json(path/'config.json',{'scope':'analysis_round1_preservation','shard':shard,'source_count':2,'conditions':['B','M0','P'],'source_manifest_hash':file_hash(path/'sources.jsonl'),'evaluation_manifest_hash':file_hash(path/'evaluation.jsonl'),'reads_manifest_hash':file_hash(path/'reads.jsonl'),'scheduled_reads':sum(r['status']=='scheduled' for r in reads),'all_rows':len(reads),'statuses':dict(collections.Counter(r['status'] for r in reads)),'likelihood_scoring':'Joint candidate-token log likelihood; all exact continuation token IDs frozen; no single-token assumption','practical_margin':.03},immutable=True)
write_json(out/'selection.json',{'source_families':64,'memories_by_length':dict(collections.Counter('4096' if '--' not in sid else sid.split('length')[-1] for sid in selected.values())),'selected_memory_ids':selected,'probe_counts':dict(collections.Counter(q['dataset'] for q in probes)),'development_reservations':dev,'mmlu_fewshot_ids':fewshot,'gsm8k_fewshot_train_indices':fewshot_ids,'no_title_or_evidence':True,'statistical_unit':'Crossed source-memory and probe-question resampling, preserving method pairing','practical_degradation_margin':.03},immutable=True)
print('SEALED64 memories,290 preservation probes',flush=True)
