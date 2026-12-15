"""Preserve completed dev caches in verified ESS archives, expose scratch copies by symlink."""
import json,shutil,zipfile
from pathlib import Path
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];archive_dir=root/'artifacts/completed_prediction_archives';archive_dir.mkdir(parents=True,exist_ok=True);records=[]
for source in sorted((root/'results').glob('*/predictions')):
 if source.is_symlink() or not (source.parent/'predictions.jsonl').exists() or not (source.parent/'scores.jsonl').exists():continue
 files=sorted(source.glob('*.json'));run=source.parent.name;destination=root/'work/analysis_round1/completed_dev_prediction_caches'/run;destination.parent.mkdir(parents=True,exist_ok=True)
 hashes={f.name:file_hash(f) for f in files};archive=archive_dir/(run+'.zip')
 if not destination.exists():shutil.copytree(source,destination)
 assert hashes=={f.name:file_hash(f) for f in destination.glob('*.json')}
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
  for f in files:z.write(f,f.name)
  z.writestr('SHA256.json',json.dumps(hashes,sort_keys=True))
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  import hashlib
  assert hashes=={name:hashlib.sha256(z.read(name)).hexdigest() for name in hashes}
 temporary=source.with_name('predictions_relocation_verified');source.rename(temporary);source.symlink_to(destination.resolve(),target_is_directory=True);shutil.rmtree(temporary)
 records.append({'run_id':run,'files':len(files),'archive':str(archive),'archive_sha256':file_hash(archive),'scratch_cache':str(destination.resolve()),'consolidated_predictions_unchanged':file_hash(source.parent/'predictions.jsonl'),'scores_unchanged':file_hash(source.parent/'scores.jsonl')})
write_json(root/'reports/completed_prediction_cache_archives.json',records,immutable=True);print('Archived and verified',sum(r['files'] for r in records),'completed prediction cache files; result JSONLs unchanged')
