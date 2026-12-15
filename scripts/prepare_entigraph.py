"""Exact upstream QuALITY loader and prompt mapping; no checkpoint training."""
import argparse,collections,json,os,sys
from pathlib import Path
from memory_study.core import digest,file_hash,write_json
p=argparse.ArgumentParser();p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve();repo=root/'third_party/entigraph'
sys.path.insert(0,str(repo))
from tasks.quality import QuALITY
from utils.prompt_utils import QUALITY_FEW_SHOT_COT_PROMPT,second_last_character
old=os.getcwd()
try:
 os.chdir(repo);task=QuALITY('all')
finally:os.chdir(old)
observed_articles=len(task.documents) # Pinned native loader differs from specification count.
sources=[];questions=[];excluded=[];seen={};split_at=int(.2*len(task.documents));counts=collections.Counter()
for i,article in enumerate(task.documents):
 split='dev' if i<split_at else 'test';sid='quality-'+digest(article.uid)[:16];source_hash=digest(article.text)
 family='quality-family-'+__import__('hashlib').sha256(article.text.encode()).hexdigest()[:20]
 sources.append({'source_id':sid,'family_id':family,'split':split,'title':article.title,'author':article.author,'year':article.year,'text':article.text,'text_sha256':__import__('hashlib').sha256(article.text.encode()).hexdigest(),'official_uid':article.uid,'official_index':i})
 for q in article.questions:
  statement=q.statement['content'];options=q.statement['options'];qid='quality-q-'+digest({'article':article.uid,'question':statement,'options':options})[:20]
  reason=None
  if qid in seen:
   if seen[qid]!=q.answer:raise ValueError('Conflicting duplicate gold labels')
   reason='exact_duplicate'
  # Match question wording against few-shot text even when article context differs.
  normalized=' '.join(statement.lower().split()).rstrip('?')
  few=' '.join(QUALITY_FEW_SHOT_COT_PROMPT.lower().split())
  if normalized in few:reason='few_shot_question_overlap'
  seen[qid]=q.answer
  if reason:
   excluded.append({'question_id':qid,'source_id':sid,'reason':reason});continue
  native=q.prompt(article._article_context,True,'\n')
  # Official evaluation concatenates this prefix with question, preserving title/author/year only.
  prompt=QUALITY_FEW_SHOT_COT_PROMPT+native
  questions.append({'source_id':sid,'family_id':family,'split':split,'question_id':qid,'question':statement,'options':options,'gold':q.answer,'hard':q.ishard,'native_question_prompt':native,'few_shot_prefix_hash':digest(QUALITY_FEW_SHOT_COT_PROMPT),'metadata_context':article._article_context})
  counts[split]+=1
for name,rows in [('entigraph_sources.jsonl',sources),('entigraph_evaluation.jsonl',questions),('entigraph_exclusions.jsonl',excluded)]:
 path=root/'manifests'/name;text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists() and path.read_text()!=text:raise ValueError('Immutable mapping conflict')
 path.write_text(text)
(root/'manifests/entigraph_few_shot_prompt.txt').write_text(QUALITY_FEW_SHOT_COT_PROMPT)
report={'status':'mapping_built_count_discrepancy','expected_articles_in_plan':265,'articles':len(sources),'dev_articles':split_at,'test_articles':len(sources)-split_at,'unique_text_families':len({s['family_id'] for s in sources}),'questions_by_split':dict(counts),'excluded':dict(collections.Counter(x['reason'] for x in excluded)),'source_files':{s:file_hash(repo/f'data/dataset/raw/QuALITY.v1.0.1.htmlstripped.{s}') for s in ['train','dev']},'few_shot_prompt_hash':digest(QUALITY_FEW_SHOT_COT_PROMPT),'source_manifest_hash':file_hash(root/'manifests/entigraph_sources.jsonl'),'evaluation_manifest_hash':file_hash(root/'manifests/entigraph_evaluation.jsonl'),'parser_fixtures':{text:second_last_character(text) for text in ['Answer: A.','Answer: D.\n','No answer','Answer: Z.']},'model_evaluation':'not_run','prompt_validation':'Official formatter with sep_after_question=newline and literal few-shot prefix; native stop strings must be appended before parsing, as in inference/llama.py.'}
write_json(root/'reports/entigraph_mapping.json',report);print(json.dumps(report,indent=2))
