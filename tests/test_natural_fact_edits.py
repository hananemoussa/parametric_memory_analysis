import collections,json,unittest
from pathlib import Path
from memory_study.core import SourceEpisode,file_hash
from memory_study.analysis.natural_fact_edits import paired_summary
from memory_study.evaluation.released_facts import BIO
ROOT=Path(__file__).resolve().parents[1];M=ROOT/'manifests/natural_fact_edits'
def rows(name):return list(map(json.loads,(M/name).read_text().splitlines()))
class NaturalFactEditsTests(unittest.TestCase):
 def test_exact_nested_edits_and_question_mapping(self):
  sources={r['source_id']:SourceEpisode(**r) for r in rows('sources.jsonl')};qs=rows('evaluation.jsonl');plans=rows('edit_plans.jsonl')
  self.assertEqual(len(sources),256);self.assertEqual(len(qs),1536)
  grouped=collections.defaultdict(list)
  for q in qs:grouped[q['source_id']].append(q)
  for p in plans:
   for n in range(4):
    sid=p['family_id']+f'--edit{n}';facts=list(p['original_facts'])
    for c in p['changes'][:n]:
     facts[c['fact_index']]=c['edited_sentence'];self.assertNotEqual(BIO.normalize_answer(c['old_answer']),BIO.normalize_answer(c['new_answer']))
    self.assertEqual(sources[sid].text,' '.join(facts));self.assertEqual(sum(x!=y for x,y in zip(facts,p['original_facts'])),n)
    self.assertEqual(sum(q['changed'] for q in grouped[sid]),n)
    for q in grouped[sid]:
     self.assertIn(q['gold'],q['evidence']);self.assertIn(q['evidence'],sources[sid].text)
     self.assertEqual(q['question'],grouped[p['family_id']+'--edit0'][q['fact_index']]['question'])
     if q['changed']:self.assertNotIn(q['original_gold'],sources[sid].text)
 def test_frozen_reads_and_constant_question_only_prompts(self):
  ids=collections.defaultdict(list)
  for shard in sorted((M/'shards').iterdir()):
   cfg=json.loads((shard/'config.json').read_text());self.assertEqual(cfg['scheduled_reads'],288)
   for name,key in [('sources.jsonl','source_manifest_hash'),('evaluation.jsonl','evaluation_manifest_hash'),('reads.jsonl','reads_manifest_hash'),('wrong_sources.json','wrong_sources_hash')]:self.assertEqual(file_hash(shard/name),cfg[key])
   qq={q['question_id']:q for q in map(json.loads,(shard/'evaluation.jsonl').read_text().splitlines())}
   for r in map(json.loads,(shard/'reads.jsonl').read_text().splitlines()):
    q=qq[r['question_id']]
    if r['condition'] in ['B','M0','P','W']:ids[q['paired_question_id']].append(r['prompt_token_ids']);self.assertEqual(r['request']['evidence'],'')
    self.assertEqual(len(r['continuation_token_ids']),2 if q['changed'] else 1)
  for values in ids.values():self.assertEqual(len(values),16);self.assertTrue(all(v==values[0] for v in values))
 def test_source_only_training_and_fresh_seed(self):
  for script in ['prepare_natural_fact_edit_lift_requests.py','generate_natural_fact_edit_lift_qa.py','train_natural_fact_edit_lift_source.py']:
   text=(ROOT/'scripts'/script).read_text();self.assertNotIn('evaluation.jsonl',text);self.assertNotIn('edit_plans.jsonl',text)
  text=(ROOT/'scripts/train_natural_fact_edit_lift_source.py').read_text();self.assertIn('set_seed(a.seed)',text);self.assertIn('seed{a.seed}',text)
 def test_equal_average_does_not_hide_lost_answers(self):
  def row(i,correct,changed):return dict(paired_question_id=str(i),family_id='context',exact_match=correct,changed=changed,old_answer_match=0,resource_status='ok')
  before=[row(0,1,False),row(1,1,False),row(2,0,False)];after=[row(0,1,True),row(1,0,False),row(2,1,False)]
  r=paired_summary(before,after);u=r['unchanged_facts'];self.assertEqual(u['accuracy_delta_pp'],0);self.assertEqual(u['lost_correct'],1);self.assertEqual(u['gained_correct'],1);self.assertEqual(r['changed_facts']['initially_correct_denominator'],1)
 def test_zero_initial_recall_is_not_zero_conditional_success(self):
  b=dict(paired_question_id='q',family_id='context',exact_match=0,resource_status='ok');a=dict(b,changed=True,old_answer_match=0)
  r=paired_summary([b],[a]);self.assertIsNone(r['changed_facts']['new_answer_given_initially_correct']);self.assertIsNone(r['changed_facts']['conditional_success_ci95'])
if __name__=='__main__':unittest.main()
