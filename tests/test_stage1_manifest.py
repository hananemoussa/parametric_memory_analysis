import json,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def rows(name):return [json.loads(l) for l in (ROOT/'manifests'/name).read_text().splitlines()]
def test_common_reads_and_evidence():
 data=rows('stage1_reads.jsonl');index={(r['question_id'],r['variant'],r['condition']):r for r in data}
 for r in data:
  if r['condition']=='R':
   other=index[r['question_id'],r['variant'],'H'];assert r['prompt_token_ids']==other['prompt_token_ids'];assert r['evidence_hash']==other['evidence_hash'];assert r['retrieval_spans']==other['retrieval_spans']
  if r['condition']=='P':
   for c in ['B','M0','W']:assert r['prompt_token_ids']==index[r['question_id'],r['variant'],c]['prompt_token_ids']
 assert len(data)==1096 and sum(r['status']=='scheduled' for r in data)==1092
 assert all('gold' not in r['request'] and 'answers' not in r['request'] for r in data)
def test_balanced_matched_choice_probes():
 gold={q['question_id']:q for q in rows('stage1_evaluation.jsonl')};groups=collections.defaultdict(list)
 for c in rows('stage1_choice_gold.jsonl'):
  q=gold[c['question_id']];assert len(c['options'])==len(set(c['options']))==8;assert c['options'][ord(c['correct_letter'])-65]==q['gold']
  if q['answer_type']=='value':assert len({v.split('-')[0] for v in c['options']})==1
  groups[q['source_id'],q['answer_type']].append(c['correct_letter'])
 assert len(groups)==8 and all(sorted(v)==list('ABCDEFGH') for v in groups.values())
def test_source_only_writes_and_matched_derangement():
 sources={s['source_id']:s for s in rows('stage1_sources.jsonl')};wrong=json.loads((ROOT/'manifests/stage1_wrong_sources.json').read_text())
 assert len(sources)==8 and set(wrong)==set(wrong.values())==set(sources)
 for sid,s in sources.items():
  assert set(s)=={'source_id','family_id','split','title','text'} and s['split']=='dev'
  assert wrong[sid]!=sid and wrong[sid].split('-')[0]==sid.split('-')[0]
