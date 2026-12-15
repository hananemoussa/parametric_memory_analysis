"""Local canonical export/algebra around pinned native memories and PyTorch kernels.

Scaling remains explicit on export. D2L's appended shared head component is
separated exactly, so alternative source mergers can include it only once.
"""
from dataclasses import dataclass
from pathlib import Path
import json
import torch
from memory_study.core import MemoryHandle,file_hash

@dataclass
class Factors:
    a: torch.Tensor
    b: torch.Tensor
    scale: float=1.
    def dense(self):return (self.b.float()@self.a.float())*self.scale

def export_native(handle,method):
    handle.verify();directory=Path(handle.artifact_path).parent;record=json.loads((directory/'record.json').read_text());dynamic={};static={}
    if method=='ga':
        weights=torch.load(handle.artifact_path,map_location='cpu',weights_only=True);layers={r['layer']:r for r in record['layers']}
        for name,w in weights.items():
            key=name.replace('.base_layer.','.')+'.weight';dynamic[key]=Factors(w['lora_a'].squeeze(0),w['lora_b'].squeeze(0),layers[name]['scaling'])
    elif method=='d2l':
        weights=torch.load(handle.artifact_path,map_location='cpu',weights_only=True)
        for name,w in weights.items():
            if name!='down_proj' or w['A'].shape[1]!=32:raise ValueError('Unexpected released D2L module/layer layout')
            for i in range(32):
                a=w['A'][0,i];b=w['B'][0,i].T;key=f'model.layers.{i}.mlp.{name}.weight'
                dynamic[key]=Factors(a[:-8],b[:,:-8],record['scaling']);static[key]=Factors(a[-8:],b[:,-8:],record['scaling'])
    elif method=='lift':
        from safetensors.torch import load_file
        weights=load_file(handle.artifact_path,device='cpu');config=json.loads((directory/'adapter_config.json').read_text())
        if config.get('use_rslora') or config.get('use_dora') or config.get('fan_in_fan_out') or config.get('bias','none')!='none':raise ValueError('Unexpected native LIFT LoRA recipe')
        for key,a in weights.items():
            if not key.endswith('.lora_A.weight'):continue
            bkey=key.replace('.lora_A.weight','.lora_B.weight');name=key.removeprefix('base_model.model.').removesuffix('.lora_A.weight')
            if config.get('rank_pattern') or config.get('alpha_pattern'):raise ValueError('Unregistered per-layer LIFT scale override')
            dynamic[name+'.weight']=Factors(a,weights[bkey],float(config['lora_alpha'])/int(config['r']))
    else:raise ValueError(method)
    if not dynamic:raise ValueError('Empty effective export')
    for f in list(dynamic.values())+list(static.values()):assert f.a.ndim==f.b.ndim==2 and f.a.shape[0]==f.b.shape[1]
    return dynamic,static,{'native_memory_hash':handle.artifact_hash,'native_record_hash':file_hash(directory/'record.json'),'method':method,'factor_scaling_preserved':True,'shared_component_separated':bool(static),'implementation':'local canonical export; no factor averaging'}

def concatenate(factors,strength=1.):
    """Exact sum in FP32; torch.cat corresponds to PEFT's official cat algebra."""
    if not factors:raise ValueError('No factors')
    return Factors(torch.cat([f.a.float() for f in factors],dim=0),torch.cat([f.b.float()*(f.scale*strength) for f in factors],dim=1),1.)

def truncated_svd(factors,rank):
    """Exact small-core QR/SVD of the summed low-rank operator; no randomized approximation."""
    if rank<1:raise ValueError('Positive rank required')
    f=concatenate(factors);qb,rb=torch.linalg.qr(f.b,mode='reduced');qa,ra=torch.linalg.qr(f.a.T,mode='reduced');u,s,vh=torch.linalg.svd(rb@ra.T,full_matrices=False);k=min(rank,len(s));return Factors(vh[:k]@qa.T,(qb@u[:,:k])*s[:k],1.)

def merge_sources(updates,static_components,rule,strength=1.,rank=None):
    if rule not in ['sum','mean','svd_sum']:raise ValueError('TIES uses the separate unchanged official global-vector implementation')
    names=sorted(updates[0]);assert all(sorted(u)==names for u in updates)
    assert len(static_components)==len(updates)
    for static in static_components[1:]:
        assert set(static)==set(static_components[0])
        for key,f in static.items():
            first=static_components[0][key];assert f.scale==first.scale and torch.equal(f.a,first.a) and torch.equal(f.b,first.b),'D2L shared head component differs across block exports'
    out={};multiplier=strength/(len(updates) if rule=='mean' else 1.)
    for name in names:
        terms=[Factors(u[name].a,u[name].b,u[name].scale*multiplier) for u in updates]
        if name in static_components[0]:terms.append(static_components[0][name])
        out[name]=truncated_svd(terms,rank) if rank is not None else concatenate(terms)
    return out
