"""Bounded, resumable execution of frozen replacement experiments."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
from memory_study.core import digest,file_hash,write_json,MemoryHandle,SourceEpisode
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'manifests/priority_v2_remaining';REP=ROOT/'reports/priority_v2_remaining'
def rows(p):return list(map(json.loads,p.read_text().splitlines()))
def call(script,*args,env=None):
 subprocess.run([sys.executable,str(ROOT/'scripts'/script),*map(str,args)],cwd=ROOT,env=env,check=True)
def evaluate(t,method,seed=42):
 scope=t['scope'];folder=BASE/scope/'shards'/f"{t['shard']:04d}";assert file_hash(folder/'config.json')==t['config_sha256']
 env=dict(os.environ,SIX_SCOPE=scope);env.pop('SIX_SOURCE_IDS_JSON',None)
 label=method if seed==42 else f'{method}-seed{seed}'
 if method=='lift' and scope=='edits':
  ids=sorted(s['source_id'] for s in rows(folder/'sources.jsonl') if not s['source_id'].endswith('--r2-repeat'))
  env['SIX_SOURCE_IDS_JSON']=json.dumps(ids);label+='-partial-'+digest(ids)[:12]
 status=REP/scope/f"{label}-{t['shard']:04d}.json"
 finished=False
 if status.exists():
  r=json.loads(status.read_text());finished=r['status'] in ['ok','completed_with_failures']
 if not finished:call('run_priority_v2_remaining_shard.py','--method',method,'--shard',t['shard'],'--seed',seed,env=env)
 r=json.loads(status.read_text());score=ROOT/'results/priority_v2_remaining'/scope/r['run_id']/'scores.jsonl'
 if not score.exists():call('analyze_priority_v2_remaining_shard.py','--method',method,'--shard',t['shard'],'--seed',seed,env=env)
 assert score.exists();return {'scope':scope,'shard':t['shard'],'seed':seed,'run_id':r['run_id'],'status':r['status']}
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['seal','teacher_prepare','train','eval','ready','archive']);p.add_argument('--method',default='ga');p.add_argument('--shard',type=int,default=int(os.environ.get('SLURM_ARRAY_TASK_ID','0')));a=p.parse_args()
 if a.mode=='seal':
  call('seal_priority_v2_remaining.py');call('validate_priority_v2_remaining.py');call('archive_priority_v2_remaining.py');return
 if a.mode=='teacher_prepare':call('prepare_priority_v2_remaining_lift_requests.py');return
 if a.mode=='archive':call('archive_priority_v2_remaining.py');return
 tasks=[t for t in rows(BASE/'tasks.jsonl') if t['worker']==a.shard]
 sources=rows(BASE/'sources.jsonl');indices={s['source_id']:i for i,s in enumerate(sources)}
 seeds=[int(x) for x in os.environ.get('PRIORITY_SEEDS','42:43:44').split(':')]
 report={'seeds':seeds,'mode':a.mode,'method':a.method,'worker':a.shard,'job_id':os.environ.get('SLURM_JOB_ID'),'status':'running','completed':[],'deferred':[]}
 path=REP/'workers'/(f'{a.mode}-{a.method}-seeds'+ '-'.join(map(str,seeds))+f'-{a.shard:02d}.json');write_json(path,report)
 try:
  # Publish seed42 results before additional seed replication.
  work=[(t,seed) for seed in seeds for t in tasks if seed in (t['lift_seeds'] if a.method=='lift' else [42])]
  for t,seed in work:
   ss=rows(BASE/t['scope']/'shards'/f"{t['shard']:04d}"/'sources.jsonl');ss=[s for s in ss if not s['source_id'].endswith('--r2-repeat')]
   if a.mode=='ready':
    if t['scope']!='granularity' or seed!=42:continue
    if not all((ROOT/'artifacts/priority_v2_remaining/lift_handles/seed42'/f"{s['source_id']}.json").exists() for s in ss):
     report['deferred'].append({'shard':t['shard'],'reason':'new adapter needs official teacher and training'});continue
   if a.mode=='train':
    for s in ss:call('train_priority_v2_remaining_lift_source.py','--source-index',indices[s['source_id']],'--seed',seed)
   # ready worker owns already available granularity reads; train/eval jobs wait for it.
   report['completed'].append(evaluate(t,a.method,seed));write_json(path,report)
  report['status']='ok';write_json(path,report)
 except Exception as e:
  report.update(status='failed',exception=repr(e));write_json(path,report);raise
if __name__=='__main__':main()
