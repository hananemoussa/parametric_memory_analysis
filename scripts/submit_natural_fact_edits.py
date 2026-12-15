"""Submit original evaluations first, with explicit dependencies for edited contexts."""
import datetime,json,subprocess
from pathlib import Path
from memory_study.core import write_json,file_hash
root=Path(__file__).resolve().parents[1];path=root/'reports/natural_fact_edits/pipeline.json'
ledger=json.loads(path.read_text()) if path.exists() else dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs={},scope='64 released BioCite contexts x original/1/2/3 changed facts; 384 fixed questions per version; GA,D2L,LIFT; extra LIFT seeds43/44 on eight prespecified contexts.',concurrency={'ga_per_array':4,'d2l_per_array':4,'teacher':2,'lift_per_array':6,'seed_repeats_per_array':2},resubmission_policy='No unbounded automatic retries',baseline_first='Edited GA/D2L/LIFT read jobs depend on successful completion of the corresponding original-context evaluation array. Scientific writer failures are retained in completed-with-failures outputs, not excluded.')
assert json.loads((root/'reports/natural_fact_edits/prelaunch_validation.json').read_text())['status']=='passed'
for f,h in json.loads((root/'configs/natural_fact_edits.code.lock.json').read_text())['files'].items():assert file_hash(root/f)==h,f

def submit(name,script,options=(),args=()):
 if name in ledger['jobs']:return ledger['jobs'][name]['job_id']
 cmd=['sbatch','--parsable',*options,str(root/'slurm'/script),*args];job=subprocess.check_output(cmd,text=True,cwd=root).strip().split(';')[0];assert job.isdigit()
 ledger['jobs'][name]={'job_id':job,'command':cmd,'submitted_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};write_json(path,ledger);print(name,job,flush=True);return job
prep=submit('lift_requests','natural_fact_edit_lift_prepare.sbatch')
bases={};edits={}
for method in ['ga','d2l']:
 bases[method]=submit(method+'_original','natural_fact_edit_eval.sbatch',['--array=0-7%4'],[method])
 edits[method]=submit(method+'_edits','natural_fact_edit_eval.sbatch',['--array=8-31%4',f'--dependency=afterok:{bases[method]}'],[method])
teacher=submit('teacher','natural_fact_edit_teacher.sbatch',[f'--dependency=afterok:{prep}'])
bases['lift']=submit('lift_original','natural_fact_edit_lift_train_eval.sbatch',['--array=0-7%6',f'--dependency=aftercorr:{teacher}'])
edits['lift']=submit('lift_edits','natural_fact_edit_lift_train_eval.sbatch',['--array=8-31%6',f'--dependency=aftercorr:{teacher},afterok:{bases["lift"]}'])
repeats=[]
for seed in [43,44]:repeats.append(submit(f'lift_seed{seed}','natural_fact_edit_lift_train_eval.sbatch',['--array=0,8,16,24%2',f'--dependency=aftercorr:{teacher},afterok:{bases["lift"]}'],[str(seed)]))
submit('primary_summary','natural_fact_edit_summary.sbatch',['--dependency=afterany:'+':'.join(edits.values())])
submit('seed_summary','natural_fact_edit_summary.sbatch',['--dependency=afterany:'+':'.join(list(edits.values())+repeats)])
