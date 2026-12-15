"""Common frozen read sequences; official BM25; local controlled probe templates."""
import argparse,json,random,collections
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.data.fixtures import CATEGORIES
from memory_study.retrieval.bm25 import chunks,pack
from memory_study.retrieval.official_bm25 import OfficialBM25
p=argparse.ArgumentParser();p.add_argument('--shard',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];out=root/'manifests/analysis_round1/shards'/f'{a.shard:03d}'
prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
sources={s.source_id:s for s in [SourceEpisode(**json.loads(l)) for l in (out/'sources.jsonl').read_text().splitlines()]};evaluation=[json.loads(l) for l in (out/'evaluation.jsonl').read_text().splitlines()];instructions=json.loads((root/'configs/ga_synthetic_pilot.json').read_text())['output_instructions']
reads=[];choice_gold=[];positions={};budgets=[512,1024,2048]
for sid,s in sources.items():
 records=sorted({q['record_index'] for q in evaluation if q['source_id']==sid and q['dataset']=='synthetic'});pos=list(range(8));random.Random(digest(['positions',sid])).shuffle(pos);positions.update({(sid,r):v for r,v in zip(records,pos)})
 ids=tok.encode(s.text,add_special_tokens=False);index=OfficialBM25(chunks(ids,tok,512,64),root,k1=1.2,b=.75)
 for q in [x for x in evaluation if x['source_id']==sid]:
  ranked=index.search(q['question']);retrieval={}
  for budget in budgets:
   ev,meta=pack(ranked,ids,tok,budget-len(tok.encode('Evidence:\n',add_special_tokens=False))-2);assert len(tok.encode('Evidence:\n'+ev,add_special_tokens=False))<=budget;retrieval[budget]=(ev,meta)
  variants=[('generation',q['question']+'\n'+(instructions[q['answer_type']] if q['dataset']=='synthetic' else 'Give a concise answer to the question.'),())]
  if q['dataset']=='synthetic':
   rng=random.Random(digest(['options',q['question_id']]))
   if q['answer_type']=='category':distractors=[v for v in CATEGORIES if v!=q['gold']]
   else:
    pool=set()
    while len(pool)<7:
     value=f"{q['gold'].split('-')[0]}-{rng.randrange(1000000):06d}"
     if value!=q['gold']:pool.add(value)
    distractors=sorted(pool)
   rng.shuffle(distractors);position=positions[sid,q['record_index']];options=list(distractors);options.insert(position,q['gold']);choice_gold.append({'question_id':q['question_id'],'correct_letter':chr(65+position),'options':options})
   variants.append(('choice',q['question']+'\nChoose the correct option. Return only its letter (A–H).',tuple(options)))
   # One deterministic paraphrase, reused on the same frozen memory.
   import re
   key=re.search(r'registry entry ([A-Z0-9]+)',q['question']).group(1)
   paraphrase=f'Which category does the record with identifier {key} belong to?' if q['answer_type']=='category' else f'Give the full value stored for the record with identifier {key}.'
   variants.append(('paraphrase',paraphrase+'\n'+instructions[q['answer_type']],()))
  for variant,question,options in variants:
   conditions=[(c,None) for c in ['B','M0','P','W','C','O']]+[(c,b) for b in budgets for c in ['R','H']]
   if variant=='paraphrase':conditions=[(c,None) for c in ['M0','P','C','O']]
   for c,budget in conditions:
    ev=s.text if c=='C' else q.get('evidence','') if c=='O' else retrieval[budget][0] if c in ('R','H') else '';meta=retrieval[budget][1] if budget else None
    req=ReadRequest(q['question_id'],question,s.title,evidence=ev,options=options,max_new_tokens=q['max_new_tokens']);tokens=tok.apply_chat_template([{'role':'user','content':common_prompt(req)}],tokenize=True,add_generation_prompt=True)
    status='not_applicable' if c=='O' and not ev else 'unsupported' if len(tokens)+req.max_new_tokens>32768 else 'scheduled'
    reads.append({'read_id':digest([q['question_id'],variant,c,budget]),'source_id':sid,'family_id':s.family_id,'question_id':q['question_id'],'dataset':q['dataset'],'variant':variant,'condition':c,'request':asdict(req),'prompt_token_ids':tokens,'status':status,'evidence_hash':digest(ev) if ev else None,'retrieval_spans':meta,'retrieval_budget':budget,'retriever':'rank_bm25.BM25Okapi' if budget else None})
def frozen(path,data):
 content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in data)
 if path.exists():assert path.read_text()==content
 else:tmp=path.with_suffix('.tmp');tmp.write_text(content);tmp.replace(path)
frozen(out/'reads.jsonl',reads);frozen(out/'choice_gold.jsonl',choice_gold)
write_json(out/'config.json',{'scope':'analysis_round1','shard':a.shard,'split':'test','source_count':len(sources),'conditions':['B','M0','P','W','C','O','R','H'],'retrieval_budgets':budgets,'retriever_code_revision':json.loads((root/'configs/analysis_code.lock.json').read_text())['rank_bm25']['revision'],'choice_scoring':'recognition.selected_option; strict-letter compliance separately','recognition_parser_sha256':file_hash(root/'src/memory_study/evaluation/recognition.py'),'source_manifest_hash':file_hash(out/'sources.jsonl'),'evaluation_manifest_hash':file_hash(out/'evaluation.jsonl'),'reads_manifest_hash':file_hash(out/'reads.jsonl'),'scheduled_reads':sum(r['status']=='scheduled' for r in reads),'all_rows':len(reads),'statuses':dict(collections.Counter(r['status'] for r in reads))},immutable=True)
print(a.shard,len(reads),flush=True)
