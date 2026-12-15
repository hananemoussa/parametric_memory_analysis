"""Bounded worker groups; stop on infrastructure failures, never resubmit automatically."""
import argparse,os,json,subprocess
from six_axis_common import *
p=argparse.ArgumentParser();p.add_argument('mode');p.add_argument('--method',default='ga');a=p.parse_args();worker=int(os.environ.get('SLURM_ARRAY_TASK_ID','0'));width=int(os.environ.get('SIX_WORKERS','16'))
def call(script,*args,env=None,method=None):
 subprocess.run([str(ROOT/'.venvs'/(method or a.method)/'bin/python'),str(ROOT/'scripts'/script),*map(str,args)],check=True,cwd=ROOT,env=env)
if a.mode in ['ready_eval','ready_composition']:
 call('run_lift_ready_evals.py','--mode',a.mode)
elif a.mode=='prepare':
 call('prepare_six_axis.py');call('prepare_six_axis_preservation.py');call('check_six_axis.py')
elif a.mode=='seal':
 call('seal_six_axis_derivatives.py');call('check_six_axis.py','--derived')
elif a.mode=='teacher_prepare':call('prepare_six_axis_lift_requests.py',method='lift')
elif a.mode=='train':
 allsources=rows(BASE/'sources.jsonl');lookup={s['source_id']:i for i,s in enumerate(allsources)}
 for i,s in enumerate(rows(BASE/'lift_teacher_sources.jsonl')):
  if i%32==worker:call('train_six_axis_lift_source.py','--source-index',lookup[s['source_id']],method='lift')
elif a.mode=='cost':
 for i,s in enumerate(rows(BASE/'original_sources.jsonl')):
  if i%width!=worker:continue
  call('profile_six_axis_cost.py','--method',a.method,'--source-index',i)
  if a.method=='ga':call('profile_six_axis_cost.py','--method','base','--source-index',i,method='ga')
elif a.mode=='composition':
 for i,g in enumerate(rows(BASE/'composition_groups.jsonl')):
  if i%width==worker:
   if a.method in ['ga','d2l']:call('run_six_axis_native_composition.py','--method',a.method,'--group',i)
   call('run_six_axis_composition.py','--method',a.method,'--group',i,method='d2l')
elif a.mode=='composition_native_repair':
 call('run_six_axis_native_composition.py','--method',a.method,'--group',worker)
 status=json.loads((ROOT/f'reports/six_axis/composition/native-{a.method}-{worker:04d}.json').read_text())
 assert status['status']=='ok',status
elif a.mode=='preservation':
 for i,path in enumerate(sorted((BASE/'preservation/shards').glob('*'))):
  if i%width!=worker:continue
  call('run_six_axis_preservation_shard.py','--method',a.method,'--shard',int(path.name))
  call('analyze_six_axis_preservation_shard.py','--method',a.method,'--shard',int(path.name),method='ga')
elif a.mode in ['eval','eval_existing']:
 scopes=os.environ.get('SIX_SCOPES','core').replace(':',',').split(',');tasks=[(scope,path) for scope in scopes for path in sorted((BASE/scope/'shards').glob('*'))]
 if a.mode=='eval_existing':
  original_ids={s['source_id'] for s in rows(BASE/'original_sources.jsonl')}
  tasks=[(scope,path) for scope,path in tasks if all(s['source_id'] in original_ids for s in rows(path/'sources.jsonl'))]
 for i,(scope,path) in enumerate(tasks):
  if i%width!=worker:continue
  status=ROOT/f'reports/six_axis/{scope}/{a.method}-{int(path.name):04d}.json'
  if a.method=='lift' and status.exists():
   prior=json.loads(status.read_text());score=ROOT/f'results/six_axis/{scope}'/prior['run_id']/'scores.jsonl'
   if prior.get('status') in ['ok','completed_with_failures'] and not prior.get('partial_source_ids') and score.exists():continue
  env=os.environ|{'SIX_SCOPE':scope}
  call('run_six_axis_shard.py','--method',a.method,'--shard',int(path.name),env=env)
  call('analyze_six_axis_shard.py','--method',a.method,'--shard',int(path.name),method='ga',env=env)
else:raise ValueError(a.mode)
