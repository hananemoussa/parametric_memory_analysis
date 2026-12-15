"""Inspect the recorded jobs and current compatibility report without modifying runs."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve()
ledger=root/'reports/slurm_jobs.json'
if ledger.exists():
 jobs=json.loads(ledger.read_text())['jobs'];ids=','.join(str(j['job_id']) for j in jobs)
 subprocess.run(['sacct','-j',ids,'--format=JobID,JobName,State,ExitCode,Elapsed','-P'],check=True)
for name in ['cpu_validation.json','ga_native_compatibility.json','entigraph_mapping.json','entigraph_base_access.json','lift_tokenizer_port.json','ga_long_compatibility.json','format_diagnostic.json','synthetic_dev_preparation.json','ga_synthetic_pilot.json','d2l_preparation.json','stage1_ga.json','stage1_d2l.json','stage1_lift.json','stage1_d2l_static.json','lift_teacher_preparation.json','lift_teacher_generation.json','lift_training_invariants.json']:
 f=root/'reports'/name
 if f.exists():
  d=json.loads(f.read_text());print(name,json.dumps({k:v for k,v in d.items() if k in ['status','run_id','hardware','checks_passed','source_free_exact_match','articles','unique_text_families','questions_by_split','completed_predictions','planned_predictions','source_families','source_tokens_each','all_native_checks_passed','phase','planned_reads','written_sources','processed_rows','exception']}))
