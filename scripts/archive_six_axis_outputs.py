"""Persist completed worker outputs as one ESS archive instead of thousands of files."""
import os,json,tarfile,hashlib,argparse
from pathlib import Path
from six_axis_common import ROOT,BASE
p=argparse.ArgumentParser();p.add_argument('--mode',required=True);p.add_argument('--method',default='ga');a=p.parse_args()
worker=int(os.environ.get('SLURM_ARRAY_TASK_ID','0'));width=int(os.environ.get('SIX_WORKERS','16'));job=os.environ.get('SLURM_JOB_ID','manual')
items=[]
def add(path,name):
 path=Path(path)
 if path.exists():items.append((path,name))
if a.mode in ['prepare','seal','teacher_prepare']:
 add(BASE,'manifests/six_axis')
elif a.mode=='assessment':
 scope=os.environ.get('SIX_ASSESSMENT_LABEL','-'.join(os.environ.get('SIX_SCOPES','core').split(':')))
 add(ROOT/'reports/six_axis/assessment'/scope,'assessment/'+scope)
else:
 scopes=os.environ.get('SIX_SCOPES','core').split(':') if a.mode in ['eval','eval_existing','ready_eval'] else ['preservation'] if a.mode=='preservation' else ['composition'] if a.mode in ['composition','composition_native_repair','ready_composition'] else []
 for scope in scopes:
  for f in (ROOT/f'reports/six_axis/{scope}').glob('*.json'):
   r=json.loads(f.read_text())
   owned=r.get('slurm_job_id',r.get('job_id'))==job
   if a.mode in ['composition','composition_native_repair','ready_composition']:owned=r.get('method')==a.method and r.get('group',-1)%width==worker
   if a.mode=='ready_composition':
    plan=json.loads(Path(os.environ['SIX_READY_PLAN']).read_text());mine={g['group'] for i,g in enumerate(plan['composition']) if i%width==worker}
    owned=r.get('method')==a.method and r.get('group') in mine
   if not owned:continue
   add(f,'reports/'+scope+'/'+f.name)
   if r.get('run_id'):
    run=r['run_id'];add(ROOT/f'results/six_axis/{scope}'/run,'results/'+scope+'/'+run)
    add(ROOT/'work/six_axis/provenance'/run,'provenance/'+run)
 if a.mode=='cost':
  for f in (ROOT/'reports/six_axis/cost').glob('*/*.json'):
   r=json.loads(f.read_text())
   if r.get('slurm_job_id')==job:add(f,'cost/'+str(f.relative_to(ROOT/'reports/six_axis/cost')))
 if a.mode=='train':
  for f in (ROOT/'reports/six_axis/lift_training/seed42').glob('*.json'):
   r=json.loads(f.read_text())
   if r.get('slurm_job_id')==job:
    add(f,'training/'+f.name);add(ROOT/'artifacts/lift_handles'/f.name,'handles/'+f.name)
target=ROOT/'reports/six_axis/stage_archives';target.mkdir(exist_ok=True)
dest=target/f'{a.mode}-{a.method}-{job}.tar.gz';tmp=dest.with_suffix('.tmp')
if dest.exists():raise SystemExit(0)
with tarfile.open(tmp,'w:gz',compresslevel=1,dereference=True) as z:
 for source,name in items:z.add(source,arcname=name)
# Read every archive member to validate gzip/CRC and ensure no incomplete stream.
members=0;size=0
with tarfile.open(tmp,'r:gz') as z:
 for member in z:
  if member.isfile():
   f=z.extractfile(member);n=0
   for chunk in iter(lambda:f.read(1024*1024),b''):n+=len(chunk)
   assert n==member.size;members+=1;size+=n
tmp.replace(dest)
print('Persistent worker archive:',dest,'files',members,'uncompressed bytes',size,flush=True)
