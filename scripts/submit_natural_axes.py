"""Bounded replacement pipeline; record each successful Slurm submission immediately."""
import datetime,json,subprocess
from pathlib import Path
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];out=root/'reports/natural_axes';out.mkdir(exist_ok=True);ledger=out/'pipeline.json'
state=json.loads(ledger.read_text()) if ledger.exists() else dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Released FictionalQA contexts; controlled natural-text scaling/sensitivity, official merger comparisons and native maintenance',jobs={},resubmission_policy='No automatic retries',partition='preemptible-quad')
assert json.loads((root/'reports/natural_replacement_validation.json').read_text())['status']=='ok'
selection=json.loads((root/'manifests/natural_axes/selection.json').read_text());assert selection['shards']==265 and selection['contexts']==1060
paths=list((root/'scripts').glob('*natural_axes*.py'))+list((root/'scripts').glob('*natural_composition*.py'))+[root/'scripts/run_natural_maintenance.py',root/'scripts/prepare_natural_axes.py']+list((root/'slurm').glob('natural_axes*.sbatch'))+list((root/'slurm').glob('natural_composition*.sbatch'))+[root/'slurm/natural_maintenance.sbatch']
write_json(root/'configs/natural_axes.code.lock.json',{'files':{str(p.relative_to(root)):file_hash(p) for p in sorted(set(paths))},'source_manifest_sha256':file_hash(root/'manifests/natural_axes/sources.jsonl'),'evaluation_manifest_sha256':file_hash(root/'manifests/natural_axes/evaluation.jsonl'),'validation_sha256':file_hash(root/'reports/natural_replacement_validation.json'),'dataset_lock_sha256':file_hash(root/'configs/released_fact_evals.datasets.lock.json')},immutable=True)
def submit(name,script,args=(),flags=()):
 if name in state['jobs']:return state['jobs'][name]['job_id']
 cmd=['sbatch','--parsable',*flags,str(root/'slurm'/script),*args];result=subprocess.run(cmd,text=True,capture_output=True)
 if result.returncode:
  state['submission_error']={'name':name,'command':cmd,'stderr':result.stderr};write_json(ledger,state);raise RuntimeError(result.stderr)
 jid=result.stdout.strip().split(';')[0];state['jobs'][name]={'job_id':jid,'command':cmd};write_json(ledger,state);print(name,jid,flush=True);return jid
base={}
for method in ['ga','d2l']:
 base[method]=submit(method+'_documents','natural_axes_eval.sbatch',[method],['--array=0-24%4'])
 submit(method+'_variants','natural_axes_eval.sbatch',[method],['--array=25-264%4'])
prep=submit('lift_requests','natural_axes_lift_prepare.sbatch')
teacher=submit('teacher','natural_axes_teacher.sbatch',flags=['--dependency=afterok:'+prep])
# First64 unchanged documents reuse the separately submitted released-benchmark LIFT writes.
original=submit('lift_existing_documents','natural_axes_lift_train_eval.sbatch',flags=['--array=0-15%4','--dependency=afterok:8645386'])
new=submit('lift_new_documents','natural_axes_lift_train_eval.sbatch',flags=['--array=16-24%4','--dependency=aftercorr:'+teacher])
submit('lift_variants','natural_axes_lift_train_eval.sbatch',flags=['--array=25-264%6','--dependency=aftercorr:'+teacher])
base['lift']=original+':'+new
for method in ['ga','d2l','lift']:
 dev=submit(method+'_composition_dev','natural_composition.sbatch',[method,'dev'],['--array=0-7%2','--dependency=afterok:'+base[method]])
 selected=submit(method+'_composition_select','natural_composition_select.sbatch',[method],['--dependency=afterok:'+dev])
 submit(method+'_composition_test','natural_composition.sbatch',[method,'test'],['--array=0-63%4','--dependency=afterok:'+selected])
 if method!='lift':submit(method+'_maintenance','natural_maintenance.sbatch',[method],['--dependency=afterok:'+base[method]])
for phase in ['ga_documents','d2l_documents','ga_variants','d2l_variants','ga_composition_test','d2l_composition_test','lift_composition_test','lift_variants']:
 submit('summary_'+phase,'natural_replacement_summary.sbatch',flags=['--dependency=afterany:'+state['jobs'][phase]['job_id']])
state.pop('submission_error',None);state['submission_complete']=True;write_json(ledger,state)
