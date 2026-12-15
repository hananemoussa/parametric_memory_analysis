import argparse,os,json,hashlib,zipfile,shutil,stat,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('source');a=p.parse_args();src=Path(a.source).resolve();assert src.is_dir() and str(src).startswith('/fs/ess/PAS2836/hananemoussa/')
archive=src.with_name(src.name+'.zip');temporary=archive.with_suffix('.zip.inprogress');assert not archive.exists() and not temporary.exists()
files=sorted(x for x in src.rglob('*') if x.is_file());assert files and not any(x.is_symlink() for x in src.rglob('*'))
assert all(x.stat().st_uid==os.getuid() for x in files)
manifest=[];start=time.time()
with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
 for f in files:
  before=f.stat();rel=str(f.relative_to(src.parent));h=hashlib.sha256();info=zipfile.ZipInfo.from_file(f,rel);info.compress_type=zipfile.ZIP_DEFLATED;info._compresslevel=1
  with f.open('rb') as source,z.open(info,'w',force_zip64=True) as dest:
   for b in iter(lambda:source.read(8*1024*1024),b''):h.update(b);dest.write(b)
  after=f.stat();assert (before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),f
  manifest.append(dict(path=rel,size=before.st_size,sha256=h.hexdigest(),mtime_ns=before.st_mtime_ns,mode=stat.S_IMODE(before.st_mode),uid=before.st_uid,gid=before.st_gid))
  print('Archived',rel,flush=True)
 z.writestr('ARCHIVE_MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(temporary) as z:
 for row in manifest:
  h=hashlib.sha256()
  with z.open(row['path']) as stream:
   for b in iter(lambda:stream.read(8*1024*1024),b''):h.update(b)
  assert h.hexdigest()==row['sha256'],row['path']
  f=src.parent/row['path'];s=f.stat();assert (s.st_size,s.st_mtime_ns)==(row['size'],row['mtime_ns']),f
  print('Verified',row['path'],flush=True)
temporary.replace(archive)
# Recheck that no new file appeared during archival, then remove only verified originals.
assert sorted(str(x.relative_to(src.parent)) for x in src.rglob('*') if x.is_file())==[r['path'] for r in manifest]
entries=sum(1 for _ in src.rglob('*'))+1
shutil.rmtree(src)
record=dict(archive=str(archive),source=str(src),status='verified_archive_originals_removed',files=len(manifest),filesystem_entries_removed=entries,source_bytes=sum(x['size'] for x in manifest),archive_bytes=archive.stat().st_size,verification='Every archived member read back and SHA256 matched; source size/mtime unchanged before removal',seconds=time.time()-start)
archive.with_suffix('.archive.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record),flush=True)
