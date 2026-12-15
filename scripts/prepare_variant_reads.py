"""Paired variant reads, using the same common prompt and reader tokenization."""
import argparse,json,collections
from dataclasses import asdict
from pathlib import Path
from transformers import AutoTokenizer
from memory_study.core import *
p=argparse.ArgumentParser();p.add_argument('--shard',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];out=root/'manifests/analysis_round1/variants/shards'/f'{a.shard:03d}'
prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
sources={s.source_id:s for s in [SourceEpisode(**json.loads(l)) for l in (out/'sources.jsonl').read_text().splitlines()]};evaluation=list(map(json.loads,(out/'evaluation.jsonl').read_text().splitlines()));instructions=json.loads((root/'configs/ga_synthetic_pilot.json').read_text())['output_instructions'];reads=[]
construction={r['source_id']:r for r in map(json.loads,(root/'manifests/analysis_round1/variants/construction.jsonl').read_text().splitlines())}
base_construction={r['source_id']:r for r in map(json.loads,(root/'manifests/analysis_round1/construction.jsonl').read_text().splitlines())}
for sid,source in sources.items():
 row=construction[sid];assert row['source_sha256']==source.source_hash
 assert len(tok.encode(source.text,add_special_tokens=False))==row['source_tokens']
 if row['variant'].startswith('length'):
  old={x['record_index']:min(4,int(5*x['relative_position'])) for x in base_construction[source.family_id]['record_positions']}
  for position in row['record_positions']:
   if position['record_index'] in [1,5,9,13,17,21,25,29]:assert position['position_band']==old[position['record_index']],(sid,position,old)
 if row['variant'].startswith('load'):
  old={x['record_index']:x['relative_position'] for x in base_construction[source.family_id]['record_positions']}
  for position in row['record_positions'][:32]:assert abs(position['relative_position']-old[position['record_index']])<.002
for q in evaluation:
 s=sources[q['source_id']]
 for c in ['B','M0','P','W','C','O']:
  ev=s.text if c=='C' else q['evidence'] if c=='O' else ''
  req=ReadRequest(q['question_id'],q['question']+'\n'+instructions[q['answer_type']],s.title,evidence=ev,max_new_tokens=64)
  ids=tok.apply_chat_template([{'role':'user','content':common_prompt(req)}],tokenize=True,add_generation_prompt=True)
  reads.append({'read_id':digest([q['question_id'],'generation',c]),'source_id':s.source_id,'family_id':s.family_id,'question_id':q['question_id'],'dataset':'synthetic','variant':'generation','condition':c,'request':asdict(req),'prompt_token_ids':ids,'status':'scheduled' if len(ids)+64<=32768 else 'unsupported','evidence_hash':digest(ev) if ev else None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None})
for name,rows in [('reads.jsonl',reads),('choice_gold.jsonl',[])]:
 text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows);path=out/name
 if path.exists():assert path.read_text()==text
 else:tmp=path.with_suffix('.tmp');tmp.write_text(text);tmp.replace(path)
write_json(out/'config.json',{'scope':'analysis_round1_variants','shard':a.shard,'split':'test','source_count':len(sources),'conditions':['B','M0','P','W','C','O'],'source_manifest_hash':file_hash(out/'sources.jsonl'),'evaluation_manifest_hash':file_hash(out/'evaluation.jsonl'),'reads_manifest_hash':file_hash(out/'reads.jsonl'),'scheduled_reads':sum(r['status']=='scheduled' for r in reads),'all_rows':len(reads),'statuses':dict(collections.Counter(r['status'] for r in reads))},immutable=True)
print(a.shard,len(sources),len(reads),flush=True)
