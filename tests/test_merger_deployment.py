import torch
from transformers import MistralConfig,MistralForCausalLM
from memory_study.composition.operators import Factors
from memory_study.composition.deployment import deploy,canonical_layout

def test_official_peft_deploys_effective_operator_and_unloads():
 torch.manual_seed(31)
 model=MistralForCausalLM(MistralConfig(vocab_size=32,hidden_size=16,intermediate_size=24,num_hidden_layers=2,num_attention_heads=4,num_key_value_heads=2)).eval()
 layout,n=canonical_layout(model);assert n==sum(p.numel() for p in model.parameters())
 name='model.layers.0.mlp.down_proj.weight';layer=model.model.layers[0].mlp.down_proj
 x=torch.randn(2,5,24);base_output=layer(x).detach();u=[]
 for r in [2,3]:u.append({name:Factors(torch.randn(r,24),torch.randn(16,r),.25)})
 deployed,meta=deploy(model,u,[{},{}],'mean',.5,None)
 layer=deployed.get_base_model().model.layers[0].mlp.down_proj
 expected=base_output+sum((x@f[name].a.T@f[name].b.T)*f[name].scale*.25 for f in u)
 assert torch.allclose(layer(x),expected,atol=2e-6)
 assert meta['ranks'][name.removesuffix('.weight')]==5
 plain=deployed.unload();assert torch.equal(plain.model.layers[0].mlp.down_proj(x),base_output)
