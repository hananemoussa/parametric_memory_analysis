"""Submit once; record every dependency. No automatic resubmission loop."""
import json,subprocess,datetime
from pathlib import Path
from memory_study.core import write_json,file_hash
ROOT=Path(__file__).resolve().parents[1];path=ROOT/'reports/priority_v2_remaining/pipeline.json';pipeline=json.loads(path.read_text());jobs=pipeline['jobs']
def submit(name,script,args=(),dependency=None,array=None,env=None):
 if name in jobs:return jobs[name]['job_id']
 cmd=['sbatch','--parsable','--job-name=pma-r2rest-'+name]
 if dependency:cmd+=['--dependency='+dependency]
 if array:cmd+=['--array='+array]
 if env:cmd+=['--export=ALL,'+','.join(k+'='+v for k,v in env.items())]
 cmd+=[script,*args];r=subprocess.check_output(cmd,cwd=ROOT,text=True).strip();job=r.split(';')[0];assert job.isdigit(),r
 jobs[name]=dict(job_id=job,command=cmd,dependency=dependency,submitted_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());write_json(path,pipeline);print(name,job,flush=True);return job
annotation=None
seal=submit('seal','slurm/priority_v2_remaining_prepare.sbatch',['seal'],dependency="afterany:"+pipeline["annotation_job_id"])
ga=submit('ga','slurm/priority_v2_remaining_worker.sbatch',['eval','ga'],dependency='afterok:'+seal,array='0-15%2',env={'PRIORITY_SEEDS':'42'})
d2l=submit('d2l','slurm/priority_v2_remaining_worker.sbatch',['eval','d2l'],dependency='afterok:'+seal,array='0-15%2',env={'PRIORITY_SEEDS':'42'})
ready=submit('lift-ready','slurm/priority_v2_remaining_worker.sbatch',['ready','lift'],dependency='afterok:'+seal,array='0-15%2',env={'PRIORITY_SEEDS':'42'})
prep=submit('teacher-prepare','slurm/priority_v2_remaining_prepare.sbatch',['teacher_prepare'],dependency='afterok:'+seal)
teacher=submit('teacher','slurm/six_axis_server.sbatch',dependency='afterok:'+prep,array='0-15%1',env={'SIX_PROGRAM':'scripts/generate_priority_v2_remaining_lift_qa.py'})
primary=submit('lift-primary','slurm/priority_v2_remaining_worker.sbatch',['train','lift'],dependency='aftercorr:'+teacher+':'+ready,array='0-15%4',env={'PRIORITY_SEEDS':'42'})
rep=submit('lift-replicates','slurm/priority_v2_remaining_worker.sbatch',['train','lift'],dependency='aftercorr:'+primary,array='0-15%2',env={'PRIORITY_SEEDS':'43:44'})
grade=submit('grade-ga-d2l','slurm/six_axis_server.sbatch',dependency='afterok:'+ga+':'+d2l,array='0-0%1',env={'SIX_PROGRAM':'scripts/assess_priority_v2_remaining_batch.py','PRIORITY_METHODS':'ga:d2l'})
gr=submit('grade-lift-ready','slurm/six_axis_server.sbatch',dependency='afterok:'+ready,array='0-0%1',env={'SIX_PROGRAM':'scripts/assess_priority_v2_remaining.py','PRIORITY_METHOD':'lift','PRIORITY_SCOPE':'granularity','PRIORITY_GRADE_SEEDS':'42'})
gp=submit('grade-lift-primary','slurm/six_axis_server.sbatch',dependency='afterok:'+primary,array='0-0%1',env={'SIX_PROGRAM':'scripts/assess_priority_v2_remaining.py','PRIORITY_METHOD':'lift','PRIORITY_GRADE_SEEDS':'42'})
gf=submit('grade-lift-all','slurm/six_axis_server.sbatch',dependency='afterok:'+rep+':'+gp+':'+gr,array='0-0%1',env={'SIX_PROGRAM':'scripts/assess_priority_v2_remaining.py','PRIORITY_METHOD':'lift'})
submit('archive','slurm/priority_v2_remaining_prepare.sbatch',['archive'],dependency='afterany:'+gf+':'+grade)
pipeline['status']='submitted';pipeline['script_sha256']={str(p.relative_to(ROOT)):file_hash(p) for p in list((ROOT/'scripts').glob('*priority_v2_remaining*.py'))+list((ROOT/'slurm').glob('priority_v2_remaining*.sbatch'))};write_json(path,pipeline)
