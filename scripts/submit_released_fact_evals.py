"""Bounded, resumable submission ledger; never silently resubmit an existing job."""
import datetime,json,subprocess
from pathlib import Path
from memory_study.core import write_json,file_hash
root=Path(__file__).resolve().parents[1];path=root/'reports/released_fact_evals/pipeline.json'
ledger=json.loads(path.read_text()) if path.exists() else {'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'jobs':{},'scope':'128 unchanged released contexts; 579 questions; 4495 reads per method','concurrency':{'ga':4,'d2l':4,'teacher':2,'lift':6},'partition_gpu':'preemptible-quad','resubmission_policy':'No automatic resubmission loop'}
assert json.loads((root/'reports/released_fact_evals/prelaunch_validation.json').read_text())['status']=='passed'
for f,h in json.loads((root/'configs/released_fact_evals.code.lock.json').read_text())['files'].items():assert file_hash(root/f)==h, f

def submit(name,script,extra=(),args=()):
 if name in ledger['jobs']:return ledger['jobs'][name]['job_id']
 command=['sbatch','--parsable',*extra,str(root/'slurm'/script),*args]
 result=subprocess.check_output(command,text=True,cwd=root).strip();job=result.split(';')[0];assert job.isdigit(),result
 ledger['jobs'][name]={'job_id':job,'command':command,'submitted_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};write_json(path,ledger);print(name,job,flush=True);return job
prep=submit('lift_requests','released_fact_lift_prepare.sbatch')
ga=submit('ga','released_fact_eval.sbatch',args=['ga'])
d2l=submit('d2l','released_fact_eval.sbatch',args=['d2l'])
teacher=submit('teacher','released_fact_teacher.sbatch',extra=[f'--dependency=afterok:{prep}'])
lift=submit('lift','released_fact_lift_train_eval.sbatch',extra=[f'--dependency=aftercorr:{teacher}'])
submit('summary','released_fact_summary.sbatch',extra=[f'--dependency=afterany:{ga}:{d2l}:{lift}'])
