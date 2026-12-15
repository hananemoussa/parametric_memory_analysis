"""Pinned Mistral D2L: native affixed chunking, generated factors, single-bias merge."""
import json,time
from pathlib import Path
from dataclasses import asdict
import torch
from memory_study.core import *
from memory_study.writers.ga import tensor_hash,weights_hash
BASE='mistralai/Mistral-7B-Instruct-v0.2'

def load_d2l(root):
    import ctx_to_lora.modeling.hypernet as native
    from transformers import AutoTokenizer
    prep=json.loads((root/'reports/d2l_preparation.json').read_text());lock=json.loads((root/'configs/artifacts.lock.json').read_text())
    checkpoint=next(x for x in prep['files'] if x['file'].endswith('pytorch_model.bin'))
    if file_hash(checkpoint['path'])!=checkpoint['sha256']:raise ValueError('D2L checkpoint hash changed')
    original=native.get_model;loads=[]
    def pinned(name,*args,**kwargs):
        if name!=BASE:raise ValueError('Unexpected reader/encoder model '+name)
        mk=dict(kwargs.pop('model_kwargs',None) or {});mk.update(revision=lock['models']['reader']['revision'],local_files_only=True,attn_implementation='sdpa')
        kwargs['model_kwargs']=mk;kwargs['use_flash_attn']=False
        result=original(name,*args,**kwargs);loads.append({'model':name,'revision':mk['revision'],'quantized_4bit':bool(getattr(result,'is_loaded_in_4bit',False)),'attention':result.config._attn_implementation});return result
    native.get_model=pinned
    try:
        state=torch.load(checkpoint['path'],map_location='cpu',weights_only=False)
        model=native.ModulatedPretrainedModel.from_state_dict(state,train=False,use_flash_attn=False,use_sequence_packing=False,use_base_input_as_ctx=False)
    finally:native.get_model=original
    model.eval();model.requires_grad_(False);model.reset()
    # Official evaluation switch; avoids flattening all reader layers into a huge batch.
    model.enable_iterative_mode(True)
    tok=AutoTokenizer.from_pretrained(BASE,revision=lock['models']['reader']['revision'],local_files_only=True,padding_side='left',truncation_side='left');tok.pad_token_id=tok.eos_token_id
    ctx_tok=AutoTokenizer.from_pretrained(BASE,revision=lock['models']['reader']['revision'],local_files_only=True,padding_side='left',truncation_side='left');ctx_tok.pad_token_id=ctx_tok.eos_token_id
    template=Path(str(root/'third_party/d2l/chat_templates'/BASE)+'.jinja').read_text().replace('    ','').replace('\n','');ctx_tok.chat_template=template
    return model,tok,ctx_tok,{'loads':loads,'reader_quantized':bool(getattr(model.base_model,'is_loaded_in_4bit',False)),'context_encoder_quantized':any(type(m).__name__=='Linear4bit' for m in model.ctx_encoder.base_model.modules()),'context_encoder_4bit_modules':sum(type(m).__name__=='Linear4bit' for m in model.ctx_encoder.base_model.modules()),'context_encoder_quantization_requested':bool(model.ctx_encoder_args.quantize_ctx_encoder),'native_context_template':template,'attention_compatibility_port':'SDPA for reader and separate context encoder; native precision/quantization retained','native_iterative_mode':True,'writer_chunk_microbatch':1,'merge_device':'cpu','head_bias':bool(model.hypernet.config.use_bias),'lora_alpha_native_scaling':model.peft_config.lora_alpha}

def preprocess(source,tokenizer):
    from ctx_to_lora.data.processing import tokenize_ctx_text,split_too_long_ctx
    from ctx_to_lora.data.collator import generation_collator
    from ctx_to_lora.data.definitions import CTX_AFFIXES
    if type(source) is not SourceEpisode:raise TypeError('Source-only object required')
    ids=tokenize_ctx_text({'context':[source.text]},tokenizer)['ctx_ids'][0]
    split=split_too_long_ctx({'ctx_ids':ids},BASE,None,512,-1,None,False);chunks=split['ctx_ids'];prefix=CTX_AFFIXES[BASE]['prefix'];suffix=CTX_AFFIXES[BASE]['suffix'];restored=[]
    for i,c in enumerate(chunks):
        if len(chunks)==1:part=c
        else:part=c[len(prefix) if i>0 else 0:len(c)-len(suffix) if i<len(chunks)-1 else len(c)]
        restored.extend(part)
    if restored!=ids:raise ValueError('Native chunk policy lost/repeated source tokens')
    # Upstream collator also requires input/label fields. Constants never contain evaluation data.
    batch=generation_collator([{'input_ids':[tokenizer.bos_token_id,tokenizer.eos_token_id],'labels':torch.tensor([-100,0]),'ctx_ids':chunks}],tokenizer)
    fields={k:batch[k] for k in ['ctx_ids','ctx_attn_mask','n_ctx_chunks']}
    coverage={'native_token_ids':ids,'chunk_token_ids':chunks,'chunk_post_affix_lengths':[len(c) for c in chunks],'n_chunks':len(chunks),'native_nominal_max_chunk_len':512,'resolved_policy':'upstream balanced split on affixed full context, then per-chunk affixes; actual chunk lengths can exceed 512','source_text_stripped_as_upstream':source.text!=source.text.strip(),'all_native_tokens_covered_once':True}
    return fields,coverage

class D2LWriter:
    def __init__(self,model,tokenizer,root):self.model=model;self.tokenizer=tokenizer;self.root=Path(root)
    def restore_source_free_state(self):self.model.reset()
    def write(self,source,recipe):
        writer_request(source,recipe);key=memory_key(source,recipe);directory=self.root/'artifacts/memories/d2l'/key;record=directory/'record.json'
        if record.exists():h=MemoryHandle(**json.loads(record.read_text())['handle']);h.verify();return h
        self.model.reset();torch.manual_seed(recipe.seed);fields,coverage=preprocess(source,self.tokenizer);fields={k:v.to(self.model.device) for k,v in fields.items()}
        torch.cuda.synchronize();start=time.perf_counter();torch.cuda.reset_peak_memory_stats()
        with torch.inference_mode():
            # Chunks are independent native batch rows. Preserve padding/masks/order,
            # call the authors' generator per row, and merge once with one head bias.
            parts=[]
            for i in range(fields['ctx_ids'].shape[0]):
                raw,layernorms=self.model.generate_weights(fields['ctx_ids'][i:i+1],fields['ctx_attn_mask'][i:i+1])
                if layernorms:raise ValueError('Unexpected extra layernorm updates require explicit persistence')
                parts.append({k:{n:t.cpu() for n,t in v.items()} for k,v in raw.items()})
                del raw
            raw={k:{n:torch.cat([v[k][n] for v in parts],dim=0) for n in parts[0][k]} for k in parts[0]}
            bias=self.model.hypernet.get_head_bias() if self.model.hypernet.config.use_bias else None
            if bias is not None:bias={k:{n:t.cpu() for n,t in v.items()} for k,v in bias.items()}
            merged=self.model.combine_lora(raw,fields['n_ctx_chunks'].cpu(),lora_bias=bias)
        torch.cuda.synchronize();seconds=time.perf_counter()-start;directory.mkdir(parents=True,exist_ok=True);path=directory/'weights.pt';tmp=directory/'weights.tmp';torch.save({k:{n:t.cpu() for n,t in v.items()} for k,v in merged.items()},tmp);tmp.replace(path)
        h=MemoryHandle(key,source.source_id,source.source_hash,digest(asdict(recipe)),str(path),file_hash(path))
        write_json(record,{'handle':asdict(h),'family_id':source.family_id,'split':source.split,'recipe':asdict(recipe),'coverage':coverage,'source_bytes':len(source.text.encode()),'serialized_bytes':path.stat().st_size,'write_inference_seconds':seconds,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'execution':{'native_iterative_mode':True,'writer_chunk_microbatch':1,'merge_device':'cpu'},'head_bias_included_once':True,'scaling':float(self.model.peft_config.lora_alpha),'orientation':'Delta_W[layer] = native_lora_alpha * B[layer].T @ A[layer]','factor_shapes':{k:{n:list(t.shape) for n,t in v.items()} for k,v in merged.items()},'dtype':str(next(iter(merged.values()))['A'].dtype),'status':'ok'},immutable=True)
        return h
    def activate(self,handle):
        self.model.reset()
        if handle is None:return
        from ctx_to_lora.modeling.lora_layer import apply_lora_to_layers
        handle.verify();weights=torch.load(handle.artifact_path,map_location=self.model.device,weights_only=True)
        self.model.patch_lora_forward();apply_lora_to_layers(self.model.base_model,self.model.hypernet.layer_indices,weights,torch.ones(1,dtype=torch.int32,device=self.model.device))
    def generation_model(self):return self.model.base_model
    def validate_native(self,source,handle,token_ids):
        fields,_=preprocess(source,self.tokenizer);fields={k:v.to(self.model.device) for k,v in fields.items()};ids=torch.tensor([token_ids],device=self.model.device)
        self.model.reset();self.model.patch_lora_forward()
        with torch.inference_mode():native=self.model.generate(**fields,input_ids=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=16,pad_token_id=self.tokenizer.eos_token_id)
        self.activate(handle)
        with torch.inference_mode():cached=self.model.base_model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=16,pad_token_id=self.tokenizer.eos_token_id)
        handle.verify()
        if not torch.equal(native,cached):raise ValueError('D2L native/cache generation parity failed')
        return {'native_cache_tokens_equal':True,'source_chunks':int(fields['n_ctx_chunks'].item())}
