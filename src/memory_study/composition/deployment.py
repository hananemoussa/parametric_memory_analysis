"""Local deployment orchestration; official PEFT LoRA and global authors' TIES.

FP32 effective-update algebra is a declared read-path port, including singleton
controls. Native BF16 two-matmul rounding need not be bit-identical.
"""
import gc,time
from pathlib import Path
import torch
from memory_study.composition.operators import Factors,concatenate,truncated_svd
from memory_study.composition.official_ties import merge_canonical_rows

def canonical_layout(model):
    cursor=0;layout={}
    for name,p in sorted(model.named_parameters()):
        layout[name]=(cursor,cursor+p.numel(),tuple(p.shape));cursor+=p.numel()
    return layout,cursor

class GlobalTies:
    def __init__(self,root,updates,layout,density,directory):
        directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
        self.path=directory/'ties-input.f32';self.output_path=directory/'ties-output.f32';self.layout=layout
        n=max(v[1] for v in layout.values());start=time.perf_counter()
        # Truncate old incomplete construction files; original sealed memories stay intact.
        for p,size in [(self.path,len(updates)*n*4),(self.output_path,n*4)]:
            with p.open('wb') as f:f.truncate(size)
        vectors=torch.from_file(str(self.path),shared=True,size=len(updates)*n,dtype=torch.float32).reshape(len(updates),n)
        for row,update in enumerate(updates):
            for name,f in update.items():
                lo,hi,shape=layout[name];assert shape==(f.b.shape[0],f.a.shape[1])
                dense=(f.b.cuda().float()@f.a.cuda().float())*f.scale
                vectors[row,lo:hi].copy_(dense.cpu().reshape(-1));del dense
        merged=torch.from_file(str(self.output_path),shared=True,size=n,dtype=torch.float32)
        pieces,provenance=merge_canonical_rows(root,vectors,density)
        for lo,piece in pieces:merged[lo:lo+piece.numel()].copy_(piece)
        del vectors,pieces;gc.collect();self.path.unlink()
        self.vector=merged;self.provenance=provenance|{'construction_seconds':time.perf_counter()-start,'canonical_parameter_names':list(layout),'dense_workspace_bytes':(len(updates)+1)*n*4}
    def layer(self,name):
        lo,hi,shape=self.layout[name];return self.vector[lo:hi].reshape(shape)
    def close(self):
        del self.vector;gc.collect();self.output_path.unlink(missing_ok=True)

def layer_factors(updates,statics,name,rule,strength,rank,ties=None,device="cuda"):
    static=statics[0].get(name)
    for other in statics[1:]:
        assert set(other)==set(statics[0])
        if static is not None:
            f=other[name];assert f.scale==static.scale and torch.equal(f.a,static.a) and torch.equal(f.b,static.b)
    if rule=='ties':
        dense=ties.layer(name).to(device)*strength
        if static is not None:dense.add_((static.b.to(device).float()@static.a.to(device).float())*static.scale)
        if rank is None:
            # Exact factorization with the smaller identity; no SVD rank truncation.
            if dense.shape[0]<=dense.shape[1]:return Factors(dense,torch.eye(dense.shape[0],device=device))
            return Factors(torch.eye(dense.shape[1],device=device),dense)
        u,s,vh=torch.linalg.svd(dense,full_matrices=False);k=min(rank,len(s));return Factors(vh[:k],u[:,:k]*s[:k])
    mult=strength/(len(updates) if rule=='mean' else 1.)
    terms=[Factors(u[name].a.to(device),u[name].b.to(device),u[name].scale*mult) for u in updates]
    if static is not None:terms.append(Factors(static.a.to(device),static.b.to(device),static.scale))
    return truncated_svd(terms,rank) if rank is not None else concatenate(terms)

def deploy(base,updates,statics,rule,strength,rank,ties=None):
    from peft import LoraConfig,get_peft_model
    names=sorted(updates[0]);assert all(sorted(u)==names for u in updates)
    ranks={}
    for name in names:
        f=updates[0][name];maximum=min(f.a.shape[1],f.b.shape[0])
        ranks[name.removesuffix('.weight')]=min(rank,maximum) if rank is not None else maximum if rule=='ties' else sum(u[name].a.shape[0] for u in updates)+(statics[0][name].a.shape[0] if name in statics[0] else 0)
    config=LoraConfig(r=8,lora_alpha=8,target_modules=list(ranks),rank_pattern=ranks,alpha_pattern=ranks,lora_dropout=0.,bias='none',task_type='CAUSAL_LM')
    model=get_peft_model(base,config);model.eval();model.requires_grad_(False)
    construction=time.perf_counter();bytes_=0
    for name in names:
        f=layer_factors(updates,statics,name,rule,strength,rank,ties,base.device)
        module=model.get_base_model().get_submodule(name.removesuffix('.weight'))
        # PEFT's official forward casts inputs to adapter dtype; FP32 is declared.
        module.lora_A['default'].weight.data=f.a.float().contiguous()
        module.lora_B['default'].weight.data=f.b.float().contiguous()
        assert module.scaling['default']==1.
        bytes_+=sum(x.numel()*x.element_size() for x in (f.a,f.b));del f
    if base.device.type=="cuda":torch.cuda.synchronize()
    return model,{'factor_bytes':bytes_,'ranks':ranks,'construction_seconds':time.perf_counter()-construction,'operator_dtype':'float32','reader_dtype':'bfloat16','backend':'official PEFT LoRA','native_rounding_equivalence':'not assumed; singleton port controls retained'}
