"""Local study orchestration; official writers/scorers remain in their pinned wrappers."""
import json,collections
from pathlib import Path
from dataclasses import asdict
from memory_study.core import SourceEpisode,ReadRequest,digest,file_hash,write_json
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'manifests/priority_v2_remaining'
def rows(p):return list(map(json.loads,Path(p).read_text().splitlines()))
def freeze(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 s=''.join(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n' for r in x)
 if p.exists():assert p.read_text()==s,p
 else:p.write_text(s)
def originals():
 ss=[];qq=[]
 for scope,ds in [('analysis_round1',{'qasper','multifieldqa'}),('released_fact_evals',{'fictionalqa'})]:
  q=[q for q in rows(ROOT/f'manifests/{scope}/evaluation.jsonl') if q['dataset'] in ds]
  ids={q['source_id'] for q in q};ss += [s for s in rows(ROOT/f'manifests/{scope}/sources.jsonl') if s['source_id'] in ids]
  qq += [q|{'gold':q.get('gold',q['answers'][0]),'probe':'released','study_task':'retention'} for q in q]
 assert len(ss)==192 and len(qq)==572
 return ss,qq
def tokenizer():
 from transformers import AutoTokenizer
 p=json.loads((ROOT/'reports/artifact_preparation.json').read_text())
 return AutoTokenizer.from_pretrained(p['models']['reader']['local_path'],local_files_only=True)
def source_variant(s,suffix,text):return asdict(SourceEpisode(s['source_id']+'--six-'+suffix,s['family_id'],'test',s['title'],text))
def make_reads(tok,s,q,conditions=('B','P','C'),retrieved=None):
 result=[]
 for c in conditions:
  ev=s['text'] if c=='C' else (retrieved['text'] if c in ['R','H'] else '')
  prompt=('Evidence:\n'+ev+'\n\n' if ev else '')+'Question: '+q['question']+'\nGive only the answer, without explanation or restating the question.\nAnswer:'
  for variant in (['generation','multiple_choice'] if q.get('options') else ['generation']):
   variant_prompt=prompt
   if variant=='multiple_choice':
    variant_prompt=('Evidence:\n'+ev+'\n\n' if ev else '')+'Question: '+q['question']+'\nOptions:\n'+'\n'.join(f'{chr(65+i)}. {x}' for i,x in enumerate(q['options']))+'\nGive the correct answer text, without explanation.\nAnswer:'
   rendered=tok.apply_chat_template([{'role':'user','content':variant_prompt}],tokenize=False,add_generation_prompt=True)
   ids=tok.encode(rendered,add_special_tokens=False)
   answers=q['options'] if variant=='multiple_choice' else [q['gold']]
   cont=[]
   for answer in answers:
    full=tok.encode(rendered+' '+answer,add_special_tokens=False);assert full[:len(ids)]==ids
    cont.append(full[len(ids):]);assert cont[-1]
   maxnew=256
   result.append(dict(read_id=digest(['priority_v2_remaining',q['question_id'],c,variant,ids,cont]),source_id=s['source_id'],family_id=s['family_id'],question_id=q['question_id'],dataset=q['dataset'],variant=variant,condition=c,request=asdict(ReadRequest(q['question_id'],q['question'],s['title'],max_new_tokens=maxnew)),prompt_token_ids=ids,continuation_token_ids=cont,status='scheduled' if len(ids)+max(maxnew,max(map(len,cont)))<=32768 else 'unsupported',evidence_hash=digest(ev) if ev else None,retrieval_spans=retrieved['spans'] if c in ['R','H'] else None,retrieval_budget=1024 if c in ['R','H'] else None,retriever='official_rank_bm25_episode' if c in ['R','H'] else None))
 return result
def shard(scope,index,sources,questions,reads,wrong=None):
 p=BASE/scope/'shards'/f'{index:04d}'
 for name,data in [('sources',sources),('evaluation',questions),('reads',reads),('choice_gold',[])]:freeze(p/(name+'.jsonl'),data)
 wrong=wrong or {};write_json(p/'wrong_sources.json',wrong,immutable=True)
 cfg=dict(scope='priority_v2_remaining_'+scope,shard=index,source_count=len(sources),conditions=list(dict.fromkeys(r['condition'] for r in reads)),scheduled_reads=sum(r['status']=='scheduled' for r in reads),all_rows=len(reads),source_manifest_hash=file_hash(p/'sources.jsonl'),evaluation_manifest_hash=file_hash(p/'evaluation.jsonl'),reads_manifest_hash=file_hash(p/'reads.jsonl'),wrong_sources_hash=file_hash(p/'wrong_sources.json'))
 write_json(p/'config.json',cfg,immutable=True)
 return cfg
