"""Single-writer judgment cache shared by asynchronous tasks and Slurm workers."""
import asyncio,fcntl,json,os,time,uuid
from pathlib import Path
_LOCKS={}
async def cached_judgment(cache,key,request_hash,produce,timeout=1800):
 cache=Path(cache);cache.mkdir(parents=True,exist_ok=True);dest=cache/(key+'.json')
 lockdir=cache/'.locks';lockdir.mkdir(exist_ok=True)
 local=_LOCKS.setdefault((asyncio.get_running_loop(),str(dest.resolve())),asyncio.Lock())
 async with local:
  with (lockdir/(key+'.lock')).open('a') as descriptor:
   started=time.monotonic()
   while True:
    try:fcntl.flock(descriptor,fcntl.LOCK_EX|fcntl.LOCK_NB);break
    except BlockingIOError:
     if time.monotonic()-started>timeout:raise TimeoutError('Judgment cache lock timeout: '+key)
     await asyncio.sleep(.05)
   try:
    if dest.exists():
     record=json.loads(dest.read_text());assert record['request_hash']==request_hash,'Cached judgment request mismatch';return record
    record=await produce();assert record['request_hash']==request_hash
    temporary=cache/(key+'.'+uuid.uuid4().hex+'.tmp')
    try:
     with temporary.open('x') as out:
      json.dump(record,out,sort_keys=True);out.write('\n');out.flush();os.fsync(out.fileno())
     os.replace(temporary,dest)
    finally:
     if temporary.exists():temporary.unlink()
    return record
   finally:fcntl.flock(descriptor,fcntl.LOCK_UN)
