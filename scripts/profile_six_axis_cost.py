"""Isolated reader deployment measurements:5 warmups,30 repeats,batches1/4 and source KV reuse."""
import argparse,copy,gc,json,time,os
from pathlib import Path
from dataclasses import asdict
import numpy as np,torch
from memory_study.core import *
from memory_study.readers.loading import load_plain,attach_ga,zero_ga_weights
p=argparse.ArgumentParser();p.add_argument('--method',choices=['base','ga','d2l','lift'],required=True);p.add_argument('--source-index',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];out=root/'reports/six_axis/cost'/f'{a.source_index:04d}';out.mkdir(parents=True,exist_ok=True)
source=SourceEpisode(**json.loads((root/'manifests/six_axis/original_sources.jsonl').read_text().splitlines()[a.source_index]));study=root/'manifests/six_axis/core/shards'/f'{a.source_index//4:04d}';all_reads=list(map(json.loads,(study/'reads.jsonl').read_text().splitlines()));selected=[r for r in all_reads if r['source_id']==source.source_id and r['variant']=='generation'];qid=sorted({r['question_id'] for r in selected},key=digest)[0];reads={r['condition']:r for r in selected if r['question_id']==qid};torch.manual_seed(42);load_start=time.perf_counter();kwargs={};native_notes={};weights=None;zeros=None
if a.method=='lift':
 from memory_study.writers.teacher_failure import failure_for
 failure=failure_for(root,source.source_id,source.source_hash)
 if failure:
  write_json(out/'lift.json',dict(status='writer_error',source_id=source.source_id,reason=failure['exception']));raise SystemExit(0)
if a.method=='base':reader,tok,_=load_plain(root,verify=False);conditions=['B','C','R']
elif a.method=='ga':
 base,tok,prep=load_plain(root,verify=False);reader=attach_ga(base,prep);report=json.loads((root/f'reports/six_axis/core/ga-{a.source_index//4:04d}.json').read_text());h=MemoryHandle(**json.loads((root/'results/six_axis/core'/report['run_id']/f'write-{source.source_id}.json').read_text())['handle']);h.verify();weights=torch.load(h.artifact_path,map_location=reader.device,weights_only=True);zeros=zero_ga_weights(reader);conditions=['P','H'];native_notes['writer_components_resident']=True;native_notes['reader_only_limitation']='Native attached GA writer parameters remain resident; their bytes are reported separately, no deployment pruning port is silently applied.'
elif a.method=='d2l':
 from memory_study.writers.d2l import load_d2l,D2LWriter
 model,tok,ctx_tok,gate=load_d2l(root);writer=D2LWriter(model,ctx_tok,root);report=json.loads((root/f'reports/six_axis/core/d2l-{a.source_index//4:04d}.json').read_text());h=MemoryHandle(**json.loads((root/'results/six_axis/core'/report['run_id']/f'write-{source.source_id}.json').read_text())['handle']);h.verify();writer.activate(h);reader=model.base_model;weights=torch.load(h.artifact_path,map_location=reader.device,weights_only=True);layer_indices=list(model.hypernet.layer_indices);native_notes['native_layer_indices']=[int(i) for i in layer_indices];del writer,model,ctx_tok;gc.collect();torch.cuda.empty_cache();conditions=['P','H'];native_notes['writer_components_resident']=False;native_notes['source_off_reference']='Use separately measured common B; exact native-reset equality validated in matched runs.'
else:
 from memory_study.writers.lift import load_lift_reader
 reader,tok,writer,handles,gate=load_lift_reader(root,{source.source_id:source});writer.activate(handles[source.source_id]);conditions=['P','H'];native_notes['writer_components_resident']=False
conditions=[c for c in conditions if reads[c]['status']=='scheduled'];reader.eval();reader.requires_grad_(False);torch.cuda.synchronize();load_seconds=time.perf_counter()-load_start;resident_after_load=torch.cuda.memory_allocated();records=[];cache_validation=[]
def kv_bytes(cache):
 if hasattr(cache,'to_legacy_cache'):cache=cache.to_legacy_cache()
 if isinstance(cache,torch.Tensor):return cache.numel()*cache.element_size()
 if isinstance(cache,(tuple,list)):return sum(kv_bytes(x) for x in cache)
 return 0

def run(ids,extra,prefix_cache=None,prefix_len=0):
 torch.cuda.synchronize();start=time.perf_counter();torch.cuda.reset_peak_memory_stats();reuse_start=time.perf_counter();cache=(prefix_cache if isinstance(prefix_cache,tuple) else copy.deepcopy(prefix_cache)) if prefix_cache is not None else None;torch.cuda.synchronize();reuse=time.perf_counter()-reuse_start
 pre_start=time.perf_counter();mask=torch.ones_like(ids)
 with torch.inference_mode():
  first=reader(input_ids=ids[:,prefix_len:] if cache is not None else ids,attention_mask=mask,past_key_values=cache,use_cache=True,**extra)
  token=first.logits[:,-1,:].argmax(-1,keepdim=True);initial_logits=first.logits[:,-1,:].detach().float().cpu();past=first.past_key_values;del first
  torch.cuda.synchronize();prefill=time.perf_counter()-pre_start;decode_start=time.perf_counter();generated=[token]
  for _ in range(63):
   mask=torch.cat([mask,torch.ones((ids.shape[0],1),dtype=mask.dtype,device=mask.device)],dim=1)
   result=reader(input_ids=token,attention_mask=mask,past_key_values=past,use_cache=True,**extra);token=result.logits[:,-1,:].argmax(-1,keepdim=True);past=result.past_key_values;generated.append(token);del result
  torch.cuda.synchronize();decode=time.perf_counter()-decode_start
 output=torch.cat(generated,dim=1).cpu().tolist();seconds=time.perf_counter()-start
 return {'seconds':seconds,'prefill_seconds':prefill,'decode_seconds':decode,'prefix_cache_copy_seconds':reuse,'prefix_cache_strategy':'reuse immutable legacy tensors' if isinstance(prefix_cache,tuple) else 'copy mutable cache' if prefix_cache is not None else 'none','peak_allocated_bytes':torch.cuda.max_memory_allocated(),'generated_token_ids':output,'generated_tokens_per_request':64},initial_logits
for condition in conditions:
 r=reads['B' if condition in ['M0','P'] else condition]
 if a.method=='lift':writer.activate(None if condition=='M0' else handles[source.source_id])
 for batch in [1]:
  ids=torch.tensor([r['prompt_token_ids']],device=reader.device).repeat(batch,1);extra={}
  if a.method=='ga':extra={'fastlora_weights':{n:{k:v.expand(batch,*v.shape[1:]) for k,v in layer.items()} for n,layer in (zeros if condition=='M0' else weights).items()}}
  if a.method=='d2l':
   from ctx_to_lora.modeling.lora_layer import apply_lora_to_layers
   apply_lora_to_layers(reader,layer_indices,weights,torch.tensor([batch],dtype=torch.int32,device=reader.device))
  modes=[False,True] if a.method=='base' and condition in ['C','R'] else [False];uncached_example=None
  for use_prefix in modes:
   cache=None;prefix_len=0;setup_seconds=0.;bytes_=0
   if use_prefix:
    rendered=tok.decode(r['prompt_token_ids'],skip_special_tokens=False);boundary=rendered.rindex('Question: ');encoded=tok(rendered,add_special_tokens=False,return_offsets_mapping=True);assert encoded.input_ids==r['prompt_token_ids'];prefix_len=sum(1 for start,end in encoded.offset_mapping if end<=boundary);assert 0<prefix_len<ids.shape[1]
    torch.cuda.synchronize();start=time.perf_counter()
    with torch.inference_mode():cache=reader(input_ids=ids[:,:prefix_len],attention_mask=torch.ones_like(ids[:,:prefix_len]),use_cache=True).past_key_values
    torch.cuda.synchronize();setup_seconds=time.perf_counter()-start;bytes_=kv_bytes(cache)
   for repeat in range(35):
    result,logits=run(ids,extra,cache,prefix_len)
    if repeat==0:
     if not use_prefix:uncached_example=(result['generated_token_ids'],logits)
     else:cache_validation.append({'condition':condition,'batch':batch,'generated_tokens_equal':result['generated_token_ids']==uncached_example[0],'initial_logit_max_abs':float((logits-uncached_example[1]).abs().max())})
    records.append(result|{'method':a.method,'condition':condition,'batch_size':batch,'prefix_cache':use_prefix,'prefix_tokens':prefix_len,'prefix_cache_bytes':bytes_,'prefix_setup_seconds':setup_seconds,'repeat':repeat,'warmup':repeat<5,'prompt_tokens':ids.shape[-1]})
   del cache;gc.collect();torch.cuda.empty_cache()
summary=[]
for condition in conditions:
 for batch in [1]:
  for cached in [False,True]:
   rows=[r for r in records if r['condition']==condition and r['batch_size']==batch and r['prefix_cache']==cached and not r['warmup']]
   if not rows:continue
   median=float(np.median([r['seconds'] for r in rows]));summary.append({'condition':condition,'batch_size':batch,'prefix_cache':cached,'repeats':len(rows),'median_seconds':median,'p95_seconds':float(np.quantile([r['seconds'] for r in rows],.95)),'requests_per_second':batch/median,'output_tokens_per_second':batch*64/median,'median_prefill_seconds':float(np.median([r['prefill_seconds'] for r in rows])),'median_decode_seconds':float(np.median([r['decode_seconds'] for r in rows])),'prefix_cache_bytes':rows[0]['prefix_cache_bytes'],'amortized_seconds_per_query':{str(q):(rows[0]['prefix_setup_seconds']+q*median/batch)/q for q in [1,10,100,1000]}})
write_json(out/(a.method+'.json'),{'status':'ok','scope':'equal-output 64-step timing on one fixed question per original document; no accuracy conclusions','slurm_job_id':os.environ.get('SLURM_JOB_ID'),'method':a.method,'hardware':torch.cuda.get_device_name(),'source_id':source.source_id,'question_id':qid,'precision':'BF16 reader, native memory factors','model_load_seconds':load_seconds,'load_definition':'New process; OS/disk caches uncontrolled','resident_after_load_bytes':resident_after_load,'native_notes':native_notes,'decode_workload':'64 forced greedy steps, ignoring EOS for equal-length timing; separate natural generation timings remain in scientific run records','kv_cache_validation':cache_validation,'summary':summary,'measurements':records,'script_sha256':file_hash(__file__)})
print('COST COMPLETE',a.method,len(records),flush=True)
