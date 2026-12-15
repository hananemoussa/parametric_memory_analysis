"""Pair author-released alternate questions; never generate paraphrases."""
import collections,json
from pathlib import Path
from dataclasses import asdict
import pyarrow.parquet as pq
from transformers import AutoTokenizer
from memory_study.core import *
from prepare_released_fact_evals import freeze
root=Path(__file__).resolve().parents[1];out=root/'manifests/natural_wording'
sources=[s for s in map(json.loads,(root/'manifests/released_fact_evals/sources.jsonl').read_text().splitlines()) if s['source_id'].startswith('rf-fictionalqa-')]
original=[q for q in map(json.loads,(root/'manifests/released_fact_evals/evaluation.jsonl').read_text().splitlines()) if q['dataset']=='fictionalqa']
lock=json.loads((root/'configs/released_fact_evals.datasets.lock.json').read_text());fp=Path(lock['fictionalqa']['local_path']);allq={q['question_id']:q for q in pq.read_table(fp/'fict_qa/train-00000-of-00001.parquet').to_pylist()}
def ancestor(q):
 seen=set()
 while q['duplicate_root'] and q['duplicate_root']!=q['question_id']:
  assert q['question_id'] not in seen;seen.add(q['question_id']);q=allq[q['duplicate_root']]
 return q['question_id']
groups=collections.defaultdict(list)
for q in allq.values():groups[ancestor(q)].append(q)
questions=[];pairs=[];excluded=[]
for q in original:
 oq=allq[q['official_question_id']];candidates=[x for x in groups[ancestor(oq)] if x['event_id']==oq['event_id'] and x['question']!=q['question'] and x['natural_answer']==q['gold']]
 questions.append(q|{'question_form':'original','paired_question_id':q['question_id']})
 if not candidates:excluded.append(q['question_id']);continue
 alt=min(candidates,key=lambda x:digest([20261118,'wording',x['question_id']]))
 aq=q|{'question_id':q['question_id']+'--alternate','question':alt['question'],'mc_input':'Question: '+alt['question']+'\n\nAnswer: ','question_form':'alternate','paired_question_id':q['question_id'],'alternate_official_question_id':alt['question_id'],'duplicate_root':ancestor(oq)}
 questions.append(aq);pairs.append({'original_question_id':q['question_id'],'alternate_question_id':aq['question_id'],'source_id':q['source_id'],'event_id':q['event_id'],'released_duplicate_root':ancestor(oq)})
prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
conditions=['B','M0','P','C']
for offset in range(0,64,8):
 ss=sources[offset:offset+8];ids={s['source_id'] for s in ss};qq=[q for q in questions if q['source_id'] in ids];smap={s['source_id']:s for s in ss};reads=[];path=out/'shards'/f'{offset//8:03d}'
 for q in qq:
  s=smap[q['source_id']]
  for c in conditions:
   ev=s['text'] if c=='C' else '';prompt=(('Evidence:\n'+ev+'\n\n') if ev else '')+q['mc_input'];render=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=False,add_generation_prompt=True);ids=tok.encode(render,add_special_tokens=False);cont=[]
   for answer in q['options']:
    full=tok.encode(render+answer,add_special_tokens=False);assert full[:len(ids)]==ids;cont.append(full[len(ids):])
   assert len(ids)+max(64,max(map(len,cont)))<=32768
   reads.append(dict(read_id=digest(['natural_wording_v1',q['question_id'],c]),source_id=s['source_id'],family_id=s['family_id'],question_id=q['question_id'],dataset='fictionalqa',variant='multiple_choice',condition=c,request=asdict(ReadRequest(q['question_id'],q['question'],s['title'],max_new_tokens=64)),prompt_token_ids=ids,continuation_token_ids=cont,status='scheduled',evidence_hash=digest(ev) if ev else None,retrieval_spans=None,retrieval_budget=None,retriever=None))
 for name,rows in [('sources',ss),('evaluation',qq),('reads',reads),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
 write_json(path/'wrong_sources.json',{},immutable=True)
 write_json(path/'config.json',dict(scope='natural_wording',shard=offset//8,source_count=8,conditions=conditions,source_manifest_hash=file_hash(path/'sources.jsonl'),evaluation_manifest_hash=file_hash(path/'evaluation.jsonl'),reads_manifest_hash=file_hash(path/'reads.jsonl'),wrong_sources_hash=file_hash(path/'wrong_sources.json'),scheduled_reads=len(reads),all_rows=len(reads)),immutable=True)
freeze(out/'sources.jsonl',sources);freeze(out/'evaluation.jsonl',questions);freeze(out/'pairs.jsonl',pairs)
write_json(out/'selection.json',{'source_documents':64,'original_questions':320,'alternate_questions':len(pairs),'paired_documents':len({p['source_id'] for p in pairs}),'structural_exclusions':excluded,'selection':'Author-annotated duplicate-root groups; same event and exact released answer; different question wording. One hash-selected released alternate per eligible question. No performance filtering.','modification':'Pair released alternate question wording with original released MC choices, fixing choices for the comparison. This pairing is our controlled derivative, not an official standalone benchmark condition.','analysis':'Compare original and alternate only on matched pairs; all320 original questions remain separately reported. Bootstrap target events.'},immutable=True)
print('Released alternate wordings:',len(pairs),'questions on',len({p['source_id'] for p in pairs}),'documents',flush=True)
