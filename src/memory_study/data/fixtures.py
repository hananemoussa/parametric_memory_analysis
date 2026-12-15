"""Tiny native-smoke fixtures, deliberately separate from the 4K PG-19 study."""
import random,string
from dataclasses import asdict
from memory_study.core import SourceEpisode,digest
CATEGORIES=('amber','birch','coral','delta','elm','flint','grove','harbor')
def make_records(seed,n=32):
    rng=random.Random(seed);keys=set();suffixes=set();records=[]
    while len(records)<n:
        key=''.join(rng.choices(string.ascii_uppercase+string.digits,k=12));suffix=f'{rng.randrange(1000000):06d}'
        if key in keys or suffix in suffixes:continue
        keys.add(key);suffixes.add(suffix);category=rng.choice(CATEGORIES)
        records.append({'key':key,'category':category,'suffix':suffix,'value':category+'-'+suffix,
                        'sentence':f'The registry entry for {key} has the assigned value {category}-{suffix}.'})
    return records

def smoke_episodes():
    sources=[];evaluation=[]
    for i in range(2):
        records=make_records(20261113+i,2);sid=f'native-smoke-{i}'
        source=SourceEpisode(sid,sid,'smoke',f'Registry {i}','\n'.join(r['sentence'] for r in records))
        sources.append(asdict(source))
        for j,r in enumerate(records):
            for kind in ['category','value']:
                q=f'What category is assigned to registry entry {r["key"]}?' if kind=='category' else f'What is the complete assigned value for registry entry {r["key"]}?'
                evaluation.append({'source_id':sid,'family_id':sid,'question_id':f'{sid}-{j}-{kind}','question':q,'gold':r[kind],'answer_type':kind,'evidence':r['sentence']})
    return sources,evaluation

def derangement(sources):
    """Within-type/length strata must be formed by caller; same mapping for all methods."""
    ids=sorted(sources,key=lambda x:digest(x))
    if len(ids)<2:raise ValueError('Wrong-source controls require >=2 sources per stratum')
    return {sid:ids[(i+1)%len(ids)] for i,sid in enumerate(ids)}
