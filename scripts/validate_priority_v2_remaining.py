"""Fail-closed checks on the actual frozen data and read prompts before GPU work."""
import json,collections
from pathlib import Path
from memory_study.core import SourceEpisode,file_hash
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'manifests/priority_v2_remaining'
def rows(p):return list(map(json.loads,p.read_text().splitlines()))
def main():
 cells=json.loads((BASE/'cells.json').read_text());tasks=rows(BASE/'tasks.jsonl');assert len(tasks)==64*len(cells)
 reviews=rows(BASE/'review_items.jsonl');ann={(r['component'],r['source_id']):r for r in reviews};counts=collections.Counter();seen=set()
 for t in tasks:
  p=BASE/t['scope']/'shards'/f"{t['shard']:04d}";cfg=json.loads((p/'config.json').read_text());assert file_hash(p/'config.json')==t['config_sha256']
  for f,k in [('sources.jsonl','source_manifest_hash'),('evaluation.jsonl','evaluation_manifest_hash'),('reads.jsonl','reads_manifest_hash')]:assert file_hash(p/f)==cfg[k]
  ss={s['source_id']:SourceEpisode(**s) for s in rows(p/'sources.jsonl')};qq=rows(p/'evaluation.jsonl');rr=rows(p/'reads.jsonl');assert set(cfg['conditions'])=={'B','P','C'}
  assert all(r['status']=='scheduled' for r in rr),'Full-text read unsupported; do not silently omit in-context control'
  assert len({q['dataset'] for q in qq})==1;ds=qq[0]['dataset'];key=(t['scope'],ds,t['family_id']);assert key not in seen;seen.add(key);counts[t['scope'],ds]+=1
  assert all(q['source_id'] in ss for q in qq)
  if t['scope']=='granularity':
   assert len(ss)==1 and len(qq)==3 and len(rr)==9
   assert len({q['question'] for q in qq})==len({q['gold'] for q in qq})==1
   assert sorted(q.get('recognition','generation') for q in qq)==['broad','close','generation']
  else:
   assert len(ss)==3 and len(qq)==9 and len(rr)==27
   original=next(s for k,s in ss.items() if k.endswith('--r2-original'));edited=next(s for k,s in ss.items() if k.endswith('--r2-edit1'));repeat=next(s for k,s in ss.items() if k.endswith('--r2-repeat'));sid=original.source_id.removesuffix('--r2-original');a=ann['edit',sid]['annotation']
   assert original.text==repeat.text and edited.text==original.text.replace(a['old'],a['new']) and original.text!=edited.text
   for role in ['target','unchanged0','unchanged1']:
    qs=[q for q in qq if q['question_role']==role];assert len(qs)==3 and len({q['question'] for q in qs})==1
    if role!='target':assert len({q['gold'] for q in qs})==1
    qids={q['question_id'] for q in qs};tokens=[r['prompt_token_ids'] for r in rr if r['question_id'] in qids and r['condition'] in ['B','P']];assert len(tokens)==6 and all(v==tokens[0] for v in tokens)
 assert set(counts.values())=={64} and set(counts)=={('edits' if c=='edit' else 'granularity',ds) for ds,c in cells}
 for s in rows(BASE/'sources.jsonl'):SourceEpisode(**s)
 print('Validated independently complete document experiments, nested question pairs, single edits, 2 unchanged questions, identical query tokens and all full-text controls.')
if __name__=='__main__':main()
