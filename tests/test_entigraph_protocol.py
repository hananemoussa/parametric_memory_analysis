import sys,types,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'third_party/entigraph'))
from memory_study.evaluation.entigraph import question_for,prompt_for,native_score,RecordingModel
ROW={'question':'Where is it?','options':['north','south','east','west'],'gold':'C','hard':False,'metadata_context':'In the context of "A", written by B in 1900,'}

def test_counterbalanced_choice_preserves_content_and_gold():
 for rotation in range(4):
  q=question_for(ROW,rotation)
  assert q.statement['options'][ord(q.answer)-65]=='east'
  assert native_score(ROW,['Answer: '+q.answer+'.'],1,rotation)['correct']

def test_invalid_and_native_majority():
 assert not native_score(ROW,[],1)['correct']
 assert not native_score(ROW,['unfinished'],1)['valid']
 assert native_score(ROW,['Answer: A.','Answer: C.','Answer: C.'],8)['correct']
 assert not native_score(ROW,['Answer: A.','Answer: C.'],8)['correct'] # official first-occurrence tie rule

def test_official_inference_stop_reattachment_and_recording(monkeypatch):
 class SamplingParams:
  def __init__(self,**kwargs):self.__dict__.update(kwargs)
 monkeypatch.setitem(sys.modules,'vllm',types.SimpleNamespace(LLM=object,SamplingParams=SamplingParams))
 spec=importlib.util.spec_from_file_location('native_entigraph_llama_test',ROOT/'third_party/entigraph/inference/llama.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 class Model:
  def generate(self,**kw):
   assert kw['sampling_params'].n==1 and kw['sampling_params'].temperature==0
   return [types.SimpleNamespace(outputs=[types.SimpleNamespace(text='Reason. ',stop_reason='Answer: C.'),types.SimpleNamespace(text='Unfinished',stop_reason=None)])]
 proxy=RecordingModel(Model());outputs=module.llama_forward(None,['question'],model=proxy,temperature=0.,n_samples=8)
 assert outputs==[['Reason. Answer: C.']]
 assert len(proxy.outputs[0].outputs)==2
