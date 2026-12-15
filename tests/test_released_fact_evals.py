import json,math,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import torch
from memory_study.core import file_hash,SourceEpisode
from memory_study.evaluation.released_facts import choice_metrics,generation_metrics,continuation_score,upstream_function
ROOT=Path(__file__).resolve().parents[1]
class ReleasedFactTests(unittest.TestCase):
 def test_frozen_manifests_and_source_only_boundary(self):
  path=ROOT/'manifests/released_fact_evals';all_sources=list(map(json.loads,(path/'sources.jsonl').read_text().splitlines()));self.assertEqual(len(all_sources),128)
  seen=set()
  for shard in sorted((path/'shards').iterdir()):
   cfg=json.loads((shard/'config.json').read_text())
   for name,key in [('sources.jsonl','source_manifest_hash'),('evaluation.jsonl','evaluation_manifest_hash'),('reads.jsonl','reads_manifest_hash'),('wrong_sources.json','wrong_sources_hash')]:self.assertEqual(file_hash(shard/name),cfg[key])
   sources={s['source_id']:SourceEpisode(**s) for s in map(json.loads,(shard/'sources.jsonl').read_text().splitlines())};seen.update(sources)
   wrong=json.loads((shard/'wrong_sources.json').read_text());self.assertEqual(set(wrong.values()),set(sources))
   for sid,other in wrong.items():self.assertNotEqual(sources[sid].family_id,sources[other].family_id)
   reads=list(map(json.loads,(shard/'reads.jsonl').read_text().splitlines()));self.assertEqual(len(reads),cfg['scheduled_reads'])
   for r in reads:self.assertLessEqual(len(r['prompt_token_ids'])+max(64,max(map(len,r['continuation_token_ids']))),32768)
  self.assertEqual(len(seen),128)
  for script in ['prepare_released_fact_lift_requests.py','generate_released_fact_lift_qa.py','train_released_fact_lift_source.py']:
   text=(ROOT/'scripts'/script).read_text();self.assertNotIn('evaluation.jsonl',text);self.assertNotIn('reads.jsonl',text)
 def test_official_multiple_choice_matches_configurable_task(self):
  # FictionalQA YAML uses ConfigurableTask; the dependency-light upstream method must agree.
  method=upstream_function(ROOT/'third_party/lm_eval/lm_eval/api/task.py','process_results','ConfigurableTask',{'np':np,'utils':SimpleNamespace(softmax=lambda a:np.exp(a-np.max(a))/np.exp(a-np.max(a)).sum())})
  fake=SimpleNamespace(config=SimpleNamespace(process_results=None),_metric_fn_list={'acc':None,'acc_norm':None},OUTPUT_TYPE='multiple_choice',multiple_input=False,multiple_target=False,doc_to_choice=lambda d:d['choices'],doc_to_target=lambda d:d['gold'])
  rng=np.random.default_rng(7)
  for _ in range(30):
   choices=['x','a long answer','中','short'];gold=int(rng.integers(4));ll=rng.normal(size=4).tolist()
   self.assertEqual(choice_metrics(choices,gold,ll),method(fake,{'choices':choices,'gold':gold},[(v,False) for v in ll]))
 def test_official_generation(self):
  self.assertEqual(generation_metrics('A: The Paris. <url>not-an-answer</url>','Paris')['exact_match'],1.)
  self.assertEqual(generation_metrics('Rome','Paris')['answer_f1'],0.)
 def test_continuation_loss_alignment(self):
  class Model:
   def __call__(self,input_ids,**kw):return SimpleNamespace(logits=torch.zeros(1,input_ids.shape[1],11))
  r=continuation_score(Model(),torch.tensor([[1,2,3]]),[4,5],{})
  self.assertAlmostEqual(r['log_likelihood'],-2*math.log(11),places=5);self.assertEqual(r['tokens'],2)


def test_nba_component_scores_require_a_single_affirmatively_asserted_choice():
    from memory_study.protocol48.benchmark72_rulearena import score_nba

    row = {"violation": True, "illegal_operation": "B", "problematic_team": "A"}
    expected = {"illegal operation": 1, "problematic team": 1}
    cases = (
        ("Answer: True. Illegal Operation: B. Problematic Team: A.", 1, expected),
        ("Answer: True. Illegal Operation: B and C. Problematic Team: A and B.", 0,
         dict.fromkeys(expected, 0)),
        ("Answer: False. Illegal Operation: B. Problematic Team: A.", 0,
         dict.fromkeys(expected, 0)),
        ("Answer: True. Illegal Operation: C. Problematic Team: A.", 0,
         {"illegal operation": 0, "problematic team": 1}),
    )
    for text, official, components in cases:
        scores = score_nba(row, text)
        assert scores["official problem accuracy"] == official
        assert {metric: scores[metric] for metric in components} == components


if __name__=='__main__':unittest.main()
