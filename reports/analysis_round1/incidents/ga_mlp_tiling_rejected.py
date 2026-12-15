"""Bound allocation size by tiling features around the unchanged authors' merge.

The native sequential segment axes, causal mask, sum order and SVD are retained.
This is a local execution port, not the different native sequential-long recipe.
"""
import types


def tiled_native_merge(native, x, is_causal=False, merge_type='mean', *, max_bytes=512*1024**2, min_segments=96):
    import torch
    # FP32 feature tiling changes reduction-kernel low bits on CPU. Preserve
    # that path verbatim; the pinned writer's pre-normalization tensors are BF16.
    if x.dtype!=torch.bfloat16 or x.numel()*x.element_size()<=max_bytes or max(x.shape[1:3])<min_segments:
        return native(x,is_causal=is_causal,merge_type=merge_type)
    per_column=x.numel()//x.shape[-1]*x.element_size()
    width=max(1,max_bytes//per_column)
    return torch.cat([native(x[...,start:start+width],is_causal=is_causal,merge_type=merge_type)
                      for start in range(0,x.shape[-1],width)],dim=-1)


def install(model, *, max_bytes=512*1024**2, min_segments=96):
    """Instance-local wrappers only; pinned upstream files remain unchanged."""
    changed=[]
    for module in model.modules():
        if module.__class__.__name__!='FastLoraLinear':continue
        native=module._merge
        def merge(self,x,is_causal=False,merge_type='mean',_native=native):
            return tiled_native_merge(_native,x,is_causal,merge_type,max_bytes=max_bytes,min_segments=min_segments)
        module._merge=types.MethodType(merge,module);changed.append((module,native))
    assert changed,'No official FastLoraLinear found'
    return changed


def restore(changed):
    for module,native in changed:module._merge=native


def install_tokenwise_mlp(model, max_tokens=4096, min_tokens=32768):
    """Call the unchanged token-independent Mistral MLP on bounded token groups."""
    import torch
    changed=[]
    for module in model.modules():
        if module.__class__.__name__!='MistralMLP':continue
        assert not any(m.__class__.__name__=='FastLoraLinear' for m in module.modules()), 'Only unadapted tokenwise MLPs can be tiled'
        native=module.forward
        def forward(self,x,_native=native):
            if x.numel()//x.shape[-1]<min_tokens:return _native(x)
            flat=x.reshape(-1,x.shape[-1])
            return torch.cat([_native(flat[i:i+max_tokens]) for i in range(0,len(flat),max_tokens)],dim=0).reshape_as(x)
        module.forward=types.MethodType(forward,module);changed.append((module,native))
    assert changed
    return changed


from contextlib import contextmanager
@contextmanager
def source_only_output_elision(model):
    """The writer consumes hidden states only; omit unused logits and KV outputs."""
    head=model.get_output_embeddings();native=head.forward;config=model.config;use_cache=config.use_cache
    def unused(self,x):return x.new_zeros((*x.shape[:-1],1))
    head.forward=types.MethodType(unused,head);config.use_cache=False
    try:yield
    finally:head.forward=native;config.use_cache=use_cache
