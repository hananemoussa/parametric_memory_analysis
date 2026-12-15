"""Analytical low-rank operators. Experimental mergers, not native writing."""
import numpy as np
def effective(a,b,scale=1.):return scale*np.asarray(b)@np.asarray(a)
def concatenate(updates,strength=1.):
    if not updates:raise ValueError('Empty updates')
    return np.concatenate([np.asarray(a) for a,b,s in updates],axis=0),np.concatenate([strength*s*np.asarray(b) for a,b,s in updates],axis=1)
def truncated_sum(updates,rank,strength=1.):
    if rank<1:raise ValueError('Positive rank required')
    delta=sum(effective(a,b,s) for a,b,s in updates)*strength
    u,s,vh=np.linalg.svd(delta,full_matrices=False);r=min(rank,len(s))
    return vh[:r],u[:,:r]*s[:r]
