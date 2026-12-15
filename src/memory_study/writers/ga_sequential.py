"""Native GA sequential writing with audited balanced chunks and cached statistics.

This preserves the pinned `sequential` branch. `sequential-long` is a distinct
upstream path and is not silently substituted.
"""
import json,time
from dataclasses import asdict
from pathlib import Path
from memory_study.core import *
from memory_study.writers.ga import GAWriter,move,weights_hash

POLICY='native_sequential_balanced_v1'
def balanced_layout(token_count,max_window=1024):
    if token_count<1 or max_window<1:raise ValueError('Positive token count and window required')
    count=(token_count+max_window-1)//max_window
    width=(token_count+count-1)//count
    return {'token_count':token_count,'num_chunks':count,'window_size':width,'pad_tokens':count*width-token_count,'offsets':[[i*width,min((i+1)*width,token_count)] for i in range(count)]}

def encode_sequential(model,tokenizer,source,seed=42,max_window=1024):
    import torch
    if type(source) is not SourceEpisode:raise TypeError('SourceEpisode required')
    torch.manual_seed(seed);torch.cuda.manual_seed_all(seed)
    encoded=tokenizer(source.text,return_tensors='pt');ids=encoded.input_ids;mask=encoded.attention_mask
    layout=balanced_layout(ids.shape[-1],max_window)
    padded=torch.nn.functional.pad(ids,(0,layout['pad_tokens']),value=tokenizer.pad_token_id).reshape(1,layout['num_chunks'],layout['window_size']).to(model.device)
    masks=torch.nn.functional.pad(mask,(0,layout['pad_tokens']),value=0).reshape_as(padded).to(model.device)
    if masks.sum().item()!=ids.numel():raise ValueError('Source coverage mismatch')
    with torch.inference_mode():
        outputs=model(input_ids=padded,attention_mask=masks,output_hidden_states=True)
        rng={'cpu':torch.get_rng_state(),'cuda':torch.cuda.get_rng_state(model.device).cpu()}
        exported=model.to_lora_weights(outputs.hidden_states,masks,return_outer_product=True)
    stats={name:v['outer_product'] for name,v in exported.items()}
    weights={name:{k:v[k] for k in ('lora_a','lora_b')} for name,v in exported.items()}
    coverage={'policy':POLICY,'source_token_ids':ids[0].tolist(),'source_tokens_without_special':len(tokenizer.encode(source.text,add_special_tokens=False)),'writer_tokens_including_special':ids.numel(),'attention_mask':masks.cpu().tolist(),'bos_token_id':tokenizer.bos_token_id,**layout}
    return weights,stats,rng,coverage

def replay_statistics(model,stats,rng):
    """Replay native normalization with its exact RNG state, preserving ambient RNG."""
    import torch
    device=model.device;index=device.index if device.index is not None else torch.cuda.current_device()
    with torch.random.fork_rng(devices=[index]),torch.inference_mode():
        torch.set_rng_state(rng['cpu'].cpu());torch.cuda.set_rng_state(rng['cuda'].cpu(),device)
        result={}
        for name in model.base_model.targeted_module_names:
            m=model.base_model.model.get_submodule(name)
            if m.fastlora_merge!='pre-norm-sum' or m.fastlora_norm!='svd':raise ValueError('Unsupported native normalization')
            normalized=m._normalize(stats[name].to(device).unsqueeze(1))
            aa=normalized.squeeze(1).transpose(-2,-1)@m.fastlora_A1.weight.data.unsqueeze(0)
            bb=m.fastlora_B.weight.data.unsqueeze(0).expand(aa.shape[0],-1,-1)
            result[name]={'lora_a':aa,'lora_b':bb}
    return result

class GASequentialWriter(GAWriter):
    def write(self,source,recipe):
        import torch
        writer_request(source,recipe);settings=json.loads(recipe.settings_json)
        if settings.get('policy')!=POLICY or settings.get('max_window_size')!=1024:raise ValueError('Explicit native sequential recipe required')
        key=memory_key(source,recipe);directory=self.root/'artifacts/memories/ga_sequential'/key;record=directory/'record.json'
        if record.exists():
            r=json.loads(record.read_text());h=MemoryHandle(**r['handle']);h.verify()
            if h.cache_key!=key or file_hash(r['statistics_path'])!=r['statistics_hash']:raise ValueError('Cached artifact mismatch')
            return h
        self.restore_source_free_state();torch.cuda.synchronize();start=time.perf_counter();torch.cuda.reset_peak_memory_stats()
        weights,stats,rng,coverage=encode_sequential(self.model,self.tokenizer,source,recipe.seed)
        torch.cuda.synchronize();inference_seconds=time.perf_counter()-start
        directory.mkdir(parents=True,exist_ok=True);path=directory/'weights.pt';stats_path=directory/'statistics.pt'
        for destination,obj in [(path,move(weights,'cpu')),(stats_path,{'statistics':{k:v.cpu() for k,v in stats.items()},'rng':rng})]:
            tmp=destination.with_suffix('.tmp');torch.save(obj,tmp);tmp.replace(destination)
        h=MemoryHandle(key,source.source_id,source.source_hash,digest(asdict(recipe)),str(path),file_hash(path))
        layers=[]
        for name,value in weights.items():
            m=self.model.base_model.model.get_submodule(name)
            layers.append({'layer':name,'A_shape':list(value['lora_a'].shape),'B_shape':list(value['lora_b'].shape),'orientation':'delta_W = scaling * B @ A','scaling':float(m.fastlora_scaling),'allocated_rank':value['lora_a'].shape[-2],'effective_rank':None,'dtype':str(value['lora_a'].dtype),'factor_bytes':sum(v.numel()*v.element_size() for v in value.values())})
        write_json(record,{'handle':asdict(h),'family_id':source.family_id,'split':source.split,'source_bytes':len(source.text.encode()),'recipe':asdict(recipe),'coverage':coverage,'tensor_hash':weights_hash(weights),'layers':layers,'statistics_path':str(stats_path),'statistics_hash':file_hash(stats_path),'statistics_bytes':stats_path.stat().st_size,'serialized_bytes':path.stat().st_size,'write_inference_seconds':inference_seconds,'write_total_seconds':time.perf_counter()-start,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'gpu_count':1,'native_statistics_cached':True,'status':'ok'},immutable=True)
        return h
