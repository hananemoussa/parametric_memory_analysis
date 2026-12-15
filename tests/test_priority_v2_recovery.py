import unittest,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from memory_study.core import SourceEpisode
class RecoveryIndependenceTests(unittest.TestCase):
 def test_failed_benchmark_does_not_block_complete_edit_set(self):
  import tempfile,runpy
  from unittest.mock import patch
  from memory_study.core import write_json,file_hash
  import priority_v2_remaining_common as common
  class Tok:
   def apply_chat_template(self,messages,**kwargs):return '<user>'+messages[0]['content']+'</user><assistant>'
   def encode(self,text,**kwargs):return list(text.encode())
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);base=root/'manifests/priority_v2';base.mkdir(parents=True);rep=root/'reports/priority_v2_remaining'
   for ds in ['qasper','multifieldqa','fictionalqa']:
    pool=[]
    for i in range(64):
     sid=ds+str(i);text='The study enrolled 1250 people. It began in 1991. It took place in France.';source=dict(source_id=sid,family_id=sid,split='test',title='Document',text=text);pool.append(dict(source=source))
     gran=dict(question='How many people were enrolled?',fine_answer='1250',fine_aliases=[],coarse_answer='1000 to 9999',hierarchy=dict(type='quantity',lower=1000,upper=10000,unit='people'),evidence='The study enrolled 1250 people.',broad_distractors=['12','125','12500'],close_distractors=['1200','1300','1400'])
     edit=dict(old='1250',new='1350',old_answer='1250',new_answer='1350',question=gran['question'],unchanged=[dict(question='When did it begin?',answer='1991',evidence='It began in 1991.'),dict(question='Where did it take place?',answer='France',evidence='It took place in France.')])
     write_json(rep/'annotations'/ds/f'{i:04d}.json',dict(source_hash=SourceEpisode(**source).source_hash,selected=dict(granularity=gran,edit=edit)))
    common.freeze(base/(ds+'-candidates.jsonl'),pool);write_json(rep/(ds+'-selection.json'),dict(status='ready',counts=dict(granularity=64,edit=64),selected_indices=dict(granularity=list(range(64)),edit=list(range(64))),candidate_manifest_sha256=file_hash(base/(ds+'-candidates.jsonl'))))
   (rep/'multifieldqa-selection.json').unlink()
   with patch.object(common,'ROOT',root),patch.object(common,'BASE',base),patch.object(common,'tokenizer',return_value=Tok()):runpy.run_path(str(ROOT/'scripts/seal_priority_v2_remaining.py'))
   module=runpy.run_path(str(ROOT/'scripts/validate_priority_v2_remaining.py'));main=module['main'];main.__globals__.update(ROOT=root,BASE=base);main()
   self.assertEqual(len(common.rows(base/'tasks.jsonl')),64);self.assertEqual(len(common.rows(base/'sources.jsonl')),128)
