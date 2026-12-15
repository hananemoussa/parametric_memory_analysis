import unittest,ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def checker(wave):
 tree=ast.parse((ROOT/'scripts'/('assess_'+wave+'.py')).read_text());ns={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='check'],type_ignores=[]),'scorer-check','exec'),ns);return ns['check']
class AssertionChecks(unittest.TestCase):
 def test_explicitly_negated_answer_is_not_counted_as_asserted(self):
  for wave in ['priority_v2_ready','priority_v2_remaining']:
   x=checker(wave)('edits',dict(correct=True,old_value_status='negated',new_value_status='asserted'));self.assertFalse(x['old_asserted']);self.assertTrue(x['new_asserted'])
 def test_original_reference_can_be_correct(self):
  x=checker('priority_v2_ready')('edits',dict(correct=True,old_value_status='asserted',new_value_status='negated'));self.assertTrue(x['old_asserted']);self.assertFalse(x['new_asserted'])
 def test_unresolved_alternatives_cannot_be_correct(self):
  check=checker('priority_v2_ready')
  with self.assertRaises(AssertionError):check('edits',dict(correct=True,old_value_status='unresolved',new_value_status='unresolved'))
  x=check('edits',dict(correct=False,old_value_status='unresolved',new_value_status='unresolved'));self.assertTrue(x['old_asserted'] and x['new_asserted'])
 def test_fine_without_coarse_is_invalid(self):
  with self.assertRaises(AssertionError):checker('priority_v2_ready')('granularity',dict(fine_correct=True,coarse_correct=False))
