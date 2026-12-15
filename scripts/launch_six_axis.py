"""Persist each submission; bounded arrays and explicit dependencies, no retry loop."""
import argparse,json,subprocess,datetime
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--prepare-only',action='store_true');a=p.parse_args()
root=Path(__file__).resolve().parents[1];path=root/'reports/six_axis/pipeline.json';path.parent.mkdir(parents=True,exist_ok=True)
d=json.loads(path.read_text()) if path.exists() else dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs={},submission_complete=False,scope='Six axes, no transfer; QASPER/MultiFieldQA/FictionalQA; MuSiQue composition')
def submit(name,script,args=(),dependencies=(),array=None,exports=None,flags=()):
 if name in d['jobs']:return d['jobs'][name]['job_id']
 cmd=['sbatch','--parsable','--job-name=pma-six-'+name[:70],*flags]
 if dependencies:cmd+=['--dependency=afterok:'+':'.join(dependencies)]
 if array:cmd+=['--array='+array]
 if exports:cmd+=['--export=ALL,'+','.join(k+'='+v for k,v in exports.items())]
 cmd+=[str(root/'slurm'/script),*args];r=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
 if r.returncode:raise RuntimeError(name+': '+r.stderr)
 jid=r.stdout.strip().split(';')[0];assert jid.isdigit()
 d['jobs'][name]=dict(job_id=jid,command=cmd);path.write_text(json.dumps(d,indent=2)+'\n');print(name,jid,flush=True);return jid
prep=submit('prepare','six_axis_prepare.sbatch',['prepare'])
if a.prepare_only:raise SystemExit(0)
author=submit('source_review_and_questions','six_axis_server.sbatch',dependencies=[prep],array='0-1%2')
seal=submit('seal_reviewed_derivatives','six_axis_prepare.sbatch',['seal'],dependencies=[author,prep])
submit('lift_existing_adapter_questions','six_axis_worker.sbatch',['eval_existing','lift'],dependencies=[seal],array='0-15%2',exports={'SIX_SCOPES':'derived','SIX_WORKERS':'16'})
teacherprep=submit('native_teacher_requests','six_axis_prepare.sbatch',['teacher_prepare'],dependencies=[seal])
teacher=submit('native_lift_teacher','six_axis_server.sbatch',dependencies=[teacherprep],array='0-31%2',exports={'SIX_PROGRAM':'scripts/generate_six_axis_lift_qa.py'})
train=submit('full_recipe_lift_training','six_axis_worker.sbatch',['train','lift'],array='0-31%8',flags=['--dependency=aftercorr:'+teacher])
core_ready=(root/'reports/six_axis/core_validation.json').exists() and json.loads((root/'reports/six_axis/core_validation.json').read_text())['status']=='ok' and (root/'manifests/six_axis/protocol.json').exists()
core={};main={};derived={};pres={};comp={};cost={}
for method in ['ga','d2l','lift']:
 core[method]=submit(method+'_retention_readout_retrieval','six_axis_worker.sbatch',['eval',method],dependencies=[] if core_ready else [prep],array='0-15%4',exports={'SIX_SCOPES':'core','SIX_WORKERS':'16'})
 # Comma-separated values cannot be embedded in sbatch --export; use mode-specific variable below.
 main[method]=submit(method+'_scaling_and_independent_pieces','six_axis_worker.sbatch',['eval',method],dependencies=[prep] if method!='lift' else [train],array='0-15%4',exports={'SIX_SCOPES':'coldwrite:scaling:pieces','SIX_WORKERS':'16'})
 derived[method]=submit(method+'_granularity_sensitivity_factload','six_axis_worker.sbatch',['eval',method],dependencies=[seal] if method!='lift' else [train],array='0-15%4',exports={'SIX_SCOPES':'derived:factload','SIX_WORKERS':'16'})
 pres[method]=submit(method+'_capability_preservation','six_axis_worker.sbatch',['preservation',method],dependencies=[prep],array='0-7%2',exports={'SIX_WORKERS':'8'})
 comp[method]=submit(method+'_merger_and_cross_lora','six_axis_worker.sbatch',['composition',method],dependencies=[core[method],main[method]],array='0-15%2',exports={'SIX_WORKERS':'16'},flags=['--mem=300G'])
 cost[method]=submit(method+'_repeated_query_cost','six_axis_worker.sbatch',['cost',method],dependencies=[core[method]],array='0-15%2',exports={'SIX_WORKERS':'16'},flags=['--nice=1000'])
submit('generation_assessment_core','six_axis_server.sbatch',dependencies=list(core.values()),array='0-1%1',exports={'SIX_PROGRAM':'scripts/assess_six_axis_generation.py','SIX_SCOPES':'core'})
submit('generation_assessment_interventions','six_axis_server.sbatch',dependencies=list(main.values())+list(derived.values())+list(comp.values()),array='0-1%1',exports={'SIX_PROGRAM':'scripts/assess_six_axis_generation.py','SIX_SCOPES':'coldwrite:scaling:pieces:derived:factload:composition'})
d['submission_complete']=True;path.write_text(json.dumps(d,indent=2)+'\n')
