from pathlib import Path
import torch
from memory_study.composition.official_ties import merge_effective_updates
ROOT=Path(__file__).resolve().parents[1]
def test_ties_uses_one_global_vector_not_per_layer_thresholds():
 updates=[{'a':torch.tensor([[100.,90.]]),'b':torch.tensor([[1.,2.]])},{'a':torch.tensor([[80.,70.]]),'b':torch.tensor([[3.,4.]])}]
 result,provenance=merge_effective_updates(ROOT,updates,.5)
 assert torch.equal(result['a'],torch.tensor([[90.,80.]]));assert torch.equal(result['b'],torch.tensor([[0.,3.]]));assert provenance['global_vector_elements']==4 and not provenance['algorithm_modified']
def test_ties_untrimmed_same_sign_matches_mean():
 u=[{'matrix':torch.tensor([[2.,-2.],[4.,-6.]])},{'matrix':torch.tensor([[4.,-4.],[8.,-2.]])}]
 result,_=merge_effective_updates(ROOT,u,1.)
 assert torch.equal(result['matrix'],(u[0]['matrix']+u[1]['matrix'])/2)

def test_memory_bounded_calls_equal_canonical_reference_with_global_ties_and_zeros():
    from pathlib import Path
    from memory_study.composition.official_ties import load_reference,merge_canonical_rows
    root=Path(__file__).resolve().parents[1];native,_=load_reference(root)
    # Opposing signs, equal magnitudes, untouched parameters, and a global majority
    # whose value differs from the majority within several aggregation slices.
    x=torch.tensor([[3.,1.,-2.,0.,4.,-7.,0.,0.,0.,5.,-5.,0.],[-3.,2.,2.,0.,4.,1.,0.,0.,0.,1.,-2.,0.],[1.,-2.,0.,0.,-1.,-1.,0.,0.,0.,2.,-3.,0.]])
    for density in [.2,.5,1.]:
        expected=native['ties_merging'](x,reset_thresh=density,merge_func='dis-mean') if density!=1 else native['disjoint_merge'](x,'dis-mean',native['resolve_sign'](x))
        for width in [1,3,7,100]:
            pieces,provenance=merge_canonical_rows(root,x.clone(),density,chunk_elements=width)
            actual=torch.cat([part for _,part in pieces]);assert torch.equal(actual,expected)
            assert provenance['global_sign_election'] and provenance['global_trimming']


def test_streamed_document_merge_matches_pinned_global_ties():
    from memory_study.composition.official_ties import load_reference
    from memory_study.protocol48.benchmark72_merge import global_cutoff, ties_layer

    native, _ = load_reference(ROOT)
    generator = torch.Generator().manual_seed(222)
    for unchanged in (0, 40, 1400):
        for density in (.2, .5, .95):
            active = torch.randn(4, 257, generator=generator).mul(3).round()
            complete = torch.cat((active, torch.zeros(4, unchanged)), dim=1)
            expected = native['ties_merging'](complete, reset_thresh=density, merge_func='dis-mean')[:257]
            layers = active.split((43, 38, 176), dim=1)
            cutoffs = [global_cutoff(lambda: (layer[row] for layer in layers), complete.shape[1], 257, density)
                       for row in range(4)]
            merged = [ties_layer(native, layer.clone(), cutoffs) for layer in layers]
            if sum(part[3] for part in merged) > 0:
                for values, indices, positive, _ in merged:
                    values[indices] = positive
            torch.testing.assert_close(torch.cat([part[0] for part in merged]), expected, rtol=0, atol=0)
