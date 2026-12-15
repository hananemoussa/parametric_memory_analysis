import types
import torch,pytest
from memory_study.writers import d2l
from memory_study.writers.d2l_cache_validation import validate_cached_execution


@pytest.mark.parametrize('corrupt',[False,True])
def test_same_execution_cache_checks_factors_and_restores_methods(tmp_path,monkeypatch,corrupt):
    class Model:
        device=torch.device('cpu')
        def __init__(self):self.base_model=types.SimpleNamespace(generate=self.read)
        def reset(self):self.memory=None
        def patch_lora_forward(self):pass
        def generate_weights(self,ids,mask):return {'layer':{'A':ids.float()}},None
        def combine_lora(self,raw,chunks,**kw):return {'layer':{'A':raw['layer']['A'].sum(dim=0,keepdim=True)}}
        def read(self,input_ids,**kw):return torch.cat([input_ids,self.memory['layer']['A'].sum().reshape(1,1).long()],dim=1)
        def generate(self,ctx_ids,ctx_attn_mask,n_ctx_chunks,**kw):
            raw,_=self.generate_weights(ctx_ids,ctx_attn_mask,None);self.memory=self.combine_lora(raw,n_ctx_chunks);return self.read(**kw)
    model=Model();original_generate=model.generate_weights;original_combine=model.combine_lora
    path=tmp_path/'weights.pt';torch.save({'layer':{'A':torch.tensor([[4.,7. if corrupt else 6.]])}},path)
    handle=types.SimpleNamespace(artifact_path=str(path),verify=lambda:None)
    writer=types.SimpleNamespace(model=model,tokenizer=types.SimpleNamespace(eos_token_id=0),activate=lambda h:setattr(model,'memory',torch.load(path,weights_only=True)))
    monkeypatch.setattr(d2l,'preprocess',lambda s,t:({'ctx_ids':torch.tensor([[1,2],[3,4]]),'ctx_attn_mask':torch.ones(2,2),'n_ctx_chunks':torch.tensor([2])},{}))
    if corrupt:
        with pytest.raises(ValueError,match='factors differ'):validate_cached_execution(writer,object(),handle,[1])
    else:
        result=validate_cached_execution(writer,object(),handle,[1]);assert result['fresh_same_execution_factors_bit_equal'] and result['native_cache_tokens_equal']
    assert model.generate_weights==original_generate and model.combine_lora==original_combine
