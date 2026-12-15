"""Real cached-development adapters: effective-export and official PEFT layer parity."""
import json,os,gc,traceback
from pathlib import Path
import torch
from memory_study.core import *
from memory_study.composition.operators import export_native
from memory_study.composition.deployment import deploy
from memory_study.readers.loading import load_plain
root=Path(__file__).resolve().parents[1];report={'status':'running','job_id':os.environ.get('SLURM_JOB_ID'),'checks':[]}
try:
 base,tok,_=load_plain(root)
 for method,run in [('ga','50fbf86560c75914897b'),('d2l','c32abf621e44a76ecdd4'),('lift',None)]:
  path=root/'artifacts/lift_handles/synthetic-dev-00.json' if run is None else root/'results'/run/'write-synthetic-dev-00.json';h=MemoryHandle(**json.loads(path.read_text())['handle']);dynamic,static,prov=export_native(h,method)
  model,meta=deploy(base,[dynamic],[static],'sum',1.,None)
  worst=0.
  with torch.inference_mode():
   for name,f in dynamic.items():
    torch.manual_seed(91);x=torch.randn(1,3,f.a.shape[1],device='cuda',dtype=torch.float32)*.01
    expected=(x@f.a.cuda().float().T@f.b.cuda().float().T)*f.scale
    if name in static:
     s=static[name];expected+=(x@s.a.cuda().float().T@s.b.cuda().float().T)*s.scale
    layer=model.get_base_model().get_submodule(name.removesuffix('.weight'));actual=layer.lora_B['default'](layer.lora_A['default'](x))*layer.scaling['default'];err=((actual-expected).norm()/expected.norm().clamp_min(1e-12)).item();worst=max(worst,err)
    assert err<1e-4,(method,name,err)
   ids=tok.apply_chat_template([{'role':'user','content':'Reply briefly.'}],add_generation_prompt=True,return_tensors='pt').cuda();generated=model.generate(inputs=ids,attention_mask=torch.ones_like(ids),max_new_tokens=8,do_sample=False,pad_token_id=tok.eos_token_id)
  report['checks'].append({'method':method,'maximum_layer_relative_l2':worst,'export':prov,'deployment':meta,'short_read_generated_tokens':generated[0,ids.shape[1]:].tolist()});base=model.unload();del model,dynamic,static;gc.collect();torch.cuda.empty_cache()
 report['status']='ok'
except Exception as e:report.update(status='failed',exception=str(e),traceback=traceback.format_exc());raise
finally:write_json(root/'reports/analysis_round1/composition/deployment_gate.json',report)
