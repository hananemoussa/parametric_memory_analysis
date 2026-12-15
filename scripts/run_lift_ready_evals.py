"""Run the fixed ready-adapter wave without waiting for unfinished training."""
import argparse,os,json,subprocess
from pathlib import Path
from six_axis_common import ROOT,digest,file_hash,write_json
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['ready_eval','ready_composition'],required=True);a=p.parse_args()
planpath=Path(os.environ['SIX_READY_PLAN']);plan=json.loads(planpath.read_text());worker=int(os.environ['SLURM_ARRAY_TASK_ID']);width=int(os.environ.get('SIX_WORKERS','8'));scope=os.environ.get('SIX_SCOPES','')
def verify_sources(ids):
 for sid in ids:
  actual=json.loads((ROOT/'artifacts/lift_handles'/f'{sid}.json').read_text())['handle']
  assert actual==plan['handles'][sid],sid

def call(name,method,args,env):subprocess.run([str(ROOT/'.venvs'/method/'bin/python'),str(ROOT/'scripts'/name),*args],env=env,cwd=ROOT,check=True)
completed=[]
if a.mode=='ready_eval':
 tasks=[t for t in plan['tasks'] if t['scope']==scope]
 for i,t in enumerate(tasks):
  if i%width!=worker:continue
  verify_sources(t['source_ids']);assert file_hash(ROOT/f'manifests/six_axis/{scope}/shards'/f"{t['shard']:04d}"/'config.json')==t['config_sha256']
  env=os.environ|{'SIX_SCOPE':scope};env.pop('SIX_SOURCE_IDS_JSON',None);label='lift'
  if t['partial']:
   env['SIX_SOURCE_IDS_JSON']=json.dumps(t['source_ids']);label+='-partial-'+digest(t['source_ids'])[:12]
  status=ROOT/f'reports/six_axis/{scope}/{label}-{t["shard"]:04d}.json'
  prior=json.loads(status.read_text()) if status.exists() else {}
  score=ROOT/f'results/six_axis/{scope}'/prior.get('run_id','absent')/'scores.jsonl'
  if prior.get('status') not in ['ok','completed_with_failures'] or not score.exists():
   call('run_six_axis_shard.py','lift',['--method','lift','--shard',str(t['shard'])],env)
   call('analyze_six_axis_shard.py','ga',['--method','lift','--shard',str(t['shard'])],env)
  result=json.loads(status.read_text());assert result['status'] in ['ok','completed_with_failures'];completed.append(dict(scope=scope,shard=t['shard'],run_id=result['run_id'],source_ids=t['source_ids'],status=result['status']))
  write_json(planpath.parent/f'eval-{scope}-{worker:02d}.json',dict(job_id=os.environ['SLURM_JOB_ID'],completed=completed,selection=plan['created_utc']))
else:
 for i,g in enumerate(plan['composition']):
  if i%width!=worker:continue
  verify_sources(g['blocks']);call('run_six_axis_composition.py','d2l',['--method','lift','--group',str(g['group'])],os.environ.copy())
  completed.append(g['group']);write_json(planpath.parent/f'composition-{worker:02d}.json',dict(job_id=os.environ['SLURM_JOB_ID'],completed=completed,selection=plan['created_utc']))
print('READY WAVE COMPLETE',a.mode,scope,worker,len(completed),flush=True)
