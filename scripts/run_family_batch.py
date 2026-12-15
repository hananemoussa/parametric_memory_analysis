"""Explicit bounded family batches; completed scientific records are retained."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--index',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];cfg=json.loads(Path(a.manifest).read_text());m=cfg['method']
for i in cfg['families'][a.index*4:(a.index+1)*4]:
 if cfg['scope']=='composition':
  status=root/'reports/analysis_round1/composition/test'/m/f'{i:03d}.json';cmd=[str(root/'.venvs/d2l/bin/python'),'scripts/run_composition_eval.py','--method',m,'--split','test','--family',str(i)]
 else:
  status=root/'reports/analysis_round1/maintenance'/f'{m}-{i:03d}.json';cmd=[str(root/f'.venvs/{m}/bin/python'),'scripts/run_native_maintenance.py','--method',m,'--family',str(i)]
 if status.exists() and json.loads(status.read_text()).get('status') in ['ok','completed_with_failures']:continue
 subprocess.run(cmd,check=True,cwd=root)
