"""Preserve the unused first construction; repair block position bands before frozen reads."""
import json,shutil
from pathlib import Path
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.data.fixtures import make_records
from memory_study.data.round_variants import build_at_positions,exact_tail,positions
root=Path(__file__).resolve().parents[1];base=root/'manifests/analysis_round1';old=base/'variants_draft_v1';out=base/'variants'
if not old.exists():
 assert not list(out.glob('shards/*/config.json')),'Cannot repair after reads freeze'
 out.rename(old)
out.mkdir(exist_ok=True)
prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
ss=list(map(json.loads,(old/'sources.jsonl').read_text().splitlines()));qs=list(map(json.loads,(old/'evaluation.jsonl').read_text().splitlines()));ledger=list(map(json.loads,(old/'construction.jsonl').read_text().splitlines()));smap={s['source_id']:s for s in ss};lmap={r['source_id']:r for r in ledger};original={r['source_id']:r for r in map(json.loads,(base/'construction.jsonl').read_text().splitlines())}
def replace_source(sid,text,records):
 s=smap[sid];s['text']=text;source=SourceEpisode(**s);r=lmap[sid];r['source_sha256']=source.source_hash;r['source_tokens']=len(tok.encode(text,add_special_tokens=False));r['record_positions']=positions(tok,text,records)
for index in range(64):
 family=f'round1-synthetic-{index:03d}';records=make_records(20261113+100000+index,32);hay=Path(original[family]['haystack_path']).read_text();hids=tok.encode(hay,add_special_tokens=False);blocks=[]
 for b in range(4):
  h=tok.decode(hids[b*8192:(b+1)*8192],skip_special_tokens=False);block=build_at_positions(tok,h,records[b*8:(b+1)*8],[.025+.125*j for j in range(8)],4096);blocks.append(block);replace_source(family+f'--block{b}',block,records[b*8:(b+1)*8])
 full=''.join(blocks);assert tok.encode(full,add_special_tokens=False)==sum([tok.encode(b,add_special_tokens=False) for b in blocks],[]);assert len(tok.encode(full,add_special_tokens=False))==16384;replace_source(family+'--length16384',full,records)
 anchor=1;sentence=records[anchor]['sentence'];without=full.replace(sentence,'',1)
 for fraction in [.1,.5,.9]:
  offsets=tok(without,add_special_tokens=False,return_offsets_mapping=True).offset_mapping;cut=offsets[int(16384*fraction)][0]
  for i,r in enumerate(records):
   if i==anchor:continue
   start=without.index(r['sentence']);stop=start+len(r['sentence'])
   if start<cut<stop:cut=stop
  body=without[:cut]+'\n'+sentence+'\n'+without[cut:];last=max(body.index(r['sentence'])+len(r['sentence']) for r in records);text=exact_tail(tok,body[:last],body[last:]+tok.decode(hids[40000:41024]),16384);replace_source(family+f'--position{int(fraction*100)}',text,records)
 old_bands={r['record_index']:int(5*r['relative_position']) for r in original[family]['record_positions']}
 for length in [16384,32000,64000,128000]:
  for r in lmap[family+f'--length{length}']['record_positions']:
   if r['record_index'] in [1,5,9,13,17,21,25,29]:assert r['position_band']==old_bands[r['record_index']],(family,length,r,old_bands)
 print(family,'bands verified',flush=True)
for q in qs:
 index=q['record_index']+(int(q['source_id'].rsplit('--block',1)[1])*8 if '--block' in q['source_id'] else 0);q['global_record_index']=index;q['paired_question_id']=f"{q['family_id']}-r{index}-{q['answer_type']}"
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==content
 else:path.write_text(content)
for name,rows in [('sources',ss),('evaluation',qs),('construction',ledger)]:freeze(out/(name+'.jsonl'),rows)
for shard in range(32):
 ids={s['source_id'] for s in ss if s['family_id'] in [f'round1-synthetic-{shard*2:03d}',f'round1-synthetic-{shard*2+1:03d}']};p=out/'shards'/f'{shard:03d}';freeze(p/'sources.jsonl',[s for s in ss if s['source_id'] in ids]);freeze(p/'evaluation.jsonl',[q for q in qs if q['source_id'] in ids]);shutil.copyfile(old/'shards'/f'{shard:03d}'/'wrong_sources.json',p/'wrong_sources.json')
shutil.copyfile(old/'shards.json',out/'shards.json');selection=json.loads((old/'selection.json').read_text());selection.update(source_hash=file_hash(out/'sources.jsonl'),eval_hash=file_hash(out/'evaluation.jsonl'),construction_revision=2,unused_previous_construction=str(old),all_anchor_position_bands_verified=True,previous_construction_used_for_model_evaluation=False);write_json(out/'selection.json',selection,immutable=True)
print('SEALED corrected1024 sources; no source facts/questions or writer recipes changed',flush=True)
