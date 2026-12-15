"""Bounded infrastructure retry; preserve original OOM rows and reuse all valid reads."""
import argparse,json,os,shutil,subprocess,zipfile,hashlib
from pathlib import Path
from memory_study.core import file_hash,write_json
p=argparse.ArgumentParser();p.add_argument('--shard',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];status=root/'reports/analysis_round1/controlled_babilong'/f'lift-{a.shard:03d}.json'
if status.exists():
 d=json.loads(status.read_text());out=root/'results/analysis_round1'/d['run_id'];bad=[]
 for f in (out/'predictions').glob('*.json'):
  row=json.loads(f.read_text())
  if row.get('resource_status')=='oom':bad.append(f)
 if bad:
  folder=root/'reports/analysis_round1/incidents/controlled_lift_40gb';folder.mkdir(parents=True,exist_ok=True);archive=folder/f'{d["run_id"]}-{os.environ.get("SLURM_JOB_ID","manual")}.zip';hashes={str(f.relative_to(root)):file_hash(f) for f in bad};original=[status,*[out/n for n in ['predictions.jsonl','scores.jsonl','analysis.json'] if (out/n).exists()]]
  with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
   for f in bad+original:z.write(f,str(f.relative_to(root)))
  with zipfile.ZipFile(archive) as z:
   assert z.testzip() is None
   for name,h in hashes.items():assert hashlib.sha256(z.read(name)).hexdigest()==h
  write_json(folder/(archive.stem+'.json'),{'run_id':d['run_id'],'shard':a.shard,'retry_kind':'40GB infrastructure OOM to80GB; same source/memory/prompt/recipe','original_job':d.get('slurm_job_id'),'original_hardware':d.get('hardware'),'cached_successful_rows_keep_original_timings':True,'oom_rows':hashes,'archive_sha256':file_hash(archive),'retry_job':os.environ.get('SLURM_JOB_ID')},immutable=True)
  for f in bad:f.unlink()
  d.update(status='infrastructure_retry_pending',retry_archive=str(archive));write_json(status,d)
subprocess.run([str(root/'.venvs/lift/bin/python'),'scripts/run_controlled_babilong_shard.py','--method','lift','--shard',str(a.shard)],cwd=root,check=True)
subprocess.run([str(root/'.venvs/ga/bin/python'),'scripts/analyze_controlled_babilong_shard.py','--method','lift','--shard',str(a.shard)],cwd=root,check=True)
