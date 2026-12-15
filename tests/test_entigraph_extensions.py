import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'third_party/entigraph'))
from memory_study.evaluation.entigraph_extensions import evidence_prompt,retrieval_query,candidate_continuations,preservation_prompt
from memory_study.evaluation.entigraph import prompt_for

def fixture():return {'question':'Which object was moved?','options':['a','b','c','d'],'gold':'B','hard':True,'metadata_context':'In the context of a book,'}

def test_retrieval_has_no_gold_options_or_routing():
 row=fixture();before=retrieval_query(row)
 row.update(gold='D',options=['private']*4,source_id='other',metadata_context='different')
 assert retrieval_query(row)==before=='Which object was moved?'

def test_evidence_preserves_native_question_and_changes_prompt():
 row=fixture();original=prompt_for(row);rendered=evidence_prompt(row,'[tokens 0:2]\nsource words')
 assert rendered.endswith(original[original.rindex('### Question'):])
 assert 'Evidence:\n[tokens 0:2]\nsource words' in rendered
 assert rendered!=original

def test_preservation_prompt_excludes_answers():
 q={'question':'What follows?','answers':['secret'],'probe_id':'hidden'}
 assert preservation_prompt(q)=='What follows?'

def test_native_llama_candidate_boundaries():
 import json
 from transformers import AutoTokenizer
 assets=json.loads((ROOT/'reports/entigraph_artifact_preparation.json').read_text())
 tok=AutoTokenizer.from_pretrained(assets['models']['entigraph_base']['local_path'],local_files_only=True)
 probes=list(map(json.loads,(ROOT/'manifests/analysis_round1/preservation/probes.jsonl').read_text().splitlines()))
 for q in probes:
  ids,candidates=candidate_continuations(tok,preservation_prompt(q),q.get('candidate_labels',[]))
  assert len(ids)+q['max_new_tokens']<=8192
  for c in candidates:assert ids+c['token_ids']==tok.encode(q['question']+' '+c['label'],add_special_tokens=True)
