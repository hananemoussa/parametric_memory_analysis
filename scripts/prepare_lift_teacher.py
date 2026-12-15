import argparse,json,os,traceback
from pathlib import Path
from huggingface_hub import snapshot_download
from memory_study.core import file_hash,write_json
p=argparse.ArgumentParser();p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve();lock=json.loads((root/'configs/artifacts.lock.json').read_text());spec=lock['models']['lift_teacher'];report={'status':'downloading','model':spec,'slurm_job_id':os.environ.get('SLURM_JOB_ID')};write_json(root/'reports/lift_teacher_preparation.json',report)
try:
 path=Path(snapshot_download(**spec,allow_patterns=['*.json','*.safetensors','*.model','merges.txt','vocab.json'],max_workers=4));report['local_path']=str(path);report['files']=[]
 for f in sorted(path.rglob('*')):
  if f.is_file():report['files'].append({'file':str(f.relative_to(path)),'bytes':f.stat().st_size,'sha256':file_hash(f)})
 report['status']='downloaded_and_hashed';report['total_bytes']=sum(f['bytes'] for f in report['files']);write_json(root/'reports/lift_teacher_preparation.json',report)
except Exception as e:
 report.update(status='writer_error',exception=str(e),traceback=traceback.format_exc());write_json(root/'reports/lift_teacher_preparation.json',report);raise
