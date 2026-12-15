"""Queue-limit recovery: unchanged logical shards, bounded32-worker grouping."""
import datetime,json,subprocess
from pathlib import Path
from memory_study.core import write_json,file_hash
root=Path(__file__).resolve().parents[1];ledger=root/'reports/natural_axes/pipeline.json';state=json.loads(ledger.read_text())
def submit(name,script,args=(),flags=()):
 if name in state['jobs']:return state['jobs'][name]['job_id']
 cmd=['sbatch','--parsable',*flags,str(root/'slurm'/script),*args];r=subprocess.run(cmd,text=True,capture_output=True)
 if r.returncode:
  state['submission_error']={'name':name,'stderr':r.stderr,'command':cmd};write_json(ledger,state);raise RuntimeError(r.stderr)
 jid=r.stdout.strip().split(';')[0];state['jobs'][name]={'job_id':jid,'command':cmd};write_json(ledger,state);print(name,jid,flush=True);return jid
base={}
for method in ['ga','d2l']:
 base[method]=state['jobs'][method+'_documents']['job_id'];old=state['jobs'][method+'_variants']['job_id']
 submit(method+'_variants_batched','natural_axes_eval_batch.sbatch',[method],['--dependency=afterany:'+old])
prep=state['jobs']['lift_requests']['job_id']
teacher_base=submit('teacher_documents','natural_axes_teacher.sbatch',flags=['--array=16-24%2','--dependency=afterok:'+prep])
teacher=submit('teacher_variants_batched','natural_axes_teacher_batch.sbatch',flags=['--dependency=afterok:'+prep])
original=submit('lift_existing_documents','natural_axes_lift_train_eval.sbatch',flags=['--array=0-15%4','--dependency=afterok:8645386'])
new=submit('lift_new_documents','natural_axes_lift_train_eval.sbatch',flags=['--array=16-24%4','--dependency=aftercorr:'+teacher_base])
submit('lift_variants_batched','natural_axes_lift_train_eval_batch.sbatch',flags=['--dependency=aftercorr:'+teacher])
base['lift']=original+':'+new
for method in ['ga','d2l','lift']:
 dev=submit(method+'_composition_dev','natural_composition.sbatch',[method,'dev'],['--array=0-7%2','--dependency=afterok:'+base[method]])
 selected=submit(method+'_composition_select','natural_composition_select.sbatch',[method],['--dependency=afterok:'+dev])
 submit(method+'_composition_test','natural_composition.sbatch',[method,'test'],['--array=0-63%4','--dependency=afterok:'+selected])
 if method!='lift':submit(method+'_maintenance','natural_maintenance.sbatch',[method],['--dependency=afterok:'+base[method]])
for phase in ['ga_documents','d2l_documents','ga_variants_batched','d2l_variants_batched','ga_composition_test','d2l_composition_test','lift_composition_test','lift_variants_batched']:
 submit('summary_'+phase,'natural_replacement_summary.sbatch',flags=['--dependency=afterany:'+state['jobs'][phase]['job_id']])
state.pop('submission_error',None);state['submission_complete']=True;state['batching']='Logical shards25..264 grouped into32 workers; original pending array elements canceled, running elements allowed to finish before the grouped jobs';write_json(ledger,state)
write_json(root/'configs/natural_axes.batch.lock.json',{'files':{str(p.relative_to(root)):file_hash(p) for p in [Path(__file__),root/'reports/natural_axes/rebatch.json',*sorted((root/'slurm').glob('natural_axes_*_batch.sbatch'))]},'scientific_code_lock':file_hash(root/'configs/natural_axes.code.lock.json'),'scientific_changes':None},immutable=True)
