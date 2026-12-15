"""Identical frozen preservation probes on the two released base checkpoints."""
import argparse,json,os,time,traceback
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer,StoppingCriteria,StoppingCriteriaList
from memory_study.core import digest,file_hash,write_json
from memory_study.evaluation.entigraph_extensions import preservation_prompt,candidate_continuations
from grade_school_math.dataset import extract_answer
from instruction_following_eval.evaluation_lib import InputExample,test_instruction_following_strict,test_instruction_following_loose
class Stop(StoppingCriteria):
 def __init__(self,tok,start,strings):self.tok,self.start,self.strings=tok,start,strings
 def __call__(self,input_ids,scores,**kw):return any(s in self.tok.decode(input_ids[0,self.start:],skip_special_tokens=False) for s in self.strings)
p=argparse.ArgumentParser();p.add_argument('--role',required=True,choices=['entigraph_base','entigraph']);a=p.parse_args();root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'configs/entigraph_extensions.json').read_text());assets=json.loads((root/'reports/entigraph_artifact_preparation.json').read_text());data=root/cfg['preservation_probe_manifest'];qs=list(map(json.loads,data.read_text().splitlines()));assert len(qs)==290
code={str(f.relative_to(root)):file_hash(f) for f in [Path(__file__),root/'src/memory_study/evaluation/entigraph_extensions.py',root/'third_party/gsm8k/grade_school_math/dataset.py',root/'third_party/ifeval/instruction_following_eval/evaluation_lib.py']}
run=digest({'role':a.role,'config':cfg,'probes':file_hash(data),'code':code})[:20];out=root/'results/entigraph_extensions'/run;out.mkdir(parents=True,exist_ok=True);cache=root/'work/analysis_round1/entigraph_extensions/preservation'/run;cache.mkdir(parents=True,exist_ok=True);status=root/'reports/entigraph'/f'preservation-{a.role}.json';report={'status':'running','role':a.role,'run_id':run,'planned_reads':len(qs),'job_id':os.environ.get('SLURM_JOB_ID')};write_json(status,report)
write_json(out/'run_manifest.json',{'role':a.role,'config':cfg,'code':code,'probes_sha256':file_hash(data),'checkpoint':assets['models'][a.role],'dtype':'bfloat16','attention':'sdpa','prompt_policy':'Frozen raw five-shot/probe text with native BOS; no chat template or instruction tuning','candidate_scoring':'Sum of exact continuation-token log probabilities; no one-token assumption','environment':file_hash(root/'environments/ga.lock')},immutable=True)
try:
 tok=AutoTokenizer.from_pretrained(assets['models']['entigraph_base']['local_path'],local_files_only=True);start=time.perf_counter();model=AutoModelForCausalLM.from_pretrained(assets['models'][a.role]['local_path'],torch_dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).cuda().eval();model.requires_grad_(False);torch.cuda.synchronize();report['load_seconds']=time.perf_counter()-start;rows=[]
 for q in qs:
  path=cache/(q['probe_id']+'.json')
  if path.exists():rows.append(json.loads(path.read_text()));continue
  prompt=preservation_prompt(q);ids,candidates=candidate_continuations(tok,prompt,q.get('candidate_labels',[]));assert len(ids)+q['max_new_tokens']<=8192
  t=time.perf_counter();tokens=torch.tensor([ids],device='cuda');scores=[]
  with torch.inference_mode():
   if candidates:
    for candidate in candidates:
     full=torch.tensor([ids+candidate['token_ids']],device='cuda');logits=model(input_ids=full).logits[0,len(ids)-1:-1].float();target=torch.tensor(candidate['token_ids'],device='cuda');scores.append(float(logits.log_softmax(-1).gather(-1,target[:,None]).sum()))
    raw=candidates[max(range(len(scores)),key=lambda i:scores[i])]['label'];gen=[]
   else:
    criteria=StoppingCriteriaList([Stop(tok,len(ids),q.get('stop_strings',[]))]);output=model.generate(input_ids=tokens,attention_mask=torch.ones_like(tokens),do_sample=False,max_new_tokens=q['max_new_tokens'],pad_token_id=tok.eos_token_id,stopping_criteria=criteria);gen=output[0,len(ids):].tolist();raw=tok.decode(gen,skip_special_tokens=True)
  torch.cuda.synchronize();row={'probe_id':q['probe_id'],'dataset':q['dataset'],'role':a.role,'prompt_sha256':digest(prompt),'prompt_token_sha256':digest(ids),'prompt_tokens':len(ids),'candidate_log_likelihoods':scores,'candidates':candidates,'raw_output':raw,'generated_tokens':gen,'seconds':time.perf_counter()-t,'output_limit':len(gen)==q['max_new_tokens'],'status':'ok'}
  if q['dataset']=='mmlu_pro':row['score']=float(raw==q['answers'][0])
  elif q['dataset']=='gsm8k':row['score']=float(extract_answer(raw)==extract_answer(q['answers'][0]))
  else:
   example=InputExample(**q['ifeval_input']);responses={example.prompt:raw};strict=test_instruction_following_strict(example,responses);loose=test_instruction_following_loose(example,responses);row.update(score=float(strict.follow_all_instructions),prompt_level_loose=float(loose.follow_all_instructions),instruction_strict=strict.follow_instruction_list,instruction_loose=loose.follow_instruction_list)
  write_json(path,row,immutable=True);rows.append(row);report.update(completed_reads=len(rows));write_json(status,report)
 (out/'predictions.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows));report.update(status='ok',completed_reads=len(rows),hardware=torch.cuda.get_device_name(),predictions_sha256=file_hash(out/'predictions.jsonl'));write_json(status,report)
except Exception as e:report.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(status,report);raise
