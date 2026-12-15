"""Persist compact replacement results while bulk caches remain on scratch."""
import json,os,tarfile,time
from pathlib import Path
from memory_study.core import file_hash,write_json
ROOT=Path(__file__).resolve().parents[1]
name=os.environ.get('SLURM_JOB_ID','manual');dest=ROOT/'artifacts/priority_v2_remaining/archives'/f'{name}.tar.gz';dest.parent.mkdir(parents=True,exist_ok=True)
with tarfile.open(dest.with_suffix('.tmp'),'w:gz') as z:
 for parent in ['results/priority_v2_remaining','manifests/priority_v2_remaining','reports/priority_v2_remaining']:
  for p in (ROOT/parent).rglob('*'):
   if not p.is_file() or p.is_symlink() or 'predictions' in p.parts:continue
   if p.suffix not in ['.json','.jsonl','.txt']:continue
   z.add(p,arcname=str(p.relative_to(ROOT)),recursive=False)
dest.with_suffix('.tmp').replace(dest)
write_json(ROOT/'reports/priority_v2_remaining/archives'/f'{name}.json',{'archive':str(dest),'sha256':file_hash(dest),'bytes':dest.stat().st_size,'time':time.time()})
print(dest)
