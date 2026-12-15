import argparse,json,traceback,os
from memory_study.cli import load
from memory_study.core import write_json,digest
from memory_study.writers.ga import run_smoke
p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output-root',required=True);a=p.parse_args();cfg,lock,root=load(a.config,a.output_root)
try:print(json.dumps(run_smoke(cfg,lock,root),indent=2))
except Exception as e:
 write_json(root/'reports'/f'ga_job_{os.environ.get("SLURM_JOB_ID","local")}_failure.json',{'status':'oom' if 'out of memory' in str(e).lower() else 'writer_error','config_hash':digest(cfg),'exception':repr(e),'traceback':traceback.format_exc()});raise
