"""One registered failed/missing shard; preserve successful completed reports."""
import argparse,json,subprocess,os
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--index',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];entry=json.loads(Path(a.manifest).read_text())['tasks'][a.index];scope=entry['scope'];method=entry['method'];shard=entry['shard']
folder=root/'reports/analysis_round1'/('' if scope=='primary' else scope);status=folder/f'{method}-{shard:03d}.json'
if status.exists():
 r=json.loads(status.read_text())
 if r['status']=='ok' or (r['status']=='completed_with_failures' and not entry.get('retry_partial',False)):
  print('Already completed; retain',status);raise SystemExit(0)
command=[str(root/f'.venvs/{method}/bin/python'),str(root/'scripts'/entry['runner']),'--method',method,'--shard',str(shard)]
subprocess.run(command,check=True)
subprocess.run([str(root/'.venvs/ga/bin/python'),str(root/'scripts'/entry['analyzer']),'--method',method,'--shard',str(shard)],check=True)
