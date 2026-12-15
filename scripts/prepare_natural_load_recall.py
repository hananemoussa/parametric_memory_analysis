"""All released questions for every stored document, using already scheduled memories."""
import argparse,collections,json
from pathlib import Path
from dataclasses import asdict
from memory_study.core import *
root=Path(__file__).resolve().parents[1];out=root/'manifests/natural_load_recall';p=argparse.ArgumentParser();p.add_argument('--shard',type=int);args=p.parse_args()
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text,path
 else:path.write_text(text)
if args.shard is None:
 all_sources={s['source_id']:s for s in map(json.loads,(root/'manifests/natural_axes/sources.jsonl').read_text().splitlines())};meta=list(map(json.loads,(root/'manifests/natural_axes/provenance.jsonl').read_text().splitlines()));base_q=collections.defaultdict(list)
 for q in map(json.loads,(root/'manifests/natural_axes/evaluation.jsonl').read_text().splitlines()):
  if '--' not in q['source_id']:base_q[q['source_id']].append(q)
 sources=[];questions=[];details=[]
 for kind in ['load1','load4','load16']:
  for m in meta:
   if m['kind']!=kind:continue
   s=all_sources[m['source_id']];sources.append(s);ids=[m['target_document']]+m.get('additional_documents',[]);assert len(ids)==m['document_count']
   for docid in ids:
    doc=all_sources[docid];assert doc['text'] in s['text'] and len(base_q[docid])==5
    for q in base_q[docid]:questions.append(q|dict(source_id=s['source_id'],family_id=s['family_id'],question_id=s['source_id']+'::'+q['official_question_id'],stored_document_id=docid,stored_document_event=q['event_id'],question_role='target' if docid==m['target_document'] else 'background',load=m['document_count'],evidence=doc['text']))
   details.append(m)
 for name,rows in [('sources',sources),('evaluation',questions),('provenance',details)]:freeze(out/(name+'.jsonl'),rows)
 assert len(sources)==192 and len(questions)==6720
 for offset in range(0,192,8):
  ss=sources[offset:offset+8];ids={s['source_id'] for s in ss};path=out/'shards'/f'{offset//8:03d}'
  freeze(path/'sources.jsonl',ss);freeze(path/'evaluation.jsonl',[q for q in questions if q['source_id'] in ids])
 write_json(out/'selection.json',{'contexts':192,'target_documents':64,'contexts_per_load':64,'loads':[1,4,16],'questions_per_context_by_load':{1:5,4:20,16:80},'question_evaluations_before_read_conditions':6720,'unique_released_questions':len({q['official_question_id'] for q in questions}),'unique_document_questions_are_repeated':True,'conditions':['B','P','C','O'],'O':'Original released document containing the question answer; an oracle document selection control, read-time only.','source_policy':'Reuse exactly the existing natural_axes load contexts and adapter checkpoints; no new source or training.','interpretation':'All annotated document questions, not every fact in the prose. Report target/background separately, and P-B or P-O on the same questions. Total question populations differ across loads; the total-score load curve is not a paired fixed-question capacity estimate.','statistical_unit':'Target context for paired primary contrasts, conditional on the fixed shared background collection; report distinct document and question counts.'},immutable=True)
 print('Sealed192 contexts,6720 question evaluations from',len({q['official_question_id'] for q in questions}),'unique questions',flush=True)
else:
 from transformers import AutoTokenizer
 path=out/'shards'/f'{args.shard:03d}';ss={s['source_id']:s for s in map(json.loads,(path/'sources.jsonl').read_text().splitlines())};qs=list(map(json.loads,(path/'evaluation.jsonl').read_text().splitlines()));prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);reads=[]
 for q in qs:
  s=ss[q['source_id']]
  for c in ['B','P','C','O']:
   ev=s['text'] if c=='C' else q['evidence'] if c=='O' else '';prompt=(('Evidence:\n'+ev+'\n\n') if ev else '')+q['mc_input'];render=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=False,add_generation_prompt=True);ids=tok.encode(render,add_special_tokens=False);cont=[]
   for answer in q['options']:
    full=tok.encode(render+answer,add_special_tokens=False);assert full[:len(ids)]==ids;assert full[len(ids):];cont.append(full[len(ids):])
   assert len(ids)+max(64,max(map(len,cont)))<=32768
   reads.append(dict(read_id=digest(['natural_load_recall_v1',q['question_id'],c]),source_id=s['source_id'],family_id=s['family_id'],question_id=q['question_id'],dataset='fictionalqa',variant='multiple_choice',condition=c,request=asdict(ReadRequest(q['question_id'],q['question'],s['title'],max_new_tokens=64)),prompt_token_ids=ids,continuation_token_ids=cont,status='scheduled',evidence_hash=digest(ev) if ev else None,retrieval_spans=None,retrieval_budget=None,retriever=None))
 freeze(path/'reads.jsonl',reads);freeze(path/'choice_gold.jsonl',[]);write_json(path/'wrong_sources.json',{},immutable=True)
 write_json(path/'config.json',dict(scope='natural_load_recall',shard=args.shard,source_count=8,conditions=['B','P','C','O'],source_manifest_hash=file_hash(path/'sources.jsonl'),evaluation_manifest_hash=file_hash(path/'evaluation.jsonl'),reads_manifest_hash=file_hash(path/'reads.jsonl'),wrong_sources_hash=file_hash(path/'wrong_sources.json'),scheduled_reads=len(reads),all_rows=len(reads)),immutable=True)
 write_json(root/f'reports/natural_load_recall/preparation-{args.shard:03d}.json',{'status':'ok','read_rows':len(reads),'checks':['Every candidate continuation preserves prompt tokens','Full evidence fits reader context without truncation','Writer sources unchanged from natural_axes; queries cover every stored released document'],'config_sha256':file_hash(path/'config.json')})
 print('Prepared load-recall shard',args.shard,len(reads),flush=True)
