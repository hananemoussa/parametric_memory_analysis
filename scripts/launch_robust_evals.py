"""Bounded, restartable submission. Persist each accepted job before continuing."""
import json,subprocess,datetime,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];path=root/'reports/robust_evals/pipeline.json';path.parent.mkdir(parents=True,exist_ok=True)
ledger=json.loads(path.read_text()) if path.exists() else {'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'jobs':{},'submission_complete':False,'partition':'preemptible-quad','automatic_retries':False}
for name,sha in json.loads((root/'configs/robust_evals.code.lock.json').read_text())['files'].items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,name
assert json.loads((root/'reports/robust_evals/validation.json').read_text())['status']=='ok'
def submit(name,script,*args,dependency=None,array=None):
 if name in ledger['jobs']:return ledger['jobs'][name]['job_id']
 cmd=['sbatch','--parsable']
 if dependency:cmd+=['--dependency='+dependency]
 if array:cmd+=['--array='+array]
 cmd+=[str(root/'slurm'/script),*args]
 result=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
 if result.returncode:raise RuntimeError(name+': '+result.stderr)
 job=result.stdout.strip().split(';')[0];assert job.isdigit(),result.stdout
 ledger['jobs'][name]={'job_id':job,'command':cmd};path.write_text(json.dumps(ledger,indent=2,sort_keys=True)+'\n');print(name,job,flush=True);return job
prep=submit('robust_teacher_requests','robust_lift_prepare.sbatch')
load=submit('load_recall_preparation','natural_load_recall_prepare.sbatch')
for method in ['ga','d2l']:submit(method+'_robust','robust_eval.sbatch',method)
teacher=submit('musique_teacher','robust_teacher.sbatch',dependency='afterok:'+prep)
submit('musique_lift','robust_lift_train_eval.sbatch',dependency='aftercorr:'+teacher)
submit('prompt_lift_seed42','robust_lift_train_eval.sbatch',array='0-7%4',dependency='afterok:8645386')
for seed in [43,44]:submit('prompt_lift_seed'+str(seed),'robust_lift_train_eval.sbatch',str(seed),array='0-7%2',dependency='afterok:8645386:'+prep)
for method,upstream in [('ga','8646487'),('d2l','8646488'),('lift','8646493')]:submit(method+'_load_recall','natural_load_recall.sbatch',method,dependency='aftercorr:'+load+',afterok:'+upstream)
ledger['submission_complete']=True;path.write_text(json.dumps(ledger,indent=2,sort_keys=True)+'\n')
