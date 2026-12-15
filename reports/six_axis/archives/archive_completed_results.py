import os,json,hashlib,tarfile,shutil,stat,time
from pathlib import Path
root=Path('/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis');src=root/'results/analysis_round1';dst=root/'.cache/completed_analysis_round1_results';archive=root/'reports/six_axis/archives/analysis_round1_results.tar.gz';archive.parent.mkdir(parents=True,exist_ok=True)
assert src.is_dir() and not src.is_symlink() and not dst.exists() and not archive.exists()
start=time.time();shutil.copytree(src,dst,symlinks=True);print('Copied completed results to scratch',flush=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
inventory={}
for p in src.rglob('*'):
 rel=str(p.relative_to(src));q=dst/rel;s=p.lstat()
 if p.is_symlink():
  assert q.is_symlink() and os.readlink(p)==os.readlink(q);inventory[rel]={'type':'symlink','target':os.readlink(p)}
 elif p.is_file():
  h=sha(p);assert sha(q)==h;inventory[rel]={'type':'file','sha256':h,'size':s.st_size,'mtime_ns':s.st_mtime_ns}
 else:assert q.is_dir()
print('Verified scratch copy:',len(inventory),'files and links',flush=True)
tmp=archive.with_suffix('.tar.gz.inprogress')
with tarfile.open(tmp,'w:gz',compresslevel=1,dereference=False) as z:z.add(src,arcname=src.name)
with tarfile.open(tmp,'r:gz') as z:
 seen=set()
 for member in z:
  rel=str(Path(member.name).relative_to(src.name))
  if member.isdir():continue
  row=inventory[rel];seen.add(rel)
  if member.issym():assert row['type']=='symlink' and member.linkname==row['target']
  elif member.isfile():
   h=hashlib.sha256();f=z.extractfile(member)
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
   assert h.hexdigest()==row['sha256']
  else:raise ValueError('Unexpected archive member '+member.name)
 assert seen==set(inventory)
for rel,row in inventory.items():
 p=src/rel
 if row['type']=='file':s=p.stat();assert s.st_size==row['size'] and s.st_mtime_ns==row['mtime_ns']
 else:assert os.readlink(p)==row['target']
tmp.replace(archive);backup=src.with_name(src.name+'.verified-archive-removal');src.rename(backup)
try:src.symlink_to(dst.resolve(),target_is_directory=True)
except Exception:backup.rename(src);raise
entries=sum(1 for _ in backup.rglob('*'))+1;shutil.rmtree(backup)
record=dict(status='verified_and_consolidated',source=str(src),scratch_copy=str(dst.resolve()),persistent_archive=str(archive),archive_sha256=sha(archive),archive_bytes=archive.stat().st_size,entries_reclaimed=entries-1,verification='All regular-file SHA256 values verified against scratch and persistent archive; all symlink targets preserved; original paths still accessible',seconds=time.time()-start,inventory=inventory)
(root/'reports/six_axis/completed_results_archive.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps({k:v for k,v in record.items() if k!='inventory'}),flush=True)
