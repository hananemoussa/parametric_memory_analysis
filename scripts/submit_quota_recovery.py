"""One bounded recovery pass after shared ESS quota interruption; preserve completed cells."""
import json,datetime,subprocess,shutil,math
from pathlib import Path
root=Path(__file__).resolve().parents[1];stamp='quota_recovery_nov14';ledger=root/'reports'/f'{stamp}.json'
assert not ledger.exists(),'Do not duplicate this recovery pass'
assert not any(s=='RUNNING' for s in subprocess.check_output(['squeue','-u','hananemoussa','-h','-o','%T'],text=True).splitlines())
r={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cause':'ESS disk quota exceeded; all scientific jobs stopped. Invalid persistent JSON scan found0 corrupted records.','jobs':{},'tasks':{},'completed_results_preserved':True}
def save():ledger.write_text(json.dumps(r,indent=2)+'\n')
def submit(key,script,args=(),array=None,dep=None,extra=()):
 cmd=['sbatch','--parsable',*extra]
 if array:cmd+=['--array='+array]
 if dep:cmd+=['--dependency=afterok:'+':'.join(map(str,dep))]
 cmd +=[script,*args];jid=int(subprocess.check_output(cmd,text=True).strip().split(';')[0]);r['jobs'][key]=jid;save();print(key,jid,flush=True);return jid
ok=lambda p:p.exists() and json.loads(p.read_text()).get('status') in ['ok','completed_with_failures']
folder=root/'reports/analysis_round1'
def missing(scope,method,n):return [i for i in range(n) if not ok(folder/scope/f'{method}-{i:03d}.json')]
def arr(ids,cap=3):return ','.join(map(str,ids))+f'%{cap}'
def recover(method,scope,stem,n,dep=None):
 ids=missing(scope,method,n)
 if not ids:return None
 tasks=[{'method':method,'scope':scope,'shard':i,'runner':f'run_{stem}_shard.py','analyzer':f'analyze_{stem}_shard.py'} for i in ids]
 path=root/'configs'/f'{stamp}_{method}_{scope}.json';assert not path.exists();path.write_text(json.dumps({'tasks':tasks},indent=2)+'\n');r['tasks'][method+'_'+scope]=ids
 for i in ids:
  p=folder/scope/f'{method}-{i:03d}.json'
  if p.exists():
   dest=folder/'incidents'/stamp/scope/p.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
 return submit(method+'_'+scope,'slurm/shard_recovery_batch.sbatch',(method,str(path)),f'0-{math.ceil(len(ids)/4)-1}%3',dep,('--job-name=pma-resume-'+method+'-'+scope,))
ga=recover('ga','variants','variant',32);d2l=recover('d2l','variants','variant',32)
recover('ga','preservation','preservation',32)
recover('d2l','preservation','preservation',32)
# Native teacher failures are sealed; only unfinished infrastructure-interrupted streams resume.
todo=missing('variants','teacher',32)
teacher=submit('variant_teacher','slurm/variant_teacher.sbatch',array=arr(todo,2)) if todo else None
incomplete=missing('variants','lift',32);ready=[i for i in incomplete if i not in todo];waiting=[i for i in incomplete if i in todo]
lift=[]
for label,ids,dep in [('ready',ready,None),('waiting',waiting,[teacher] if teacher else None)]:
 if ids:lift.append(submit('variant_lift_'+label,'slurm/variant_lift_train_eval.sbatch',array=arr(ids,6),dep=dep))
recover('lift','preservation','preservation',32,lift or None)
ids=missing('benchmarks','lift',36)
if ids:submit('benchmark_lift','slurm/benchmark_lift_train_eval.sbatch',array=arr(ids,2))
workers=[i for i in range(5) if any(j<40 and not ok(folder/'controlled_babilong'/f'lift-{j:03d}.json') for j in range(i*8,(i+1)*8))]
if workers:submit('controlled_lift','slurm/controlled_babilong_lift_train_eval.sbatch',array=arr(workers,3))
ids=[i for i in range(32) if any(not ok(folder/'seeds'/f'seed{seed}'/f'lift-{i:03d}.json') for seed in [43,44])]
if ids:submit('seed_lift','slurm/seed_train_eval.sbatch',array=arr(ids,4),dep=[teacher] if teacher else None)
for m,dep in [('ga',[ga] if ga else []),('d2l',[d2l] if d2l else []),('lift',lift)]:
 ids=[i for i in range(8) if not ok(folder/'composition/dev'/m/f'{i:03d}.json')]
 selection=folder/'composition'/f'selection-{m}.json'
 if ids:
  dev=submit('composition_dev_'+m,'slurm/composition_eval.sbatch',(m,'dev'),arr(ids,2));select=submit('composition_select_'+m,'slurm/composition_select.sbatch',(m,),dep=[dev]);dep=dep+[select]
 elif not selection.exists():
  select=submit('composition_select_'+m,'slurm/composition_select.sbatch',(m,));dep=dep+[select]
 submit('composition_test_'+m,'slurm/composition_test_batch.sbatch',(m,),'0-15%2',dep or None)
 if m!='lift':submit('native_maintenance_'+m,'slurm/native_maintenance.sbatch',(m,),'0-7%2',[ga if m=='ga' else d2l] if (ga if m=='ga' else d2l) else None)
submit('cost_d2l','slurm/read_cost.sbatch',('d2l',),extra=('--partition=preemptible-quad','--time=02:00:00'))
p=root/'reports/analysis_round1_pipeline.json';d=json.loads(p.read_text());d[stamp]=r;d['updated_utc']=r['created_utc'];p.write_text(json.dumps(d,indent=2)+'\n')
