"""Bounded recovery from registered failed/missing tasks; no successful reruns."""
import json,subprocess,datetime,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1];p=root/'reports/analysis_round1_pipeline.json';r=json.loads(p.read_text());recovery={};timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
stems={'primary':'round','variants':'variant','benchmarks':'benchmark','retrieval':'retrieval','read_extensions':'read_extension','preservation':'preservation','partitions':'partition','incremental':'incremental','controlled_babilong':'controlled_babilong','composition_dev':'composition_dev'}
def submit(key,script,*extra,args=()):
 job=int(subprocess.check_output(['sbatch','--parsable',*extra,script,*args],text=True));r['jobs'][key]=job;p.write_text(json.dumps(r,indent=2)+'\n');print(key,job,flush=True);return job
for method,scopes in [('d2l',list(stems)),('ga',['variants','preservation'])]:
 for scope in scopes:
  folder=root/'reports/analysis_round1'/('' if scope=='primary' else scope);data=root/'manifests/analysis_round1'/('' if scope=='primary' else scope);tasks=[]
  for cfg in sorted((data/'shards').glob('*/config.json')):
   shard=int(cfg.parent.name);status=folder/f'{method}-{shard:03d}.json';state=json.loads(status.read_text()) if status.exists() else {}
   if state.get('status') in ['running','ok']:continue
   retry_partial=method=='ga' and scope=='variants'
   if state.get('status')=='completed_with_failures' and not retry_partial:continue
   if status.exists():
    archive=root/'reports/analysis_round1/incidents/nov14'/scope/status.name;archive.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(status,archive)
   tasks.append({'method':method,'scope':scope,'shard':shard,'runner':f'run_{stems[scope]}_shard.py','analyzer':f'analyze_{stems[scope]}_shard.py','retry_partial':retry_partial})
  if not tasks:continue
  manifest=root/f'configs/recovery_nov14_{method}_{scope}.json';assert not manifest.exists();manifest.write_text(json.dumps({'created_utc':timestamp,'tasks':tasks,'scientific_settings_unchanged':True},indent=2)+'\n')
  gate=r['jobs']['d2l_cache_execution_gate' if method=='d2l' else 'ga_128k_execution_gate'];dep=f'afterok:{gate}'
  if method=='ga' and scope=='preservation':dep+=f":{recovery['ga_variants']}"
  key=f'{method}_{scope}';recovery[key]=submit('nov14_recovery_'+key,'slurm/shard_recovery.sbatch',f'--array=0-{len(tasks)-1}%4',f'--dependency={dep}',f'--job-name=pma-repair-{method}-{scope}',args=(method,str(manifest)))
# Only uncompleted developer merger families need rerunning; their source caches already exist.
missing=[]
for i in range(8):
 f=root/f'reports/analysis_round1/composition/dev/d2l/{i:03d}.json'
 if not f.exists() or json.loads(f.read_text()).get('status')!='ok':missing.append(i)
sweep=submit('composition_dev_sweep_d2l','slurm/composition_eval.sbatch','--array='+','.join(map(str,missing))+'%2',f"--dependency=afterok:{recovery['d2l_composition_dev']}",args=('d2l','dev'))
selection=submit('composition_selection_d2l','slurm/composition_select.sbatch',f'--dependency=afterok:{sweep}',args=('d2l',))
submit('composition_test_d2l','slurm/composition_test_batch.sbatch','--array=0-15%2',f"--dependency=afterok:{selection}:{recovery['d2l_variants']}",args=('d2l',))
submit('native_maintenance_d2l','slurm/native_maintenance.sbatch','--array=0-7%2',f"--dependency=afterok:{recovery['d2l_variants']}:{recovery['d2l_incremental']}",args=('d2l',))
assert (root/'reports/analysis_round1/composition/selection-ga.json').exists()
submit('composition_test_ga','slurm/composition_test_batch.sbatch','--array=0-15%2',f"--dependency=afterok:{recovery['ga_variants']}",args=('ga',))
submit('native_maintenance_ga','slurm/native_maintenance.sbatch','--array=0-7%2',f"--dependency=afterok:{recovery['ga_variants']}",args=('ga',))
r['nov14_recovery']={'created_utc':timestamp,'jobs':recovery,'policy':'Preserve successful results; exact-source-cache reuse; restore failed/missing tasks after explicit GPU gates'};p.write_text(json.dumps(r,indent=2)+'\n')
