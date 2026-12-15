import re

def structured_score(raw,gold,kind):
    value=raw.strip()
    pattern=r'(?:amber|birch|coral|delta|elm|flint|grove|harbor)' if kind=='category' else r'(?:amber|birch|coral|delta|elm|flint|grove|harbor)-[0-9]{6}'
    valid=re.fullmatch(pattern,value) is not None
    return {'exact_match':int(valid and value==gold),'parsing_status':'ok' if valid else 'invalid_output','suffix_accuracy':int(valid and value.rsplit('-',1)[-1]==gold.rsplit('-',1)[-1]) if kind=='value' else None}

def paired_cluster_interval(pairs,seed=20261113,resamples=10000):
    """Input family -> paired question differences; resample families, not questions."""
    import random
    if not pairs:return {'mean':None,'ci95':None,'families':0}
    means=[sum(v)/len(v) for _,v in sorted(pairs.items()) if v]
    if not means:return {'mean':None,'ci95':None,'families':0}
    rng=random.Random(seed);est=sorted(sum(rng.choices(means,k=len(means)))/len(means) for _ in range(resamples))
    return {'mean':sum(means)/len(means),'ci95':[est[int(.025*resamples)],est[min(resamples-1,int(.975*resamples))]],'families':len(means),'resamples':resamples}

def crossed_cluster_interval(pairs,seed=20261113,resamples=10000):
    """family -> probe_id -> paired difference; independently resample both axes."""
    import numpy as np
    families=sorted(pairs);probes=sorted({q for values in pairs.values() for q in values})
    if not families or not probes:return {'mean':None,'ci95':None,'families':0,'probes':0}
    matrix=np.asarray([[pairs[f].get(q,np.nan) for q in probes] for f in families],dtype=float)
    # Incomplete crossed designs are not silently converted to source-only intervals.
    if np.isnan(matrix).any():return {'mean':float(np.nanmean(matrix)),'ci95':None,'families':len(families),'probes':len(probes),'paired_cells':int(np.isfinite(matrix).sum()),'missing_cells':int(np.isnan(matrix).sum()),'note':'Complete paired source/probe rectangle required for crossed interval'}
    rng=np.random.default_rng(seed);boot=[]
    for start in range(0,resamples,256):
        count=min(256,resamples-start);ii=rng.integers(len(families),size=(count,len(families)));jj=rng.integers(len(probes),size=(count,len(probes)));boot.extend(matrix[ii[:,:,None],jj[:,None,:]].mean(axis=(1,2)).tolist())
    return {'mean':float(matrix.mean()),'ci95':np.quantile(boot,[.025,.975]).tolist(),'families':len(families),'probes':len(probes),'paired_cells':int(matrix.size),'resamples':resamples,'resampling':'crossed independent source-memory and probe-question clusters'}
