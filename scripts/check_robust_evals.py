"""Audit the causal contrasts and official metric boundary before GPU submission."""
import collections,json,sys
from pathlib import Path
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];base=root/'manifests/robust_evals'
selection=json.loads((base/'selection.json').read_text());assert selection['contexts']==448 and selection['shards']==56
sources={s['source_id']:s for s in map(json.loads,(base/'sources.jsonl').read_text().splitlines())};meta={s['source_id']:s for s in map(json.loads,(base/'provenance.jsonl').read_text().splitlines())}
assert all(set(s)=={'source_id','family_id','split','title','text'} for s in sources.values())
read_count=collections.Counter();paired_prompts={};original_sources={s['source_id']:s for s in map(json.loads,(root/'manifests/released_fact_evals/sources.jsonl').read_text().splitlines())}
for sid in list(sources)[:64]:assert sources[sid]==original_sources[sid]
for path in sorted((base/'shards').iterdir()):
 cfg=json.loads((path/'config.json').read_text())
 for name,key in [('sources','source_manifest_hash'),('evaluation','evaluation_manifest_hash'),('reads','reads_manifest_hash')]:assert file_hash(path/(name+'.jsonl'))==cfg[key]
 qs={q['question_id']:q for q in map(json.loads,(path/'evaluation.jsonl').read_text().splitlines())};reads=list(map(json.loads,(path/'reads.jsonl').read_text().splitlines()));assert len(reads)==cfg['all_rows']
 prompts=collections.defaultdict(list)
 for row in reads:
  q=qs[row['question_id']];read_count[row['status']]+=1
  assert row['source_id'] in sources and row['question_id'] in qs
  assert row['status'] in ('scheduled','not_applicable')
  assert len(row['prompt_token_ids'])+max(q['max_new_tokens'],max(map(len,row['continuation_token_ids'])))<=32768
  if row['status']=='not_applicable':assert row['condition']=='O' and not q['evidence']
  # Readout varies only decoding/scoring, never the input prompt.
  prompts[row['question_id'],row['condition']].append(row['prompt_token_ids'])
  if row['condition'] in ('B','M0','P'):
   key=(q.get('paired_question_id',q.get('official_id',q['base_question_id'])),q.get('probe'),q.get('hop_index'),q['prompt_form'],row['variant'])
   old=paired_prompts.setdefault(key,row['prompt_token_ids']);assert old==row['prompt_token_ids']
  if row['variant']=='multiple_choice':assert q['options'][q['target_idx']]==q['gold']
 for values in prompts.values():assert all(v==values[0] for v in values)
 assert sum(r['status']=='scheduled' for r in reads)==cfg['scheduled_reads']
assert dict(read_count)==selection['counts']
plans=list(map(json.loads,(base/'fictionalqa_edit_plans.jsonl').read_text().splitlines()));assert len(plans)==64
for p in plans:
 original=sources[p['family_id']+'--edit0']['text']
 for version in [1,2,3]:
  text=original
  for e in sorted(p['edits'][:version],key=lambda e:-e['start']):text=text[:e['start']]+e['new']+text[e['end']:]
  assert text==sources[p['family_id']+f'--edit{version}']['text']
mu=list(map(json.loads,(base/'musique_official_records.jsonl').read_text().splitlines()));assert len(mu)==128
for r in mu:
 sid='robust-musique-'+r['id']+('--answerable' if r['answerable'] else '--unanswerable')
 assert sources[sid]['text']=='\n\n'.join(p['title']+'\n'+p['paragraph_text'] for p in r['paragraphs'])
 assert len(r['paragraphs'])==20
# These assertions guard against perfect scores from always abstaining or failed reads.
sys.path.insert(0,str(root/'third_party/musique'))
from metrics.group_answer_sufficiency import GroupAnswerSufficiencyMetric
from memory_study.evaluation.released_facts import choice_metrics
for predictions,expected in [([True,False],1.),([False,False],0.),([True,True],0.),([True,-1],0.)]:
 metric=GroupAnswerSufficiencyMetric()
 for gold,pred in zip([True,False],predictions):metric('Paris',['Paris'],pred,gold,'paired_question')
 assert metric.get_metric()['f1']==expected
assert choice_metrics(['Yes','No'],0,[-1.,-2.])['acc']==1.
write_json(root/'reports/robust_evals/validation.json',{'status':'ok','sources':448,'read_status_counts':dict(read_count),'checks':['Source-only writer schema','Three prompts fully crossed with two readouts on identical tokens','P/M0/B prompt parity','Identical question-only prompts across every factual edit and answerability pair','Every literal edit reconstructs exactly from recorded offsets','All20 MuSiQue paragraphs preserved; annotations excluded from writer text','Every prompt and full candidate fits without truncation','Official paired sufficiency metric rejects always-yes, always-no and operational failure','Official MC scorer supports the binary likelihood probe'],'script_sha256':file_hash(__file__)})
print('PASS robust scientific invariants',dict(read_count),flush=True)
