import unittest
import numpy as np
from memory_study.analysis.robustness import cluster_summary,conditional_gap,crossed_summary
class RobustnessTests(unittest.TestCase):
 def test_no_constituent_success_is_undefined(self):
  x=conditional_gap([(False,False),(False,True)],100);self.assertIsNone(x['gap']);self.assertIsNone(x['ci95']);self.assertEqual(x['undefined_bootstrap_draws'],100)
 def test_gap_uses_recall_denominator(self):
  x=conditional_gap([(True,False),(True,True),(False,False)],100);self.assertEqual(x['numerator'],1);self.assertEqual(x['denominator'],2);self.assertEqual(x['gap'],.5)
 def test_repetition_does_not_create_independent_contexts(self):
  x=cluster_summary({'a':[1]*100,'b':[0]},100);self.assertEqual(x['mean'],.5);self.assertEqual(x['contexts'],2)
 def test_crossed_identical_documents_retain_probe_uncertainty(self):
  x=crossed_summary(np.tile([0,1],(64,1)),1000);self.assertEqual(x['unique_probes'],2);self.assertEqual(x['ci95'],[0.,1.])
 def test_unobserved_cells_rejected(self):
  with self.assertRaises(AssertionError):crossed_summary([[1,float('nan')]],100)
if __name__=='__main__':unittest.main()
