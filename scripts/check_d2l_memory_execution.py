"""Development-only check of official iterative inference and local chunk microbatching."""
import json,os,time,traceback
from pathlib import Path
from dataclasses import asdict
import torch
from memory_study.core import *
from memory_study.writers.d2l import load_d2l,preprocess,D2LWriter
root=Path(__file__).resolve().parents[1]
report={'status':'running','job_id':os.environ.get('SLURM_JOB_ID'),'wrapper_hash':file_hash(root/'src/memory_study/writers/d2l.py')}
out=root/'reports/analysis_round1/d2l_memory_execution.json'
try:
 model,tok,ctx_tok,gate=load_d2l(root)
 source=SourceEpisode(**json.loads((root/'manifests/stage1_sources.jsonl').read_text().splitlines()[0]))
 assert source.split=='dev'
 fields,_=preprocess(source,ctx_tok);fields={k:v.to(model.device) for k,v in fields.items()}
 # Compare the same two chunk rows across native execution modes, without golds.
 sample={k:v[:2] for k,v in fields.items() if k!='n_ctx_chunks'}
 with torch.inference_mode():
  model.enable_iterative_mode(False);reference,_=model.generate_weights(sample['ctx_ids'],sample['ctx_attn_mask'])
  reference={m:{k:v.cpu() for k,v in fs.items()} for m,fs in reference.items()}
  model.enable_iterative_mode(True);candidate,_=model.generate_weights(sample['ctx_ids'],sample['ctx_attn_mask'])
  errors={}
  for m in reference:
   for k in reference[m]:
    ref=reference[m][k].float();new=candidate[m][k].cpu().float()
    errors[m+'/'+k]={'max_abs':(new-ref).abs().max().item(),'relative_l2':((new-ref).norm()/ref.norm().clamp_min(1e-12)).item()}
    # BF16 different GEMM shapes: record measured discrepancy and require <=2% L2.
    assert errors[m+'/'+k]['relative_l2']<.02,errors
  del candidate,reference
 lock=json.loads((root/'configs/artifacts.lock.json').read_text())
 recipe=WriteRecipe('d2l',lock['models']['reader']['revision'],lock['models']['d2l']['revision'],lock['code']['d2l']['revision'],json.dumps({'purpose':'development_execution_gate','policy':'native_iterative_chunk_microbatch1'}),report['wrapper_hash'],42)
 report['factor_mode_errors']=errors;write_json(out,report)
 writer=D2LWriter(model,ctx_tok,root/'work/analysis_round1')
 h=writer.write(source,recipe)
 ids=tok.apply_chat_template([{'role':'user','content':'Summarize the document briefly.'}],add_generation_prompt=True,tokenize=True)
 gate.update(writer.validate_native(source,h,ids))
 report.update(status='ok',hardware=torch.cuda.get_device_name(),audit=gate,factor_mode_errors=errors,memory=asdict(h),source_id=source.source_id)
except Exception as e:
 report.update(status='failed',exception=str(e),traceback=traceback.format_exc());raise
finally:write_json(out,report)
