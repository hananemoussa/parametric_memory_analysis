import json,time,torch
from pathlib import Path
from dataclasses import asdict
from memory_study.core import *
from memory_study.writers.ga import GAWriter,move,weights_hash
from memory_study.writers.partition_shift import encode_ga_shifted
POLICY='half_native_window_boundary_shift'
class GAShiftedWriter(GAWriter):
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
        weights,stats,rng,coverage=encode_ga_shifted(self.model,self.tokenizer,source,recipe.seed)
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
