import json
from dataclasses import asdict,replace
import numpy as np
import pytest
from memory_study.core import *
from memory_study.data.fixtures import *
from memory_study.composition.algebra import *
from memory_study.evaluation.metrics import *
from memory_study.retrieval.bm25 import *

def fixture():
    s=SourceEpisode('a','family','dev','Title','private source')
    r=WriteRecipe('ga','reader','writer','code','{}','patch')
    return s,r

def test_writer_boundary_and_cache():
    s,r=fixture();evaluation={'gold':'x','question':'q','evidence':'e'}
    before=writer_request(s,r);key=memory_key(s,r)
    evaluation.update(gold='z',question='changed',evidence='changed')
    assert before==writer_request(s,r) and key==memory_key(s,r)
    assert key!=memory_key(replace(s,text='changed'),r)
    assert key!=memory_key(s,replace(r,code_revision='new'))
    assert key!=memory_key(s,replace(r,seed=43))
    with pytest.raises(TypeError):SourceEpisode(**asdict(s),question='leak')
    with pytest.raises(TypeError):writer_request({**asdict(s),'gold':'leak'},r)
    with pytest.raises(TypeError):ReadRequest('q','q','t',gold='answer')

def test_memory_seal_detects_mutation(tmp_path):
    p=tmp_path/'weights';p.write_bytes(b'weights');m=MemoryHandle('k','s','sh','r',str(p),file_hash(p));m.verify()
    p.write_bytes(b'changed')
    with pytest.raises(ValueError):m.verify()

def test_cache_separates_memory_evidence_and_condition():
    q=ReadRequest('q','Question','Title');k=prediction_key('m',q,'P',{})
    assert k!=prediction_key('m2',q,'P',{})
    assert k!=prediction_key('m',replace(q,evidence='text'),'P',{})
    assert k!=prediction_key('m',q,'W',{})

def test_immutable_manifest(tmp_path):
    p=tmp_path/'manifest';write_json(p,{'a':1},True);write_json(p,{'a':1},True)
    with pytest.raises(ValueError):write_json(p,{'a':2},True)

def test_system_fold_preserves_text():
    messages=[{'role':'system','content':'You are a helpful assistant.'},{'role':'user','content':'Question'},{'role':'assistant','content':'Answer'}]
    out=fold_system(messages)
    assert out[0]['content']=='You are a helpful assistant.\n\nQuestion'
    assert out[1]==messages[2] and messages[0]['role']=='system'

def test_effective_update_sum_scaling_and_basis_invariance():
    a=np.array([[1.,2.],[3.,4.]]);b=np.array([[2.,-1.],[3.,5.]])
    updates=[(a,b,.5),(a*2,b,1.2)]
    aa,bb=concatenate(updates,.25)
    np.testing.assert_allclose(effective(aa,bb),.25*sum(effective(*u) for u in updates))
    q=np.array([[2.,1.],[0.,1.]])
    np.testing.assert_allclose(effective(q@a,b@np.linalg.inv(q),.5),effective(a,b,.5))
    aa,bb=truncated_sum(updates,2)
    np.testing.assert_allclose(effective(aa,bb),sum(effective(*u) for u in updates),atol=1e-12)

def test_metric_invalid_stays_zero():
    assert structured_score('explanation: amber','amber','category')['exact_match']==0
    assert structured_score('amber-000001','amber-000001','value')['suffix_accuracy']==1
    assert structured_score('birch-000001','amber-000001','value')['exact_match']==0

def test_deterministic_unique_synthetic_and_wrong_source():
    recs=make_records(42);assert recs==make_records(42)
    assert len({r['key'] for r in recs})==32 and len({r['suffix'] for r in recs})==32
    d=derangement(['a','b','c']);assert all(k!=v for k,v in d.items()) and set(d)==set(d.values())

class CharacterTokenizer:
    def encode(self,s,add_special_tokens=False):return list(s)
    def decode(self,ids,skip_special_tokens=False):return ''.join(ids)

def test_retrieval_coverage_dedup_budget_and_rh_identity():
    tok=CharacterTokenizer();ids=list('first amber key second birch key final tail')
    cc=chunks(ids,tok,16,4)
    assert set(i for c in cc for i in range(c.start,c.end))==set(range(len(ids)))
    rank=BM25(cc).search('amber');e,meta=pack(rank,ids,tok,1000)
    ranges=[i for m in meta for i in range(m['start'],m['end'])]
    assert len(ranges)==len(set(ranges))==len(ids)
    e2,m2=pack(rank,ids,tok,40);assert len(tok.encode(e2))<=40
    r=ReadRequest('q','amber','title',e2);h=ReadRequest('q','amber','title',e2)
    assert common_prompt(r)==common_prompt(h)

def test_cluster_bootstrap_preserves_pairing():
    result=paired_cluster_interval({'f1':[.5,.5],'f2':[.5]},resamples=100)
    assert result['mean']==.5 and result['ci95']==[.5,.5]
