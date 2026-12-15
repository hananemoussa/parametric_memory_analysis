"""Local model interface; unchanged upstream BioCite and lm-eval metric functions."""
import ast, importlib.util
from pathlib import Path
from typing import Iterable
import numpy as np

ROOT=Path(__file__).resolve().parents[3]

def continuation_score(reader, prompt_ids, suffix, kwargs):
    import torch
    continuation=torch.tensor([suffix],device=prompt_ids.device)
    full=torch.cat([prompt_ids,continuation],dim=1)
    with torch.inference_mode():
        logits=reader(input_ids=full,attention_mask=torch.ones_like(full),use_cache=False,**kwargs).logits[:,prompt_ids.shape[-1]-1:-1,:].float()
        nll=torch.nn.functional.cross_entropy(logits.reshape(-1,logits.shape[-1]),continuation.reshape(-1),reduction='sum').item()
        greedy=bool(torch.equal(logits.argmax(-1),continuation))
    return dict(log_likelihood=-nll,tokens=len(suffix),greedy=greedy)

def upstream_function(path, name, class_name=None, namespace=None):
    """Execute the exact pinned function AST without importing unrelated training dependencies."""
    tree=ast.parse(path.read_text())
    nodes=tree.body if class_name is None else next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==class_name).body
    node=next(n for n in nodes if isinstance(n,ast.FunctionDef) and n.name==name)
    scope={} if namespace is None else dict(namespace)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),scope)
    return scope[name]

_spec=importlib.util.spec_from_file_location('official_biocite_qa',ROOT/'third_party/biocite/utils/qa_eval.py')
BIO=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(BIO)
extract_answer=upstream_function(ROOT/'third_party/biocite/utils/eval.py','extract_answer')
MC=upstream_function(ROOT/'third_party/lm_eval/lm_eval/api/task.py','process_results','MultipleChoiceTask',{'np':np,'Iterable':Iterable})

def generation_metrics(prediction,gold):
    prediction=extract_answer(prediction)
    return {'exact_match':float(BIO.exact_match_score(prediction,gold)), 'answer_f1':float(BIO.f1_score(prediction,gold)[0])}

def choice_metrics(choices,gold,likelihoods):
    assert len(choices)==len(likelihoods) and all(choices) and 0<=gold<len(choices)
    return MC(None,{'choices':choices,'gold':gold},[(v,False) for v in likelihoods])
