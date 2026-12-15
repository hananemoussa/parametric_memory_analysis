"""Scientific invariants checked before submitting replacement experiments."""
import json
from pathlib import Path
from memory_study.core import file_hash,write_json,digest
root=Path(__file__).resolve().parents[1]
base={s['source_id']:s for s in map(json.loads,(root/'manifests/released_fact_evals/sources.jsonl').read_text().splitlines()) if s['source_id'].startswith('rf-fictionalqa-')}
original={q['question_id']:q for q in map(json.loads,(root/'manifests/released_fact_evals/evaluation.jsonl').read_text().splitlines()) if q['dataset']=='fictionalqa'}
checks={}
for scope in ['natural_preservation','natural_axes','natural_wording']:
 folder=root/'manifests'/scope
 if not (folder/'selection.json').exists():raise ValueError('Unsealed scope '+scope)
 count=0
 for shard in sorted((folder/'shards').iterdir()):
  cfg=json.loads((shard/'config.json').read_text())
  for name,key in [('sources','source_manifest_hash'),('evaluation','evaluation_manifest_hash'),('reads','reads_manifest_hash')]:assert file_hash(shard/(name+'.jsonl'))==cfg[key]
  sources={s['source_id']:s for s in map(json.loads,(shard/'sources.jsonl').read_text().splitlines())}
  assert all(set(s)=={'source_id','family_id','split','title','text'} for s in sources.values())
  qs={q['question_id']:q for q in map(json.loads,(shard/'evaluation.jsonl').read_text().splitlines())}
  reads=list(map(json.loads,(shard/'reads.jsonl').read_text().splitlines()));assert len(reads)==cfg['all_rows']
  for sid,s in sources.items():
   if sid in base:assert s==base[sid]
   elif sid.startswith('rf-fictionalqa-'):
    target=sid.split('--')[0];assert base[target]['text'] in s['text']
   assert 'CATEGORY=' not in s['text'] and 'VALUE=' not in s['text']
  for row in reads:
   assert row['source_id'] in sources and row['question_id'] in qs
   if scope!='natural_preservation':
    q=qs[row['question_id']];assert len(q['options'])==4 and q['options'][q['target_idx']]==q['gold']
    assert all(row['continuation_token_ids'])
    if row['status']=='scheduled':assert len(row['prompt_token_ids'])+max(64,max(map(len,row['continuation_token_ids'])))<=32768
    else:assert row['status']=='unsupported' and row['condition']=='C'
    canonical=q.get('paired_question_id',q['question_id'].split('--')[0])
    if canonical in original:
     oq=original[canonical];assert q['options']==oq['options'] and q['gold']==oq['gold']
     if q.get('question_form')!='alternate':assert q['question']==oq['question']
  if scope!='natural_preservation':
   for qid in qs:
    free=[x['prompt_token_ids'] for x in reads if x['question_id']==qid and x['condition'] in ('B','M0','P')];assert free and all(x==free[0] for x in free)
  count+=len(reads)
 checks[scope]={'shards':len(list((folder/'shards').iterdir())),'reads':count,'selection_sha256':file_hash(folder/'selection.json')}
selection=json.loads((root/'manifests/natural_axes/selection.json').read_text());parts=selection['partitions'];assert len(set(sum(parts.values(),[])))==sum(map(len,parts.values()))
sources={s['source_id']:s for s in map(json.loads,(root/'manifests/natural_axes/sources.jsonl').read_text().splitlines())}
for sid in base:assert sources[sid+'--identical']['text']==sources[sid+'--length4096']['text'] and sources[sid+'--irrelevant']['text']!=sources[sid+'--length4096']['text']
old_probes=list(map(json.loads,(root/'manifests/analysis_round1/preservation/probes.jsonl').read_text().splitlines()));new_probes=list(map(json.loads,(root/'manifests/natural_preservation/probes.jsonl').read_text().splitlines()));assert old_probes==new_probes
write_json(root/'reports/natural_replacement_validation.json',{'status':'ok','checks':checks,'invariants':['Source-only writer schema; unchanged released documents/questions/options; intact target text in packed contexts; official four-option targets; no-memory/disabled/active prompt parity; context-limit exclusions; disjoint event partitions; identical-source control; unchanged preservation probes'],'check_script_sha256':file_hash(__file__)})
print(json.dumps(checks,indent=2))
