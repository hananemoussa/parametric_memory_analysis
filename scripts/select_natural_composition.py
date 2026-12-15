"""Freeze strength/density using all eight reserved development families only."""
import argparse,json,collections
from pathlib import Path
from memory_study.core import *
p=argparse.ArgumentParser();p.add_argument('--method',required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];groups=collections.defaultdict(lambda:collections.defaultdict(list));inputs=[]
for i in range(8):
 status=json.loads((root/f'reports/natural_axes/composition/dev/{a.method}/{i:03d}.json').read_text());assert status['status']=='ok','Require complete valid development sweep before selecting';path=root/'results/natural_axes'/status['run_id']/'composition_scores.jsonl';inputs.append({'path':str(path),'sha256':file_hash(path)})
 for row in map(json.loads,path.read_text().splitlines()):
  if row['answer_type']=='fictional_fact':
   c=row['config'];assert c['blocks']==4 and c['rank']==128;groups[c['rule'],c['strength'],c['density']][row['family_id']].append(row['acc'])
rank_strength={v:i for i,v in enumerate([1.,.5,.25,2.])};rank_density={v:i for i,v in enumerate([.5,.2,1.,None])};table=[]
for (rule,strength,density),families in groups.items():
 assert len(families)==8;table.append({'rule':rule,'strength':strength,'density':density,'family_mean':sum(sum(v)/len(v) for v in families.values())/8})
selected={}
for rule in ['sum','mean','svd_sum','ties']:
 selected[rule]=sorted([r for r in table if r['rule']==rule],key=lambda r:(-r['family_mean'],rank_strength[r['strength']],rank_density[r['density']]))[0]
write_json(root/f'reports/natural_axes/composition/selection-{a.method}.json',{'split':'dev','families':8,'inputs':inputs,'selected':selected,'development_table':table,'objective':'Macro target-event official MC accuracy;4 documents;rank128;8 dev targets with disjoint background events','test_scores_accessed':False},immutable=True)
