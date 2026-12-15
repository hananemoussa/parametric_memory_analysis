"""Persistent compressed snapshots of transient per-source training progress."""
import json,hashlib,zipfile,datetime
from pathlib import Path
from memory_study.core import digest,file_hash,write_json

def snapshot_training_progress(root):
 root=Path(root);entries={}
 paths=['lift_training','variants/lift_training','benchmarks/lift_training','composition_dev/lift_training','incremental/lift_training','controlled_babilong/lift_training','seeds/seed43/training','seeds/seed44/training']
 for relative in paths:
  for p in (root/'reports/analysis_round1'/relative).glob('*.json'):entries[str(p.relative_to(root))]=p.read_bytes()
 hashes={k:hashlib.sha256(v).hexdigest() for k,v in entries.items()};key=digest(hashes);destination=root/'artifacts/analysis_round1/progress_archives'/(key+'.zip');destination.parent.mkdir(parents=True,exist_ok=True)
 if not destination.exists():
  tmp=destination.with_suffix('.tmp')
  with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
   for k,v in entries.items():z.writestr(k,v)
   z.writestr('SHA256.json',json.dumps(hashes,sort_keys=True))
  with zipfile.ZipFile(tmp) as z:assert z.testzip() is None
  tmp.replace(destination)
 record={'files':len(entries),'path':str(destination),'sha256':file_hash(destination),'snapshot_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'final_training_records':'Full completed records also persist in artifacts/lift_handles and seed-specific handle directories.'};write_json(root/'reports/analysis_round1/training_progress_archive.json',record);return record
