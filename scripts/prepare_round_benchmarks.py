"""Frozen official BABILong tasks and RepoQA function reconstruction tasks."""
import json,collections
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import *
from babilong.prompts import get_formatted_input,DEFAULT_PROMPTS
from repoqa import search_needle_function as repoqa
from repoqa.utility import topological_sort
root=Path(__file__).resolve().parents[1];out=root/'manifests/analysis_round1/benchmarks';assets=json.loads((root/'reports/analysis_assets.json').read_text());prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
ss=[];qs=[];ledger=[];dev=[]
for asset in assets['babilong']['files']:
 task=asset['file'].split('/')[1];rows=json.loads(Path(asset['path']).read_text());indices=sorted(range(len(rows)),key=lambda i:digest([20261113,task,i]))
 for i in indices[:8]:dev.append({'dataset':'babilong','task':task,'official_index':i})
 for i in indices[8:72]:
  row=rows[i];sid=f'babilong-{task}-{i:03d}';source=SourceEpisode(sid,sid,'test',sid,row['input']);ss.append(asdict(source));qs.append({'source_id':sid,'family_id':sid,'question_id':sid+'-q','split':'test','dataset':'babilong','task':task,'question':row['question'],'answers':[row['target']],'answer_type':'natural','evidence':'','max_new_tokens':64,'official_index':i});ledger.append({'source_id':sid,'official_file':asset['file'],'file_sha256':asset['sha256'],'official_index':i,'source_sha256':source.source_hash,'source_tokens':len(tok.encode(source.text,add_special_tokens=False)),'task_status':'Unchanged official input/question/target; source-only writing and frozen-memory reading are our protocol','oracle_status':'unavailable until official bAbI supporting-fact mapping is reconstructed'})
# Native constructor uses CodeLlama tokenization. Route its fixed model name to the pinned local files.
ct=AutoTokenizer.from_pretrained(json.loads((root/'reports/repoqa_tokenizer.json').read_text())['local_path'],local_files_only=True)
class PinnedTokenizer:
 @staticmethod
 def from_pretrained(name):
  assert name=='codellama/CodeLlama-7b-Instruct-hf';return ct
repoqa.AutoTokenizer=PinnedTokenizer
repos=json.loads(Path(assets['repoqa']['path']).read_text());pool=collections.defaultdict(list);repo_map={}
for language,items in repos.items():
 for repo in items:
  repo_map[language,repo['repo']]=repo
  for i,needle in enumerate(repo['needles']):pool[language].append((repo,i,needle))
for language,items in pool.items():
 items.sort(key=lambda x:digest([20261113,language,x[0]['repo'],x[2]['name']]))
 dev_repos=set(sorted({x[0]['repo'] for x in items},key=lambda r:digest([20261113,language,'dev-repository',r]))[:2])
 for repo,i,needle in items:
  if repo['repo'] in dev_repos:dev.append({'dataset':'repoqa','language':language,'repo':repo['repo'],'needle_name':needle['name']})
 grouped=collections.defaultdict(list)
 for item in items:
  if item[0]['repo'] not in dev_repos:grouped[item[0]['repo']].append(item)
 selected=[]
 while len(selected)<16:
  for name in sorted(grouped,key=lambda r:digest([language,r])):
   if grouped[name] and len(selected)<16:selected.append(grouped[name].pop(0))
 #16/language =96 tasks; development and test repositories are disjoint.
 for repo,i,needle in selected:
  context=repoqa.make_code_context(needle,[(p,repo['content'][p]) for p in topological_sort(repo['dependency'])],(i+.5)/len(repo['needles']),16384,language)
  sid='repoqa-'+digest([language,repo['repo'],needle['name']])[:20];family='repoqa-repository-'+digest([language,repo['repo']])[:16];source=SourceEpisode(sid,family,'test',repo['repo'],context['code_context']);gold='\n'.join(repo['content'][needle['path']].split('\n')[needle['start_line']:needle['end_line']]);gold_tokens=len(tok.encode(gold,add_special_tokens=False))
  if gold_tokens+64>8192:raise ValueError('Declared task-wide8K output budget cannot cover selected function')
  ss.append(asdict(source));qs.append({'source_id':sid,'family_id':family,'question_id':sid+'-q','split':'test','dataset':'repoqa','question':f"\nFunction Description:{needle['description']}\n",'answers':[gold],'answer_type':'function','evidence':gold,'max_new_tokens':8192,'language':language,'repo':repo['repo'],'needle_name':needle['name']})
  ledger.append({'source_id':sid,'family_id':family,'language':language,'repo':repo['repo'],'repo_commit':repo['commit_sha'],'needle_name':needle['name'],'original_needle_index':i,'position_ratio':(i+.5)/len(repo['needles']),'constructor':'pinned repoqa.make_code_context; clean_comments=none','native_context_tokens':context['code_context_ntokens'],'reader_context_tokens':len(tok.encode(source.text,add_special_tokens=False)),'gold_function_tokens':gold_tokens,'source_sha256':source.source_hash})
reads=[]
for q in qs:
 source=next(s for s in ss if s['source_id']==q['source_id'])
 for c in ['B','M0','P','W','C','O']:
  ev=source['text'] if c=='C' else q['evidence'] if c=='O' else ''
  if q['dataset']=='babilong':prompt=get_formatted_input(context=ev,question=q['question'],**DEFAULT_PROMPTS[q['task']])
  else:prompt=repoqa.INSTRUCTION+ev+q['question']+repoqa.INSTRUCTION
  req=ReadRequest(q['question_id'],q['question'],source['title'],evidence=ev,max_new_tokens=q['max_new_tokens']);ids=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=True,add_generation_prompt=True)
  status='not_applicable' if c=='O' and not ev else 'unsupported' if len(ids)+req.max_new_tokens>32768 else 'scheduled'
  reads.append({'read_id':digest([q['question_id'],c,'official_prompt']),'source_id':q['source_id'],'family_id':q['family_id'],'question_id':q['question_id'],'dataset':q['dataset'],'variant':'generation','condition':c,'request':asdict(req),'prompt_token_ids':ids,'status':status,'evidence_hash':digest(ev) if ev else None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None})
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text
 else:tmp=path.with_suffix('.tmp');tmp.write_text(text);tmp.replace(path)
for name,rows in [('sources',ss),('evaluation',qs),('construction',ledger)]:freeze(out/(name+'.jsonl'),rows)
assert len(ss)==288 and len(qs)==288
for i in range(0,len(ss),8):
 selected=ss[i:i+8];ids={s['source_id'] for s in selected};path=out/'shards'/f'{i//8:03d}'
 for name,rows in [('sources',selected),('evaluation',[q for q in qs if q['source_id'] in ids]),('reads',[r for r in reads if r['source_id'] in ids]),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
 assert all(selected[j]['family_id']!=selected[j^1]['family_id'] for j in range(len(selected)))
 wrong={selected[j]['source_id']:selected[j^1]['source_id'] for j in range(len(selected))};write_json(path/'wrong_sources.json',wrong,immutable=True)
 rr=[r for r in reads if r['source_id'] in ids]
 write_json(path/'config.json',{'scope':'analysis_round1_benchmarks','shard':i//8,'split':'test','source_count':8,'conditions':['B','M0','P','W','C','O'],'source_manifest_hash':file_hash(path/'sources.jsonl'),'evaluation_manifest_hash':file_hash(path/'evaluation.jsonl'),'reads_manifest_hash':file_hash(path/'reads.jsonl'),'scheduled_reads':sum(r['status']=='scheduled' for r in rr),'all_rows':len(rr),'statuses':dict(collections.Counter(r['status'] for r in rr))},immutable=True)
write_json(out/'selection.json',{'seed':20261113,'n_babilong_per_task':64,'n_repoqa_tasks':96,'n_repoqa_repositories':len({q['family_id'] for q in qs if q['dataset']=='repoqa'}),'development_reservations':dev,'source_count':len(ss),'repoqa_output_budget':8192,'repoqa_output_budget_note':'Our task-wide increase from official1024, permits complete function reconstruction; greedy, one sample; output-limit hits recorded','source_hash':file_hash(out/'sources.jsonl'),'test_predictions_accessed':False},immutable=True)
print('SEALED',len(ss),'official benchmark sources',flush=True)
