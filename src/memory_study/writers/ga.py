"""GA Stage 0 wrapper: official short-source export and explicit weights reads."""
import hashlib,json,os,time
from dataclasses import asdict,replace
from pathlib import Path
from memory_study.core import *

def tensor_hash(t):
    import torch
    t=t.detach().contiguous().cpu();h=hashlib.sha256()
    h.update(str(tuple(t.shape)).encode());h.update(str(t.dtype).encode());h.update(t.view(torch.uint8).numpy().tobytes());return h.hexdigest()
def weights_hash(w):return digest({k:{n:tensor_hash(t) for n,t in sorted(v.items())} for k,v in sorted(w.items())})
def move(w,device):return {k:{n:t.to(device) for n,t in v.items()} for k,v in w.items()}

def generate(model,tok,request,weights=None):
    import torch
    prompt=common_prompt(request);ids=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=True,add_generation_prompt=True,return_tensors='pt').to(model.device)
    if ids.shape[-1]+request.max_new_tokens>model.config.max_position_embeddings:raise ValueError('Full prompt exceeds reader window')
    kw={} if weights is None else {'fastlora_weights':weights}
    with torch.inference_mode():out=model.generate(inputs=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=request.max_new_tokens,pad_token_id=tok.eos_token_id,use_cache=True,**kw)
    new=out[0,ids.shape[-1]:].tolist()
    return Prediction(tok.decode(new,skip_special_tokens=True),prompt,tuple(ids[0].tolist()),tuple(new))

class GAWriter:
    def __init__(self,model,tokenizer,root):
        self.model=model;self.tokenizer=tokenizer;self.root=Path(root);self.active=None
        model.eval();model.requires_grad_(False)
    def restore_source_free_state(self):
        self.active=None
        for m in self.model.modules():
            if hasattr(m,'args'):m.args={}
    def generate_update(self,source,recipe):
        import torch
        from fastlora.eval_utils import fastlora_generate_adaptor
        writer_request(source,recipe);self.restore_source_free_state();torch.manual_seed(recipe.seed);torch.cuda.manual_seed_all(recipe.seed)
        if len(self.tokenizer(source.text).input_ids)>1024:raise ValueError('Stage 0 short concat wrapper; long-source policy validation pending')
        with torch.inference_mode():return fastlora_generate_adaptor(self.model,self.tokenizer,source.text,merge_strategy='concat',max_window_size=1024)
    def write(self,source,recipe):
        import torch
        key=memory_key(source,recipe);directory=self.root/'artifacts/memories/ga'/key;record=directory/'record.json'
        if record.exists():
            h=MemoryHandle(**json.loads(record.read_text())['handle']);h.verify()
            if h.cache_key!=key:raise ValueError('Cache mismatch')
            return h
        torch.cuda.synchronize();start=time.perf_counter();torch.cuda.reset_peak_memory_stats()
        weights=self.generate_update(source,recipe);torch.cuda.synchronize();seconds=time.perf_counter()-start
        directory.mkdir(parents=True,exist_ok=True);path=directory/'weights.pt';tmp=directory/'weights.tmp';cpu=move(weights,'cpu');torch.save(cpu,tmp);tmp.replace(path)
        h=MemoryHandle(key,source.source_id,source.source_hash,digest(asdict(recipe)),str(path),file_hash(path));layers=[]
        for name,v in weights.items():
            m=self.model.base_model.model.get_submodule(name)
            layers.append({'layer':name,'A_shape':list(v['lora_a'].shape),'B_shape':list(v['lora_b'].shape),'orientation':'delta_W = scaling * B @ A','scaling':float(m.fastlora_scaling),'allocated_rank':v['lora_a'].shape[-2],'effective_rank':None,'dtype':str(v['lora_a'].dtype),'bytes':sum(t.numel()*t.element_size() for t in v.values())})
        ids=self.tokenizer(source.text).input_ids
        write_json(record,{'handle':asdict(h),'family_id':source.family_id,'split':source.split,'source_bytes':len(source.text.encode()),'source_token_ids':ids,'source_tokens':len(ids),'recipe':asdict(recipe),'tensor_hash':weights_hash(cpu),'coverage':{'policy':'official notebook concat, one short segment','offsets':[[0,len(ids)]],'truncation':False},'layers':layers,'serialized_bytes':path.stat().st_size,'write_seconds':seconds,'gpu_count':1,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'native_statistics_cached':False,'status':'ok'},immutable=True)
        return h
    def load(self,h):
        import torch
        h.verify()
        if self.active is None or self.active[0]!=h.artifact_hash:self.active=(h.artifact_hash,torch.load(h.artifact_path,map_location=self.model.device,weights_only=True))
        return self.active[1]
    def read(self,h,request):
        w=self.load(h);before=weights_hash(w);pred=generate(self.model,self.tokenizer,request,w)
        if weights_hash(w)!=before:raise ValueError('Read changed memory tensors')
        h.verify();return pred
    def score_answers(self,h,request,candidates):
        import torch
        w=self.load(h);ids=self.tokenizer.apply_chat_template([{'role':'user','content':common_prompt(request)}],tokenize=True,add_generation_prompt=True);scores=[];counts=[]
        for text in candidates:
            suffix=self.tokenizer.encode(text,add_special_tokens=False)
            if not suffix:raise ValueError('Empty candidate')
            full=torch.tensor([ids+suffix],device=self.model.device)
            with torch.inference_mode():lp=self.model(input_ids=full,attention_mask=torch.ones_like(full),fastlora_weights=w).logits.float().log_softmax(-1)
            scores.append(lp[:,len(ids)-1:-1].gather(-1,full[:,len(ids):].unsqueeze(-1)).sum().item());counts.append(len(suffix))
        h.verify();return CandidateScores(tuple(candidates),tuple(scores),tuple(counts))
    def export_effective_update(self,h):
        h.verify();return EffectiveUpdate(str(Path(h.artifact_path).parent/'record.json'),h.artifact_hash)

def run_smoke(cfg,lock,root,phase='all'):
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from memory_study.cli import prepare,validate,dry_run,analyze
    from memory_study.evaluation.metrics import structured_score
    prepare(cfg,lock,root);validate(cfg,lock,root);dry_run(cfg,lock,root)
    prep=json.loads((root/'reports/artifact_preparation.json').read_text());rp=prep['models']['reader']['local_path'];gp=prep['models']['ga']['local_path']
    for f in prep['files']:
        if f['role'] in ['reader','ga'] and file_hash(f['path'])!=f['sha256']:raise ValueError('Artifact hash mismatch')
    tok=AutoTokenizer.from_pretrained(rp,local_files_only=True);tok.pad_token_id=tok.eos_token_id;native_tok=AutoTokenizer.from_pretrained(gp,local_files_only=True)
    sources=[SourceEpisode(**json.loads(l)) for l in (root/'manifests/smoke_sources.jsonl').read_text().splitlines()];byid={s.source_id:s for s in sources}
    ev=[json.loads(l) for l in (root/'manifests/smoke_evaluation.jsonl').read_text().splitlines()];wrong=json.loads((root/'manifests/smoke_wrong_sources.json').read_text())
    recipe=WriteRecipe('ga',lock['models']['reader']['revision'],lock['models']['ga']['revision'],lock['code']['ga']['revision'],json.dumps({'mode':'native_smoke_concat','window':1024,'dtype':'bfloat16','attention':'sdpa','environment_hash':file_hash(root/'environments/ga.lock')},sort_keys=True),file_hash(__file__),42)
    run_id=digest({'config':cfg,'recipe':asdict(recipe),'manifest':file_hash(root/'manifests/smoke_manifest.json')})[:20];out=root/'results'/run_id;out.mkdir(parents=True,exist_ok=True)
    write_json(out/'run_manifest.json',{'run_id':run_id,'panel':'mistral','scope':'native_smoke','native_recipe':'official short-source concat example','compatibility_port':'Explicit pinned base; zero-update M0 checked against native single-segment logits','experimental_intervention':None,'recipe':asdict(recipe),'config_hash':digest(cfg)},immutable=True)
    done=set()
    if (out/'predictions.jsonl').exists():done={json.loads(l)['prediction_key'] for l in (out/'predictions.jsonl').read_text().splitlines()}
    def record(q,condition,method,r,call,memory_hash=None):
        key=prediction_key(memory_hash,r,condition,{'run_id':run_id,'method':method})
        if key in done:return
        torch.cuda.synchronize();start=time.perf_counter();p=call();torch.cuda.synchronize()
        row={'run_id':run_id,'panel':'mistral','source_id':q['source_id'],'question_id':q['question_id'],'method':method,'condition':condition,'memory_hash':memory_hash,'prediction_key':key,'template_hash':digest(tok.chat_template),'exact_read_prompt':p.prompt,'prompt_token_ids':p.prompt_token_ids,'prompt_tokens':len(p.prompt_token_ids),'generated_token_ids':p.generated_token_ids,'generated_tokens':len(p.generated_token_ids),'raw_output':p.raw_output,'resource_status':p.status,'seconds':time.perf_counter()-start,'output_limit_hit':len(p.generated_token_ids)>=r.max_new_tokens}
        append_jsonl(out/'scores.jsonl',{'prediction_key':key,'run_id':run_id,'panel':'mistral','method':method,'condition':condition,'source_id':q['source_id'],'question_id':q['question_id'],'family_id':q['family_id'],'gold':q['gold'],'answer_type':q['answer_type'],'resource_status':p.status,**structured_score(p.raw_output,q['gold'],q['answer_type'])})
        append_jsonl(out/'predictions.jsonl',row);done.add(key)
    torch.manual_seed(42);start=time.perf_counter();base=AutoModelForCausalLM.from_pretrained(rp,torch_dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).cuda().eval();base.requires_grad_(False)
    report={'run_id':run_id,'status':'running','hardware':torch.cuda.get_device_name(),'torch':torch.__version__,'load_seconds':time.perf_counter()-start,'reader_config':base.config.to_dict(),'tokenizer_vocab_equal':tok.get_vocab()==native_tok.get_vocab(),'special_tokens_equal':{k:v for k,v in tok.special_tokens_map.items() if k!='pad_token'}=={k:v for k,v in native_tok.special_tokens_map.items() if k!='pad_token'},'common_chat_template':tok.chat_template,'native_chat_template':native_tok.chat_template,'reader_precision':'bfloat16','reader_quantized':False}
    write_json(root/'reports/ga_native_compatibility.json',report)
    parameters={n:(p,tensor_hash(p)) for n,p in base.named_parameters()}
    requests=[ReadRequest(q['question_id'],q['question'],byid[q['source_id']].title) for q in ev]
    probes=[tok.apply_chat_template([{'role':'user','content':common_prompt(r)}],return_tensors='pt',add_generation_prompt=True).cuda() for r in requests[:2]]
    with torch.inference_mode():plain=[base(input_ids=x).logits.float().cpu() for x in probes]
    if phase!='write':
        for q,r in zip(ev,requests):
            for cond,evidence in [('B',''),('C',byid[q['source_id']].text),('O',q['evidence'])]:
                rr=replace(r,evidence=evidence);record(q,cond,'base',rr,lambda rr=rr:generate(base,tok,rr))
    from fastlora.config import FastLoraConfig
    from fastlora.model import FastLoraModelForCausalLM,FastLoraModel,get_peft_model_state_dict,set_peft_model_state_dict
    import peft.peft_model as pm
    import peft.mapping as mapping
    pm.PEFT_TYPE_TO_MODEL_MAPPING.update({'FASTLORA':FastLoraModel});mapping.PEFT_TYPE_TO_CONFIG_MAPPING.update({'FASTLORA':FastLoraConfig});pm.get_peft_model_state_dict=get_peft_model_state_dict;pm.set_peft_model_state_dict=set_peft_model_state_dict
    from peft.config import PeftConfig
    pc=PeftConfig.from_pretrained(gp,local_files_only=True)
    model=FastLoraModelForCausalLM.from_pretrained(base,gp,adapter_name='default',is_trainable=False,config=pc,local_files_only=True).cuda().eval();model.requires_grad_(False)
    report['base_tensor_checks']={n:{'before':h,'after':tensor_hash(p)} for n,(p,h) in parameters.items()};report['all_pretrained_tensor_values_equal']=all(v['before']==v['after'] for v in report['base_tensor_checks'].values());del parameters
    report['resolved_adapter_config']=json.loads((Path(gp)/'adapter_config.json').read_text());writer=GAWriter(model,tok,root);zeros={}
    for n in model.base_model.targeted_module_names:
        m=model.base_model.model.get_submodule(n);zeros[n]={'lora_a':torch.zeros(1,1,m.in_features,device='cuda',dtype=torch.bfloat16),'lora_b':torch.zeros(1,m.out_features,1,device='cuda',dtype=torch.bfloat16)}
    with torch.inference_mode():
        native=[model(input_ids=x,attention_mask=torch.ones_like(x)).logits.float().cpu().reshape_as(y) for x,y in zip(probes,plain)]
        zero=[model(input_ids=x,attention_mask=torch.ones_like(x),fastlora_weights=zeros).logits.float().cpu() for x in probes]
    report['source_free_logit_max_abs_vs_plain']=[(a-b).abs().max().item() for a,b in zip(zero,plain)];report['source_free_logit_max_abs_vs_native']=[(a-b).abs().max().item() for a,b in zip(zero,native)];report['probe_token_ids']=[x[0].tolist() for x in probes];write_json(root/'reports/ga_native_compatibility.json',report)
    handles={s.source_id:writer.write(s,recipe) for s in sources};repeat=writer.generate_update(sources[0],recipe);h=handles[sources[0].source_id];saved=torch.load(h.artifact_path,map_location='cuda',weights_only=True)
    report['A_B_A_tensor_hash_equal']=weights_hash(repeat)==weights_hash(saved);report['repeatability_factor_max_abs']=max((repeat[k][n]-saved[k][n]).abs().max().item() for k in saved for n in saved[k])
    from fastlora.eval_utils import fastlora_conditional_generate
    native_text=fastlora_conditional_generate(model,tok,input_text=common_prompt(requests[0]),use_chat=True,mode='weights',lora_weights=repeat,max_new_tokens=64,do_sample=False,stop=None)
    restored=writer.read(h,requests[0]);report['native_export_reload_text_equal']=native_text==restored.raw_output.strip();report['native_output']=native_text;report['reload_output']=restored.raw_output
    before=writer.read(h,requests[0]);writer.read(handles[sources[1].source_id],requests[-1]);after=writer.read(h,requests[0]);report['question_order_text_equal']=before.raw_output==after.raw_output
    for h in handles.values():h.verify()
    report['checks_passed']=all(report[k] for k in ['all_pretrained_tensor_values_equal','tokenizer_vocab_equal','special_tokens_equal','A_B_A_tensor_hash_equal','native_export_reload_text_equal','question_order_text_equal'])
    report['source_free_exact_match']=all(x==0 for x in report['source_free_logit_max_abs_vs_native']);report['status']='ok' if report['checks_passed'] and report['source_free_exact_match'] else 'writer_error';write_json(root/'reports/ga_native_compatibility.json',report)
    if report['status']!='ok':raise ValueError('Native compatibility check failed; inspect report')
    if phase!='write':
        for q,r in zip(ev,requests):
            record(q,'M0','ga',r,lambda r=r:generate(model,tok,r,zeros),'source_free_zero_update')
            for condition,sid in [('P',q['source_id']),('W',wrong[q['source_id']])]:
                h=handles[sid];record(q,condition,'ga',r,lambda h=h,r=r:writer.read(h,r),h.artifact_hash)
    append_jsonl(out/'status.jsonl',{'status':'ok','run_id':run_id,'phase':phase,'slurm_job_id':os.environ.get('SLURM_JOB_ID')});analyze(cfg,lock,root)
    return {'status':'ok','run_id':run_id,'scope':'native_smoke_only','memory_handles':{k:asdict(v) for k,v in handles.items()}}
