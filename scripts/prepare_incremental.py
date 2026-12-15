"""Append/replace full recomputation controls, with fixed-block inputs held immutable."""
import json
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import *
root=Path(__file__).resolve().parents[1];out=root/'manifests/analysis_round1/incremental';source_dir=root/'manifests/analysis_round1/variants';prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
ss=[];qq=[];rr=[];ledger=[]
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text
 else:path.write_text(text)
for i in range(64):
 shard=source_dir/'shards'/f'{i//2:03d}';sources={s['source_id']:s for s in map(json.loads,(shard/'sources.jsonl').read_text().splitlines())};qs=list(map(json.loads,(shard/'evaluation.jsonl').read_text().splitlines()));family=f'round1-synthetic-{i:03d}';blocks=[sources[family+f'--block{b}'] for b in range(4)]
 old=next(q for q in qs if q['source_id']==blocks[0]['source_id'] and q['record_index']==1 and q['answer_type']=='value');new=next(q for q in qs if q['source_id']==family+'--factual_edit' and q['record_index']==1 and q['answer_type']=='value')
 assert blocks[0]['text'].count(old['evidence'])==1
 edited=blocks[0]['text'].replace(old['evidence'],new['evidence']);assert len(tok.encode(edited,add_special_tokens=False))==4096
 for variant,text,indices in [('append2',''.join(b['text'] for b in blocks[:2]),[0,1]),('replace_block0',edited,[0]),('replace_full4',edited+''.join(b['text'] for b in blocks[1:]),list(range(4)))]:
  sid=family+'--'+variant;s=SourceEpisode(sid,family,'test',family,text);ss.append(asdict(s));assert len(tok.encode(text,add_special_tokens=False))==4096*len(indices)
  for b in indices:
   for original in [q for q in qs if q['source_id']==blocks[b]['source_id']]:
    q=dict(original);q.update(source_id=sid,question_id=f'{sid}-r{q["global_record_index"]}-{q["answer_type"]}',incremental_variant=variant)
    if variant.startswith('replace') and b==0 and q['record_index']==1:
     changed=next(x for x in qs if x['source_id']==family+'--factual_edit' and x['record_index']==1 and x['answer_type']==q['answer_type']);q.update(gold=changed['gold'],answers=changed['answers'],evidence=changed['evidence'],old_gold=original['gold'])
    qq.append(q)
    for c in ['M0','P','C','O']:
     evidence=text if c=='C' else q['evidence'] if c=='O' else '';instruction='Return only one category name.' if q['answer_type']=='category' else 'Return only the complete CATEGORY-six_digit_suffix value.';request=ReadRequest(q['question_id'],q['question']+'\n'+instruction,family,evidence=evidence,max_new_tokens=64);ids=tok.apply_chat_template([{'role':'user','content':common_prompt(request)}],add_generation_prompt=True,tokenize=True)
     rr.append({'read_id':digest([q['question_id'],c]),'source_id':sid,'family_id':family,'question_id':q['question_id'],'dataset':'synthetic','variant':'generation','condition':c,'request':asdict(request),'prompt_token_ids':ids,'status':'scheduled','evidence_hash':digest(evidence) if evidence else None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None})
  ledger.append({'source_id':sid,'family_id':family,'variant':variant,'source_hash':s.source_hash,'source_tokens':4096*len(indices),'original_block_source_ids':[b['source_id'] for b in blocks],'change':'Exact append of fixed blocks or replacement of one complete fact in block0; no downstream prompt enters writer'})
for name,rows in [('sources',ss),('evaluation',qq),('construction',ledger)]:freeze(out/(name+'.jsonl'),rows)
for shard in range(32):
 selected=ss[shard*6:(shard+1)*6];ids={s['source_id'] for s in selected};directory=out/'shards'/f'{shard:03d}';reads=[r for r in rr if r['source_id'] in ids]
 for name,rows in [('sources',selected),('evaluation',[q for q in qq if q['source_id'] in ids]),('reads',reads),('choice_gold',[])]:freeze(directory/(name+'.jsonl'),rows)
 write_json(directory/'wrong_sources.json',{},immutable=True);write_json(directory/'config.json',{'scope':'analysis_round1_incremental_recomputation','shard':shard,'source_count':6,'conditions':['M0','P','C','O'],'source_manifest_hash':file_hash(directory/'sources.jsonl'),'evaluation_manifest_hash':file_hash(directory/'evaluation.jsonl'),'reads_manifest_hash':file_hash(directory/'reads.jsonl'),'scheduled_reads':len(reads),'all_rows':len(reads)},immutable=True)
write_json(out/'protocol.json',{'families':64,'new_sources':192,'reuse':['original isolated4K blocks','original full16K sources'],'native_full_recompute':['ga','d2l','lift'],'incremental_scope':'GA sufficient-statistic accumulation and D2L generated-factor updates on fixed independent blocks only; globally rebalanced native full-source tokenization changes after append, so it is not the same procedure','lift_native_incremental':'unsupported: no unmodified official warm-start recipe; fresh full recomputation remains included','test_scores_accessed':False},immutable=True)
print('SEALED192 append/replace recomputation sources',flush=True)
