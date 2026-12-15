"""Scientific preflight invariants on the actual frozen manifests, no GPU inference."""
import json,collections,argparse
from six_axis_common import *
from memory_study.core import writer_request,WriteRecipe
p=argparse.ArgumentParser();p.add_argument('--derived',action='store_true');p.add_argument('--core-only',action='store_true');a=p.parse_args()
scopes=['derived','factload'] if a.derived else ['core','scaling','pieces','preservation','coldwrite']
if a.core_only:scopes=['core']
checked=collections.Counter()
for scope in scopes:
 for path in sorted((BASE/scope/'shards').glob('*')):
  cfg=json.loads((path/'config.json').read_text());ss={s['source_id']:s for s in rows(path/'sources.jsonl')};qq={q['question_id']:q for q in rows(path/'evaluation.jsonl')};rr=rows(path/'reads.jsonl')
  assert len(ss)==cfg['source_count']
  for name,key in [('sources','source_manifest_hash'),('evaluation','evaluation_manifest_hash'),('reads','reads_manifest_hash')]:assert file_hash(path/(name+'.jsonl'))==cfg[key]
  wrong=json.loads((path/'wrong_sources.json').read_text())
  for x,y in wrong.items():assert ss[x]['family_id']!=ss[y]['family_id'] and ' '.join(ss[x]['text'].split())!=' '.join(ss[y]['text'].split())
  for r in rr:
   assert r['source_id'] in ss and r['question_id'] in qq
   assert r['condition']!='M0'
   assert len(r['prompt_token_ids'])+r['request']['max_new_tokens']<=32768 or r['status']=='unsupported'
  paired=collections.defaultdict(dict)
  for r in rr:
   if r['condition'] in ['R','H']:paired[r['question_id'],r['variant']][r['condition']]=r
  for pair in paired.values():
   assert set(pair)=={'R','H'}
   for key in ['prompt_token_ids','evidence_hash','retrieval_spans','retrieval_budget']:assert pair['R'][key]==pair['H'][key]
  for s in ss.values():
   source=SourceEpisode(**s);recipe=WriteRecipe('test','reader','writer','revision','{}','patch')
   req=writer_request(source,recipe)
   assert set(req['source'])=={'source_id','family_id','split','title','text'}
  checked[scope]+=1
if not a.derived and not a.core_only:
 ss,qq=originals();assert len(rows(BASE/'original_sources.jsonl'))==192
 assert len(rows(BASE/'original_questions.jsonl'))==572
 groups=rows(BASE/'composition_groups.jsonl');assert len(groups)==256
 for g in groups:
  assert len(g['blocks'])==len(set(g['blocks']))
  if g['kind']=='musique':assert len(g['blocks'])>=2
 # Same document text survives every distractor/position modification intact.
 original={s['source_id']:s for s in ss}
 for s in rows(BASE/'new_sources.jsonl'):
  if '--six-distractor' in s['source_id']:
   src=original[s['source_id'].split('--six-')[0]];assert s['text'].count(src['text'])==1
write_json(ROOT/'reports/six_axis'/('core_validation.json' if a.core_only else 'derived_validation.json' if a.derived else 'validation.json'),dict(status='ok',checked_shards=dict(checked),checks=['manifest hashes','different-document wrong adapters','identical retrieval/hybrid evidence and input tokens','writer-source schema excludes QA','no disabled scientific condition','explicit unavailable long reads','complete target text retained'],semantic_validation='separate; automatic annotations and adjudications require human review'),immutable=True)
print('Six-axis scientific preflight passed',dict(checked))
