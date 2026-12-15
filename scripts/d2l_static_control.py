"""D2L source-independent head-bias control, separate from official reset M0."""
import json,os,time,traceback
from pathlib import Path
import torch
from memory_study.core import *
from memory_study.writers.d2l import load_d2l
from ctx_to_lora.modeling.lora_layer import apply_lora_to_layers
root=Path(__file__).resolve().parents[1];method='d2l_static';cfg=json.loads((root/'configs/stage1.json').read_text());run=digest({'control':'static_head_bias_only','config':cfg,'code':file_hash(__file__),'wrapper':file_hash(root/'src/memory_study/writers/d2l.py')})[:20];out=root/'results'/run;out.mkdir(parents=True,exist_ok=True)
report={'run_id':run,'method':method,'status':'running','slurm_job_id':os.environ.get('SLURM_JOB_ID')};write_json(root/f'reports/stage1_{method}.json',report)
try:
 model,tok,ctx_tok,audit=load_d2l(root);model.reset();bias=model.hypernet.get_head_bias()
 # No context encoder invocation. Native merger adds the learned head once to exact-zero generated factors.
 raw={m:{k:torch.zeros_like(t).unsqueeze(0) for k,t in v.items()} for m,v in bias.items()}
 weights=model.combine_lora(raw,torch.ones(1,dtype=torch.int32,device=model.device),lora_bias=bias)
 model.patch_lora_forward();apply_lora_to_layers(model.base_model,model.hypernet.layer_indices,weights,torch.ones(1,dtype=torch.int32,device=model.device))
 def forbidden(*args,**kwargs):raise RuntimeError('Static control cannot invoke context encoder')
 model.generate_weights=forbidden
 write_json(out/'run_manifest.json',{'run_id':run,'scope':'stage1_matched_dev_static_control','method':method,'condition':'S','definition':'native head bias once, zero source-dependent factors; M0 remains native reset','config':cfg,'audit':audit},immutable=True)
 torch.save({m:{k:t.cpu() for k,t in v.items()} for m,v in weights.items()},out/'static_weights.pt');static_hash=file_hash(out/'static_weights.pt')
 reads=[json.loads(l) for l in (root/'manifests/stage1_reads.jsonl').read_text().splitlines() if json.loads(l)['condition']=='M0'];qs={q['question_id']:q for q in [json.loads(l) for l in (root/'manifests/stage1_evaluation.jsonl').read_text().splitlines()]};rows=[]
 for r in reads:
  row={k:r[k] for k in ['read_id','source_id','family_id','question_id','dataset','variant']};row.update(read_id=digest([r['read_id'],'S']),origin_read_id=r['read_id'],condition='S',method='d2l',run_id=run,resource_status='ok',memory_hash=static_hash,raw_output='')
  try:
   ids=torch.tensor([r['prompt_token_ids']],device=model.device);t=time.perf_counter()
   with torch.inference_mode():gen=model.base_model.generate(inputs=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=r['request']['max_new_tokens'],pad_token_id=tok.eos_token_id)
   torch.cuda.synchronize();new=gen[0,ids.shape[-1]:].tolist();row.update(raw_output=tok.decode(new,skip_special_tokens=True),generated_token_ids=new,seconds=time.perf_counter()-t)
   q=qs[r['question_id']]
   if q['dataset']=='synthetic' and r['variant']=='generation':
    suffix=tok.encode(q['gold'],add_special_tokens=False);full=torch.tensor([r['prompt_token_ids']+suffix],device=model.device)
    with torch.inference_mode():
     logits=model.base_model(input_ids=full,attention_mask=torch.ones_like(full)).logits[:,ids.shape[-1]-1:-1,:].float();loss=torch.nn.functional.cross_entropy(logits.reshape(-1,logits.shape[-1]),full[:,ids.shape[-1]:].reshape(-1)).item()
    row.update(gold_answer_nll_mean=loss);del logits,full
  except Exception as e:row.update(resource_status='reader_error',exception=str(e),traceback=traceback.format_exc());torch.cuda.empty_cache()
  write_json(out/'predictions'/(row['read_id']+'.json'),row);rows.append(row);report['completed_predictions']=len(rows);write_json(root/f'reports/stage1_{method}.json',report)
 (out/'predictions.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows));report.update(status='ok' if all(r['resource_status']=='ok' for r in rows) else 'completed_with_failures');write_json(root/f'reports/stage1_{method}.json',report)
except Exception as e:report.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(root/f'reports/stage1_{method}.json',report);raise
