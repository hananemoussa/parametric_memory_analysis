import ast,types
from pathlib import Path
import pytest,torch
from memory_study.writers.ga_memory_execution import tiled_native_merge


def reference(training=False):
    # Execute the actual pinned authors' function without importing their CUDA model.
    tree=ast.parse((Path(__file__).resolve().parents[1]/'third_party/ga/fastlora/model.py').read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='FastLoraLinear')
    method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_merge')
    scope={'torch':torch};exec(compile(ast.Module(body=[method],type_ignores=[]),'official_ga_merge','exec'),scope)
    return types.MethodType(scope['_merge'],types.SimpleNamespace(training=training,fastlora_training_attention_mask='abcdabcd'))


@pytest.mark.parametrize('dtype',[torch.float32,torch.bfloat16])
@pytest.mark.parametrize('causal',[False,True])
@pytest.mark.parametrize('merge_type',['sum','mean'])
def test_feature_tiling_equals_official_merge(dtype,causal,merge_type):
    torch.manual_seed(1);native=reference()
    # Both broadcast outer products and non-broadcast tensors; all original axes preserved.
    for x in [torch.randn(2,1,17,13,11,dtype=dtype).expand(-1,17,-1,-1,-1),torch.randn(2,17,17,13,11,dtype=dtype)]:
        expected=native(x,is_causal=causal,merge_type=merge_type)
        actual=tiled_native_merge(native,x,causal,merge_type,max_bytes=40000,min_segments=1)
        assert torch.equal(expected,actual)


def test_native_special_training_mask_is_preserved():
    native=reference(training=True);x=torch.randn(1,16,16,7,13,dtype=torch.bfloat16)
    assert torch.equal(native(x,True,'mean'),tiled_native_merge(native,x,True,'mean',max_bytes=10000,min_segments=1))


def test_source_only_output_elision_restores_on_exception():
    from memory_study.writers.ga_memory_execution import source_only_output_elision
    head=torch.nn.Linear(4,7);original=head.forward
    model=types.SimpleNamespace(config=types.SimpleNamespace(use_cache=True),get_output_embeddings=lambda:head)
    with pytest.raises(RuntimeError):
        with source_only_output_elision(model):
            assert head(torch.ones(2,3,4)).shape==(2,3,1)
            assert model.config.use_cache is False
            raise RuntimeError('interruption')
    assert head.forward==original and model.config.use_cache is True

