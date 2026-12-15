"""Compare cache to official generate under the same declared execution policy.

Full-batch quantized encoder and microbatch1 can produce different factors and
argmax tokens. That is an execution-port diagnostic, not a cache-reload test.
"""
import torch
from memory_study.core import file_hash


def cpu_tree(value):
    if isinstance(value,torch.Tensor):return value.cpu()
    if isinstance(value,dict):return {k:cpu_tree(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return type(value)(cpu_tree(v) for v in value)
    return value


def validate_cached_execution(self,source,handle,token_ids):
    from memory_study.writers import d2l
    fields,_=d2l.preprocess(source,self.tokenizer);fields={k:v.to(self.model.device) for k,v in fields.items()}
    saved=torch.load(handle.artifact_path,map_location='cpu',weights_only=True)
    original_generate=self.model.generate_weights;original_combine=self.model.combine_lora;checks=[]
    def generate(ctx_ids,ctx_attn_mask=None,ctx_position_ids=None,**kwargs):
        assert ctx_position_ids is None and not kwargs
        parts=[]
        for i in range(ctx_ids.shape[0]):
            raw,norms=original_generate(ctx_ids[i:i+1],ctx_attn_mask[i:i+1])
            assert not norms;parts.append(cpu_tree(raw));del raw
        return {k:{n:torch.cat([part[k][n] for part in parts],dim=0) for n in parts[0][k]} for k in parts[0]},None
    def combine(*args,**kwargs):
        merged=original_combine(*cpu_tree(args),**cpu_tree(kwargs))
        equal=set(merged)==set(saved) and all(set(v)==set(saved[k]) and all(torch.equal(t,saved[k][n]) for n,t in v.items()) for k,v in merged.items())
        checks.append(equal)
        if not equal:raise ValueError('D2L fresh same-execution factors differ from sealed cache')
        return {k:{n:t.to(self.model.device) for n,t in v.items()} for k,v in merged.items()}
    ids=torch.tensor([token_ids],device=self.model.device);self.model.reset();self.model.patch_lora_forward()
    self.model.generate_weights=generate;self.model.combine_lora=combine
    try:
        with torch.inference_mode():native=self.model.generate(**fields,input_ids=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=16,pad_token_id=self.tokenizer.eos_token_id)
    finally:self.model.generate_weights=original_generate;self.model.combine_lora=original_combine
    self.activate(handle)
    with torch.inference_mode():cached=self.model.base_model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=16,pad_token_id=self.tokenizer.eos_token_id)
    handle.verify();assert checks and all(checks)
    if not torch.equal(native,cached):raise ValueError('D2L same-execution native/cache generation parity failed')
    return {'native_cache_tokens_equal':True,'fresh_same_execution_factors_bit_equal':True,'source_chunks':int(fields['n_ctx_chunks'].item()),'native_reference_execution':'official generate, chunkmicrobatch1 and official CPUcombine; matching sealed writer','full_batch_numerical_identity_claimed':False,'validation_port_sha256':file_hash(__file__)}


def install():
    from memory_study.writers.d2l import D2LWriter
    D2LWriter.validate_native=validate_cached_execution
