"""Freeze completed scores for the November six-axis report; never include partial shards."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,collections,hashlib,datetime,statistics
P=Path(__file__).resolve().parent;ROOT=P.parent
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');DEST=P/'data'/('six_axis_update_'+stamp);DEST.mkdir()
def read(p):return json.loads(p.read_text())
def load_status(f):
 d=read(f);scope=f.parent.name
 if d.get('status') not in ['ok','completed_with_failures']:return scope,d,[],None
 path=ROOT/'results/six_axis'/scope/d['run_id']/'scores.jsonl'
 if not path.exists():return scope,d,[],None
 b=path.read_bytes();rr=[]
 for line in b.splitlines():
  r=json.loads(line);r['method']=d['method'];r['scope']=scope;r['run_id']=d['run_id'];r['partial_source_evaluation']=bool(d.get('partial_source_ids'))
  if scope=='composition':
   # Composition records predate read_id; derive an identity from the exact condition.
   r['read_id']=hashlib.sha256(json.dumps([r['question_id'],r['rule'],r['blocks'],r['variant'],r['condition']],sort_keys=True).encode()).hexdigest()
   r['port_rank_min']=min(r.get('deployment',{}).get('ranks',{}).values(),default=None)
   r['port_rank_max']=max(r.get('deployment',{}).get('ranks',{}).values(),default=None)

  keep=['method','scope','dataset','family_id','source_id','question_id','read_id','run_id','condition','variant','resource_status','answer_f1','exact_match','acc','score','probe','study_task','version','pair_id','paired_question_id','changed','queried_fact_count','block_count','added_distractor_tokens','evidence_position','question','metric','rule','blocks','kind','group','port_rank_min','port_rank_max','partial_source_evaluation']
  rr.append({k:r[k] for k in keep if k in r})
 return scope,d,rr,dict(path=str(path.relative_to(ROOT)),sha256=hashlib.sha256(b).hexdigest(),rows=len(rr))
scopes=['core','derived','scaling','factload','pieces','preservation','coldwrite','composition'];files=[f for s in scopes for f in sorted((ROOT/'reports/six_axis'/s).glob('*.json'))]
rows=[];inputs=[];counts=collections.Counter()
with ThreadPoolExecutor(max_workers=8) as pool:
 for scope,d,rr,provenance in pool.map(load_status,files):
  counts[scope,d.get('method','?'),d.get('status','?')]+=1;rows.extend(rr)
  if provenance:inputs.append(provenance)
deduplicated={}
for r in rows:
 key=(r['scope'],r['method'],r['read_id'])
 if r['scope']=='composition':key+=(r['group'],)
 old=deduplicated.get(key)
 if old is None or old.get('partial_source_evaluation') and not r.get('partial_source_evaluation'):deduplicated[key]=r
 elif not old.get('partial_source_evaluation') and not r.get('partial_source_evaluation'):raise AssertionError(('Duplicate canonical score',key))
rows=list(deduplicated.values())
print('Loaded',len(rows),'unique scores',flush=True)
# The assessment key includes the run, since read IDs repeat across methods.
def load_assessment(f):
 b=f.read_bytes();d=json.loads(b);return d,dict(path=str(f.relative_to(ROOT)),sha256=hashlib.sha256(b).hexdigest())
judges={};errors=0;assfiles=sorted((ROOT/'reports/six_axis/assessment/core/predictions').glob('*.json'))
with ThreadPoolExecutor(max_workers=8) as pool:
 for d,prov in pool.map(load_assessment,assfiles):
  inputs.append(prov)
  if d.get('status')=='assessment_error':errors+=1;continue
  judges[Path(d['result_file']).parent.name,d['read_id']]=d
for r in rows:
 j=judges.get((r['run_id'],r['read_id']))
 if j:
  r['semantic']=float(j.get('semantic',{}).get('parsed',{}).get('verdict')=='correct');r['extracted_em']=j.get('extracted_exact_match');r['calibration_passed']=j['calibration_passed']
# No duplicate observations; separate scope replicates are intentional.
keys=[(r['scope'],r['method'],r['run_id'],r['read_id']) for r in rows];assert len(keys)==len(set(keys))
(DEST/'scores.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
cost=[];cost_status=collections.Counter()
for f in sorted((ROOT/'reports/six_axis/cost').glob('*/*.json')):
 b=f.read_bytes();d=json.loads(b);cost_status[d.get('status','unknown')]+=1
 if d.get('status')!='ok':continue
 inputs.append(dict(path=str(f.relative_to(ROOT)),sha256=hashlib.sha256(b).hexdigest()))
 for s in d.get('summary',[]):
  check=next((c for c in d.get('kv_cache_validation',[]) if c['condition']==s['condition'] and c['batch']==s['batch_size']),{})
  cost.append(dict(method=d['method'],source_id=d['source_id'],hardware=d['hardware'],cache_tokens_equal=check.get('generated_tokens_equal'),cache_initial_logit_max_abs=check.get('initial_logit_max_abs'),**s))
(DEST/'cost.json').write_text(json.dumps(cost))
extra={}
for name,path in [('derived_counts','manifests/six_axis/derived_counts.json'),('calibration0','reports/six_axis/assessment/core/calibration-0.json'),('calibration1','reports/six_axis/assessment/core/calibration-1.json')]:
 f=ROOT/path
 if f.exists():extra[name]=read(f);inputs.append(dict(path=path,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
(DEST/'metadata.json').write_text(json.dumps(dict(created_utc=stamp,status_counts=[dict(scope=k[0],method=k[1],status=k[2],count=v) for k,v in sorted(counts.items())],assessment_errors=errors,assessment_records=len(judges),cost_status=dict(cost_status),**extra),indent=2))
(DEST/'inputs.json').write_text(json.dumps(inputs,indent=2))
(P/'six_axis_update_snapshot.json').write_text(json.dumps(dict(directory=str(DEST.relative_to(P)),created_utc=stamp,score_rows=len(rows),inputs=len(inputs)),indent=2)+'\n')
print('SNAPSHOT',DEST,flush=True)
