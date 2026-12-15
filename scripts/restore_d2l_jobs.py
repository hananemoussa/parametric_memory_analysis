"""One bounded repair of dependencies cancelled by the malformed development gate."""
import json,subprocess,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1];p=root/'reports/analysis_round1_pipeline.json';r=json.loads(p.read_text())
def submit(key,script,*extra,dependency=None,method='d2l'):
 old=r['jobs'].get(key)
 if old is not None:r['superseded_jobs'].append({'job':old,'pipeline_key':key,'reason':'Restored after D2L validation-script JSON serialization error; scientific settings/source manifests unchanged.'})
 args=['sbatch','--parsable','--partition=preemptible-quad','--job-name=pma-'+key.replace('_','-')]
 if dependency:args.append('--dependency='+dependency)
 args.extend(extra);args.append(script)
 if method:args.append(method)
 j=int(subprocess.check_output(args,text=True));r['jobs'][key]=j;r['updated_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();p.write_text(json.dumps(r,indent=2)+'\n');print(key,j,flush=True);return j
r['superseded_jobs'].append({'job':r['jobs']['d2l_execution_gate'],'reason':'JSON settings argument fixed in validation script; previous failure retained.'});r['jobs']['d2l_execution_gate']=8572687;r['jobs']['native_lift_check']=8572688;p.write_text(json.dumps(r,indent=2)+'\n')
primary=submit('primary_d2l','slurm/round_eval.sbatch',dependency='afterok:8572687')
variant=submit('variant_d2l','slurm/variant_eval.sbatch',dependency='afterok:8572687')
submit('benchmark_d2l','slurm/benchmark_eval.sbatch',dependency='afterok:8572687')
dev=submit('composition_dev_d2l','slurm/composition_dev_eval.sbatch',dependency='afterok:8572687')
submit('partition_d2l','slurm/partition_eval.sbatch',dependency='afterok:8572687')
inc=submit('incremental_d2l','slurm/incremental_eval.sbatch',dependency='afterok:8572687')
submit('cost_d2l','slurm/read_cost.sbatch',dependency='afterok:8572687')
submit('read_extensions_d2l','slurm/read_extensions_eval.sbatch',dependency=f'aftercorr:{primary}')
submit('preservation_d2l','slurm/preservation_eval.sbatch',dependency=f'afterok:{primary},aftercorr:{variant}')
sweep=submit('composition_dev_sweep_d2l','slurm/composition_eval.sbatch','--array=0-7%2',dependency=f'aftercorr:{dev}',method=None)
# Submission script also requires split; update the pending job by replacing this one with exact args.
subprocess.run(['scancel',str(sweep)],check=True)
j=int(subprocess.check_output(['sbatch','--parsable','--array=0-7%2',f'--dependency=aftercorr:{dev}','--job-name=pma-merger-select-dev-d2l','slurm/composition_eval.sbatch','d2l','dev'],text=True));r['jobs']['composition_dev_sweep_d2l']=j;r['superseded_jobs'].append({'job':sweep,'reason':'Replaced immediately while pending to include method and split CLI arguments'});p.write_text(json.dumps(r,indent=2)+'\n')
choice=submit('composition_selection_d2l','slurm/composition_select.sbatch',dependency=f'afterok:{j}')
submit('composition_test_d2l','slurm/composition_test_batch.sbatch','--array=0-15%2',dependency=f'afterok:{choice}:{variant}')
submit('native_maintenance_d2l','slurm/native_maintenance.sbatch',dependency=f'afterok:{variant}:{inc}')
# GA primary already fully complete; old preservation dependency was cancelled during earlier interruptions.
submit('preservation_ga','slurm/preservation_eval.sbatch',dependency='aftercorr:8568605',method='ga')
