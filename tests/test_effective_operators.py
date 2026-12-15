import torch
from memory_study.composition.operators import Factors,concatenate,truncated_svd,merge_sources

def test_fixed_rank_operator_matches_dense_optimal_svd_and_factor_basis_change():
    torch.manual_seed(72);a=torch.randn(4,9);b=torch.randn(8,4);change=torch.randn(4,4)+4*torch.eye(4)
    original=Factors(a,b,1.7);reparameterized=Factors(change@a,b@torch.linalg.inv(change),1.7)
    assert torch.allclose(original.dense(),reparameterized.dense(),atol=1e-5,rtol=1e-5)
    compressed=truncated_svd([original],2).dense();u,s,vh=torch.linalg.svd(original.dense(),full_matrices=False);optimal=(u[:,:2]*s[:2])@vh[:2]
    assert torch.allclose(compressed,optimal,atol=2e-5,rtol=2e-5)
    assert torch.allclose(truncated_svd([reparameterized],2).dense(),optimal,atol=2e-5,rtol=2e-5)

def test_shared_d2l_component_added_once_after_source_strength_and_mean():
    torch.manual_seed(17);x=Factors(torch.randn(3,7),torch.randn(6,3),45.254833995939045);y=Factors(torch.randn(2,7),torch.randn(6,2),45.254833995939045);bias=Factors(torch.randn(1,7),torch.randn(6,1),45.254833995939045)
    merged=merge_sources([{'weight':x},{'weight':y}],[{'weight':bias},{'weight':bias}],'mean',strength=.5)['weight']
    assert torch.allclose(merged.dense(),.25*(x.dense()+y.dense())+bias.dense(),atol=3e-5,rtol=2e-5)
    summed=concatenate([x,y]);assert torch.allclose(summed.dense(),x.dense()+y.dense(),atol=3e-5,rtol=2e-5)

def test_crossed_preservation_interval_resamples_memories_and_questions():
    from memory_study.evaluation.metrics import crossed_cluster_interval
    zero={f:{q:0. for q in range(5)} for f in range(4)}
    result=crossed_cluster_interval(zero,resamples=1000)
    assert result['ci95']==[0.,0.] and result['families']==4 and result['probes']==5
    varying={f:{q:(1. if q==0 else 0.) for q in range(5)} for f in range(4)}
    result=crossed_cluster_interval(varying,resamples=1000)
    assert result['mean']==.2 and result['ci95'][0]<.2<result['ci95'][1]
    del varying[0][0]
    assert crossed_cluster_interval(varying)['ci95'] is None
