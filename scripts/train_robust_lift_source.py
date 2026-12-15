"""One fresh source-specific LIFT-LoRA, official five-epoch general-QA recipe."""
import argparse,json,os,time,math,traceback,yaml,zipfile
from pathlib import Path
from dataclasses import asdict
import torch
from transformers import AutoTokenizer,Trainer,TrainerCallback,set_seed
from lift.model import load_training_model
from lift.synqa import EverySentenceDataset,EverySentenceStopCallback
from lift.utils import custom_2_hf_training_args,LIFTDataCollator,WrapperForIterableDataset
from memory_study.core import *
from memory_study.writers.lift_port import MistralSystemFoldTokenizer,verify_assistant_mask
p=argparse.ArgumentParser();p.add_argument('--source-index',type=int,required=True);p.add_argument('--seed',type=int,choices=[42,43,44],default=42);a=p.parse_args();root=Path(__file__).resolve().parents[1]
sources=[SourceEpisode(**json.loads(l)) for l in (root/'manifests/robust_evals/sources.jsonl').read_text().splitlines()];source=sources[a.source_index]
assert a.source_index < 64 or a.source_index >= 320, 'Unvalidated automatic edits excluded before launch'
assert a.seed == 42 or a.source_index < 64
if a.seed == 42 and source.source_id.startswith('rf-fictionalqa-') and '--' not in source.source_id:
 from memory_study.writers.teacher_failure import failure_for
 if failure_for(root,source.source_id,source.source_hash):print('Recorded existing teacher failure',source.source_id);raise SystemExit(0)
 record=json.loads((root/'artifacts/lift_handles'/f'{source.source_id}.json').read_text());h=MemoryHandle(**record['handle']);assert h.source_hash==source.source_hash;h.verify();print('Reusing existing released-document LIFT checkpoint',source.source_id);raise SystemExit(0)
lock=json.loads((root/'configs/artifacts.lock.json').read_text());prep=json.loads((root/'reports/artifact_preparation.json').read_text());base_path=prep['models']['reader']['local_path']
entry=next(r for r in [json.loads(l) for l in (root/'manifests/robust_evals/lift_teacher_sources.jsonl').read_text().splitlines()] if r['source_id']==source.source_id);directory=Path(entry['directory'])
from memory_study.writers.teacher_failure import failure_for
if failure_for(root,source.source_id,source.source_hash):
 print('Recorded native teacher failure; no training',source.source_id);raise SystemExit(0)
done=json.loads((directory/'complete.json').read_text());qa_path=directory/'qa.jsonl'
assert done['source_hash']==source.source_hash and file_hash(qa_path)==done['qa_sha256']
configs={n:file_hash(root/'third_party/lift'/n) for n in ['configs/adapter/lora_128.yaml','configs/training/lift_lora.yaml','configs/generator/vllm-qwen2.5-everysentence-5.yaml']}
recipe=WriteRecipe('lift',lock['models']['reader']['revision'],lock['models']['lift_teacher']['revision'],lock['code']['lift']['revision'],json.dumps({'native_configs':configs,'qa_cache_key':entry['cache_key'],'qa_sha256':done['qa_sha256'],'seed':a.seed,'environment_lock':file_hash(root/'environments/lift_runtime.lock'),'training_path':'native cached-QA dataset with native shuffle/collator/wrapper/callback','gpu_count':1},sort_keys=True),digest({'trainer':file_hash(__file__),'mistral_port':file_hash(root/'src/memory_study/writers/lift_port.py')}),a.seed)
key=memory_key(source,recipe);out=root/'work/analysis_round1/artifacts/memories/lift'/key;out.mkdir(parents=True,exist_ok=True);pointer=(root/'artifacts/lift_handles' if a.seed==42 else root/f'artifacts/robust_evals/lift_handles/seed{a.seed}')/f'{source.source_id}.json'
if (out/'record.json').exists():
 record=json.loads((out/'record.json').read_text());MemoryHandle(**record['handle']).verify();write_json(pointer,record,immutable=True);print('Reused sealed LIFT memory',source.source_id);raise SystemExit(0)
report={'source_id':source.source_id,'source_hash':source.source_hash,'status':'running','recipe':asdict(recipe),'slurm_job_id':os.environ.get('SLURM_JOB_ID')};status=root/f'reports/robust_evals/lift_training/seed{a.seed}'/f'{source.source_id}.json';write_json(status,report)
class Audit(TrainerCallback):
 def __init__(self):self.epoch_times=[];self.start=None
 def on_epoch_begin(self,args,state,control,**kw):self.start=time.perf_counter()
 def on_epoch_end(self,args,state,control,**kw):self.epoch_times.append(time.perf_counter()-self.start)
 def on_log(self,args,state,control,logs=None,**kw):
  report.update(global_step=state.global_step,last_logs=logs);write_json(status,report)
class AuditedWrapper(WrapperForIterableDataset):
 def __init__(self,inner,batch):super().__init__(inner,batch);self.yielded_examples=0;self.yielded_input_tokens=0;self.yielded_label_tokens=0
 def __iter__(self):
  for row in super().__iter__():
   self.yielded_examples+=1;self.yielded_input_tokens+=int(row['attention_mask'].sum());self.yielded_label_tokens+=int((row['labels']!=-100).sum());yield row
try:
 set_seed(a.seed);start=time.perf_counter();raw_tok=AutoTokenizer.from_pretrained(base_path,local_files_only=True);tok=MistralSystemFoldTokenizer(raw_tok)
 mask=verify_assistant_mask(raw_tok);qa=[qa for l in qa_path.read_text().splitlines() for qa in json.loads(l)['qa_list']]
 dataset=EverySentenceDataset.from_config(str(root/'third_party/lift/configs/generator/vllm-qwen2.5-everysentence-5.yaml'),tok,is_main_process=True,server=None,sentences=None,cache_path=str(qa_path),prompt_template='Please answer the question based on "'+source.title+'".\nQuestion: {question}\nAnswer:')
 if not dataset.len_dataset:raise ValueError('Native teacher yielded an empty dataset')
 # Check the actual masking boundary for every generated training example.
 for pair,item in zip(qa,dataset.data):
  text=dataset.prompt_template.format(question=pair['question']);messages=[{'role':'system','content':'You are a helpful assistant.'},{'role':'user','content':text},{'role':'assistant','content':pair['answer']}]
  prefix=tok.apply_chat_template(messages[:-1],add_generation_prompt=True,enable_thinking=False);full=tok.apply_chat_template(messages)
  assert full[:len(prefix)]==prefix and item['input_ids'].tolist()==full
  assert (item['labels'][:len(prefix)]==-100).all() and torch.equal(item['labels'][len(prefix):],item['input_ids'][len(prefix):])
 training_config=yaml.safe_load((root/'third_party/lift/configs/training/lift_lora.yaml').read_text())
 args=custom_2_hf_training_args(training_config,accelerator_config={'split_batches':True,'dispatch_batches':True,'even_batches':True},max_steps=max(10000,math.ceil(dataset.len_dataset/4)*5+1),use_liger_kernel=True,seed=a.seed,data_seed=a.seed,output_dir=str(out/'trainer'),report_to=[])
 assert args.seed==a.seed and args.data_seed==a.seed
 assert torch.cuda.device_count()==1 and args.train_batch_size*args.gradient_accumulation_steps==4
 expected_steps=math.ceil(dataset.len_dataset/4)*5
 assert args.max_steps>expected_steps, 'Stopping remains controlled by native five-epoch callback'
 model=load_training_model(base_path,adapter='lora',adapter_config=str(root/'third_party/lift/configs/adapter/lora_128.yaml'))
 model.cuda();audit=Audit();wrapped=AuditedWrapper(dataset,training_config['per_device_train_batch_size']);callback=EverySentenceStopCallback(dataset,args.num_train_epochs,args.train_batch_size*args.gradient_accumulation_steps)
 trainer=Trainer(model,args,data_collator=LIFTDataCollator(tok),train_dataset=wrapped,callbacks=[callback,audit])
 write_json(out/'training_arguments.json',args.to_dict());write_json(out/'mask_check.json',mask)
 report.update(unique_qa_pairs=dataset.len_dataset,expected_steps=expected_steps,padded_examples_per_epoch=math.ceil(dataset.len_dataset/4)*4-dataset.len_dataset,global_batch=4,hardware=torch.cuda.get_device_name(),trainable_parameters=sum(p.numel() for p in model.parameters() if p.requires_grad));write_json(status,report)
 torch.cuda.synchronize();train_start=time.perf_counter();torch.cuda.reset_peak_memory_stats();result=trainer.train();torch.cuda.synchronize();seconds=time.perf_counter()-train_start
 assert trainer.state.global_step==expected_steps,(trainer.state.global_step,expected_steps)
 model.eval();model.disable_input_require_grads();model.save_pretrained(out,safe_serialization=True);trainer.state.save_to_json(str(out/'trainer_state.json'))
 path=out/'adapter_model.safetensors';h=MemoryHandle(key,source.source_id,source.source_hash,digest(asdict(recipe)),str(path),file_hash(path))
 record={'handle':asdict(h),'recipe':asdict(recipe),'source_id':source.source_id,'family_id':source.family_id,'split':source.split,'qa_cache':str(qa_path),'qa_sha256':done['qa_sha256'],'qa_pairs':dataset.len_dataset,'unique_qa_content':len({digest(q) for q in qa}),'unique_input_tokens':sum(int(x['attention_mask'].sum()) for x in dataset.data),'unique_label_tokens':sum(int((x['labels']!=-100).sum()) for x in dataset.data),'yielded_examples_including_padding':wrapped.yielded_examples,'yielded_input_tokens':wrapped.yielded_input_tokens,'yielded_label_tokens':wrapped.yielded_label_tokens,'padding_examples_per_epoch':math.ceil(dataset.len_dataset/4)*4-dataset.len_dataset,'steps':trainer.state.global_step,'prescribed_epochs':5,'effective_batch':4,'optimizer':str(type(trainer.optimizer)),'optimizer_defaults':{k:v for k,v in trainer.optimizer.defaults.items() if isinstance(v,(str,int,float,bool,tuple,type(None)))},'training_args_sha256':file_hash(out/'training_arguments.json'),'adapter_config_sha256':file_hash(out/'adapter_config.json'),'training_seconds_cached_qa':seconds,'load_and_training_seconds':time.perf_counter()-start,'teacher_generation_seconds':done['generation_seconds'],'epoch_times':audit.epoch_times,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'serialized_bytes':path.stat().st_size,'training_metrics':result.metrics,'status':'ok','port':'LIFT-LoRA ported to Mistral; helpful system text folded into first user message; official cached-QA shuffle path'}
 # Check export/reload on source-derived training input; no downstream evaluation is opened.
 from peft import PeftModel
 from transformers import AutoModelForCausalLM
 probe=dataset.data[0]['input_ids'][:32].unsqueeze(0).cuda()
 with torch.inference_mode():before=model(input_ids=probe).logits.cpu()
 del trainer,model;import gc;gc.collect();torch.cuda.empty_cache()
 fresh=AutoModelForCausalLM.from_pretrained(base_path,torch_dtype=torch.bfloat16,local_files_only=True).cuda();reloaded=PeftModel.from_pretrained(fresh,out,is_trainable=False).eval()
 from liger_kernel.transformers import _apply_liger_kernel_to_instance
 _apply_liger_kernel_to_instance(model=reloaded.get_base_model())
 with torch.inference_mode():after=reloaded(input_ids=probe).logits.cpu()
 if not torch.equal(before,after):raise ValueError('LIFT final adapter export/reload logits mismatch')
 record['export_reload_logits_equal']=True;record['export_reload_kernel']='native Liger on both models; controlled benchmark reader uses common SDPA without training patches';write_json(out/'record.json',record,immutable=True);write_json(pointer,record,immutable=True)
 with zipfile.ZipFile(out/'implementation.zip','w',zipfile.ZIP_DEFLATED) as z:
  for f in [Path(__file__),root/'src/memory_study/writers/lift_port.py']:z.write(f,str(f.relative_to(root)))
 report.update(status='ok',memory_handle=asdict(h),training_seconds=seconds,steps=expected_steps);write_json(status,report);print(json.dumps(report,indent=2))
except Exception as e:
 report.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(status,report);raise
