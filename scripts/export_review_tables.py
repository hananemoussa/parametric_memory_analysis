"""Human-review CSVs derived from completed scored records; no new score selection."""
import csv,json,collections
from pathlib import Path
from memory_study.core import file_hash
root=Path(__file__).resolve().parents[1];source=root/'reports/analysis_round1_writeup.json';d=json.loads(source.read_text());out=root/'reports/review_tables';out.mkdir(exist_ok=True);inventory=[]
def flat(row,prefix=''):
 result={}
 for k,v in row.items():
  key=prefix+k
  if isinstance(v,dict):result.update(flat(v,key+'.'))
  elif isinstance(v,(list,tuple)):result[key]=json.dumps(v)
  else:result[key]=v
 return result
def save(name,rows):
 rows=[flat(r) for r in rows];fields=list(dict.fromkeys(k for r in rows for k in r));path=out/(name+'.csv')
 with path.open('w',newline='') as f:
  if fields:
   w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 inventory.append({'file':path.name,'rows':len(rows),'sha256':file_hash(path)})
for scope in sorted({r['scope'] for r in d['table']}):
 stem=scope.replace('/','_');save(stem,[r for r in d['table'] if r['scope']==scope]);save(stem+'_paired',[r for r in d['paired_contrasts'] if r['scope']==scope])
a=d['axis_details']
for key in ['cross_axis_contrasts','composition','native_maintenance','atomic_conditional_integration']:save(key,a[key])
for method,report in a['cost_measurements'].items():save('cost_'+method,report.get('summary',[]))
# Include absolute merger/maintenance scores, not only their paired differences.
for scope,filename in [('composition','composition_scores.jsonl'),('maintenance','maintenance_scores.jsonl')]:
 groups=collections.defaultdict(list)
 for method in ['ga','d2l','lift']:
  folder=root/'reports/analysis_round1'/scope/('test/'+method if scope=='composition' else '')
  for p in folder.glob('*.json' if scope=='composition' else method+'-*.json'):
   status=json.loads(p.read_text());path=root/'results/analysis_round1'/status.get('run_id','')/filename
   if status.get('status') not in ['ok','completed_with_failures'] or not path.exists():continue
   for row in map(json.loads,path.read_text().splitlines()):
    key={'method':method,'answer_type':row['answer_type']}
    key.update({'config':row['config']} if scope=='composition' else {'transition':row['transition'],'mode':row['mode']})
    groups[json.dumps(key,sort_keys=True)].append(row)
 table=[]
 for key,rows in groups.items():
  families=collections.defaultdict(list)
  for row in rows:families[row['family_id']].append(row['exact_match'])
  table.append(json.loads(key)|{'source_families':len(families),'scored_rows':len(rows),'failed_rows':sum(r['resource_status']!='ok' for r in rows),'mean_over_families':sum(sum(v)/len(v) for v in families.values())/len(families)})
 save(scope+'_absolute',table)
for key,filename in [('closed_book','results.json'),('extensions','extensions_results.json')]:
 p=root/'reports/entigraph'/filename
 if not p.exists():continue
 b=json.loads(p.read_text())
 for name,rows in b.items():
  if isinstance(rows,list) and rows and isinstance(rows[0],dict):save('entigraph_'+key+'_'+name,rows)
for role in ['entigraph_base','entigraph']:
 p=root/f'reports/entigraph/cost-{role}.json'
 if p.exists():save('cost_'+role,json.loads(p.read_text()).get('summary',[]))
(out/'inventory.json').write_text(json.dumps({'aggregate_generated_utc':d['generated_utc'],'aggregate_sha256':file_hash(source),'files':inventory,'limits':'Only completed scored records. Consult coverage for incomplete cells and infrastructure recovery. Zero-family contrasts are unavailable, not zero effects. Cost runtimes differ explicitly; KV equivalence limitations remain in reports/entigraph/cost_validation.json.'},indent=2)+'\n');print('Exported',len(inventory),'review CSV tables')
