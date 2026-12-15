"""Study-specific paired summaries; never impute unobserved cells."""
import numpy as np

def cluster_summary(groups, replicates=2000, seed=20261118):
    values=np.array([np.mean(v) for v in groups.values() if len(v)],dtype=float)
    if not len(values):return {'contexts':0,'mean':None,'ci95':None}
    assert np.isfinite(values).all()
    rng=np.random.default_rng(seed)
    boots=values[rng.integers(0,len(values),(replicates,len(values)))].mean(1)
    return {'contexts':len(values),'observations':sum(len(v) for v in groups.values()),'mean':float(values.mean()),'ci95':np.quantile(boots,[.025,.975]).tolist()}

def conditional_gap(pairs, replicates=2000, seed=20261118):
    # One tuple (all constituent answers correct, main answer correct) per question group.
    x=np.array(pairs,dtype=bool).reshape(-1,2);den=int(x[:,0].sum());num=int((x[:,0]&~x[:,1]).sum())
    result={'numerator':num,'denominator':den,'total_question_groups':len(x),'gap':num/den if den else None,'ci95':None,'undefined_bootstrap_draws':None}
    if not len(x):return result
    rng=np.random.default_rng(seed);draw=x[rng.integers(0,len(x),(replicates,len(x)))];d=draw[:,:,0].sum(1);n=(draw[:,:,0]&~draw[:,:,1]).sum(1);ok=d>0
    result['undefined_bootstrap_draws']=int((~ok).sum())
    if ok.any():result['ci95']=np.quantile(n[ok]/d[ok],[.025,.975]).tolist()
    return result

def crossed_summary(matrix, replicates=2000, seed=20261118):
    x=np.asarray(matrix,dtype=float);assert x.ndim==2 and x.shape[0] and x.shape[1] and np.isfinite(x).all()
    rng=np.random.default_rng(seed);samples=[]
    for _ in range(replicates):
        i=rng.integers(x.shape[0],size=x.shape[0]);j=rng.integers(x.shape[1],size=x.shape[1]);samples.append(x[np.ix_(i,j)].mean())
    return {'memory_documents':x.shape[0],'unique_probes':x.shape[1],'paired_cells':x.size,'mean':float(x.mean()),'ci95':np.quantile(samples,[.025,.975]).tolist(),'resampling':'Independent document and probe resampling, with conditions paired in every cell; conditional on the sampled task mixture.'}
