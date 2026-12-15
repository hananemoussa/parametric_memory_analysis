import unittest,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from summarize_priority_v2 import summarize
from memory_study.core import SourceEpisode,WriteRecipe,memory_key
class PriorityV2Tests(unittest.TestCase):
 def test_precision_can_be_lost_without_coarse_loss(self):
  r=dict(study_task='granularity_v2',dataset='qasper',method='ga',condition='P',family_id='doc',seed=42,variant='generation',coarse_correct=True,fine_correct=False,resource_status='ok')
  s=summarize([r])[0];self.assertEqual(s['metrics']['coarse_minus_fine']['mean'],1);self.assertEqual(s['metrics']['fine_correct']['mean'],0)
 def test_seed_replicates_do_not_inflate_document_count_and_unchanged_loss_is_visible(self):
  rr=[]
  for seed in [42,43,44]:
   for version in ['original','edited']:
    for role in ['target','unchanged0','unchanged1']:
     correct=(role=='target' and version=='original') or (role=='unchanged0' and version=='original') or (role=='unchanged1' and version=='edited')
     rr.append(dict(study_task='single_fact_edit_v2',dataset='qasper',method='lift',condition='P',family_id='doc',seed=seed,variant='generation',version=version,question_role=role,correct=correct,old_asserted=role=='target',raw_output='answer',resource_status='ok'))
  s=summarize(rr)[0];self.assertEqual(s['documents'],1);self.assertEqual(s['metrics']['new_correct']['n_documents'],1);self.assertEqual(s['metrics']['unchanged_accuracy_delta']['mean'],0);self.assertEqual(s['metrics']['unchanged_lost_correct_unconditional']['mean'],.5);self.assertEqual(s['metrics']['correct_before_and_after']['mean'],0)
 def test_fresh_source_ids_force_real_rewrite(self):
  a=SourceEpisode('original','doc','test','Title','One fact.');b=SourceEpisode('repeat','doc','test','Title','One fact.')
  recipe=WriteRecipe('ga','reader','writer','code','{}','hash',42)
  self.assertEqual(a.source_hash,b.source_hash);self.assertNotEqual(memory_key(a,recipe),memory_key(b,recipe))
 def test_source_only_teacher_and_training(self):
  for name in ['prepare_priority_v2_lift_requests.py','generate_priority_v2_lift_qa.py','train_priority_v2_lift_source.py']:
   s=(ROOT/'scripts'/name).read_text();self.assertNotIn('evaluation.jsonl',s);self.assertNotIn('review_items.jsonl',s);self.assertNotIn('candidates.jsonl',s)
 def test_candidate_pools_are_unique_and_keep_original_64(self):
  for ds in ['qasper','multifieldqa','fictionalqa']:
   rows=list(map(json.loads,(ROOT/'manifests/priority_v2'/f'{ds}-candidates.jsonl').read_text().splitlines()));self.assertGreaterEqual(len(rows),64);self.assertEqual(sum(r['existing_document'] for r in rows),64);self.assertTrue(all(r['existing_document'] for r in rows[:64]));self.assertEqual(len({r['source']['family_id'] for r in rows}),len(rows));self.assertEqual(len({r['source_text_sha256'] for r in rows}),len(rows))
if __name__=='__main__':unittest.main()

class FrozenManifestIntegrationTests(unittest.TestCase):
 def test_actual_sealer_and_validator(self):
  import tempfile,runpy
  from unittest.mock import patch
  from memory_study.core import write_json,file_hash
  import priority_v2_common as common
  class Tok:
   def apply_chat_template(self,messages,**kwargs):return '<user>'+messages[0]['content']+'</user><assistant>'
   def encode(self,text,**kwargs):return list(text.encode())
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);base=root/'manifests/priority_v2';base.mkdir(parents=True);rep=root/'reports/priority_v2'
   for ds in ['qasper','multifieldqa','fictionalqa']:
    pool=[]
    for i in range(64):
     sid=ds+str(i);text='The study enrolled 1250 people. It began in 1991. It took place in France.';source=dict(source_id=sid,family_id=sid,split='test',title='Document',text=text);pool.append(dict(source=source))
     gran=dict(question='How many people were enrolled?',fine_answer='1250',fine_aliases=[],coarse_answer='1000 to 9999',hierarchy=dict(type='quantity',lower=1000,upper=10000,unit='people'),evidence='The study enrolled 1250 people.',broad_distractors=['12','125','12500'],close_distractors=['1200','1300','1400'])
     edit=dict(old='1250',new='1350',old_answer='1250',new_answer='1350',question=gran['question'],unchanged=[dict(question='When did it begin?',answer='1991',evidence='It began in 1991.'),dict(question='Where did it take place?',answer='France',evidence='It took place in France.')])
     write_json(rep/'annotations'/ds/f'{i:04d}.json',dict(source_hash=SourceEpisode(**source).source_hash,selected=dict(granularity=gran,edit=edit)))
    common.freeze(base/(ds+'-candidates.jsonl'),pool);write_json(rep/(ds+'-selection.json'),dict(status='ready',counts=dict(granularity=64,edit=64),selected_indices=dict(granularity=list(range(64)),edit=list(range(64))),candidate_manifest_sha256=file_hash(base/(ds+'-candidates.jsonl'))))
   with patch.object(common,'ROOT',root),patch.object(common,'BASE',base),patch.object(common,'tokenizer',return_value=Tok()):runpy.run_path(str(ROOT/'scripts/seal_priority_v2.py'))
   module=runpy.run_path(str(ROOT/'scripts/validate_priority_v2.py'));main=module['main'];main.__globals__.update(ROOT=root,BASE=base);main()
   self.assertEqual(len(common.rows(base/'tasks.jsonl')),384);self.assertEqual(len(common.rows(base/'sources.jsonl')),576)
