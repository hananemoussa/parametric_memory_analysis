"""Run the official LIFT teacher client, retaining full request/response records."""
import json,time,os,traceback,uuid,argparse,zipfile,asyncio,fcntl
from pathlib import Path
import openai
from openai.resources.chat.completions import AsyncCompletions
from openai.resources.responses import Responses,AsyncResponses
from openai.types.chat import ChatCompletion
from lift.synqa import AsyncOpenAIServer
from lift.synqa.every_sentence import ESQAList
from memory_study.writers.teacher_failure import sample_source,failure_for
from memory_study.core import *
p=argparse.ArgumentParser();p.add_argument('--shard',type=int,required=True);args=p.parse_args()
root=Path(__file__).resolve().parents[1];sources=[json.loads(l) for l in (root/'manifests/priority_v2_remaining/lift_teacher_sources.jsonl').read_text().splitlines()]
source_families={r['source_id']:r['family_id'] for r in map(json.loads,(root/'manifests/priority_v2_remaining/sources.jsonl').read_text().splitlines())}
sources=[s for s in sources if int(digest(source_families[s['source_id']])[:8],16)%16==args.shard]
serving=json.loads((root/'configs/lift_serving_priority_v2_remaining.json').read_text());directory=root/f'work/analysis_round1/lift_teacher/server_probes/priority_v2_remaining/{args.shard:03d}';directory.mkdir(parents=True,exist_ok=True)
original_create=AsyncCompletions.create
async def recorded_create(self,*args,**kwargs):
 assert not args, 'Native client is keyword-only'
 request={'endpoint':'chat.completions','arguments':kwargs,'serving':serving};key=digest(request)
 cache_root=root/'work/analysis_round1/lift_teacher/request_cache/chat';cache_root.mkdir(parents=True,exist_ok=True)
 cached=cache_root/(key+'.json')
 with (cache_root/(key+'.lock')).open('a') as lock:
  while True:
   try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
   except BlockingIOError:await asyncio.sleep(.1)
  try:
   if cached.exists():
    record=json.loads(cached.read_text());assert record['request']==request
    write_json(directory/'attempts'/(key+'-reuse-'+uuid.uuid4().hex+'.json'),record|{'cache_hit':True,'seconds':0})
    return ChatCompletion.model_validate(record['response'])
   t=time.perf_counter()
   try:
    response=await original_create(self,**kwargs);record={'request':request,'response':response.model_dump(mode='json'),'seconds':time.perf_counter()-t,'slurm_job_id':os.environ.get('SLURM_JOB_ID')}
    write_json(directory/'attempts'/(key+'-'+uuid.uuid4().hex+'.json'),record)
    try:ESQAList.model_validate_json(response.choices[0].message.content)
    except Exception:return response
    write_json(cached,record,immutable=True);return response
   except Exception as e:
    write_json(directory/'attempts'/(key+'-error-'+uuid.uuid4().hex+'.json'),{'request':request,'exception':str(e),'seconds':time.perf_counter()-t});raise
  finally:fcntl.flock(lock,fcntl.LOCK_UN)
AsyncCompletions.create=recorded_create
original_sync=Responses.parse
original_async=AsyncResponses.parse
def serialize_request(kwargs):return {k:(v.__name__ if isinstance(v,type) else v) for k,v in kwargs.items()}
def recorded_sync(self,*args,**kwargs):
 request=serialize_request(kwargs);t=time.perf_counter()
 try:
  response=original_sync(self,*args,**kwargs);write_json(directory/('responses-probe-'+uuid.uuid4().hex+'.json'),{'request':request,'response':response.model_dump(mode='json'),'seconds':time.perf_counter()-t});return response
 except Exception as e:
  write_json(directory/('responses-probe-'+uuid.uuid4().hex+'.json'),{'request':request,'exception':str(e),'seconds':time.perf_counter()-t});raise
async def recorded_async(self,*args,**kwargs):
 if args:raise ValueError('Expected native keyword-only Responses.parse call')
 from memory_study.writers.teacher_cache import cached_response
 return await cached_response(lambda **kw:original_async(self,**kw),kwargs,serving,root/'work/analysis_round1/lift_teacher/request_cache',directory/'attempts')
Responses.parse=recorded_sync;AsyncResponses.parse=recorded_async
server=AsyncOpenAIServer(model='pma-lift-teacher',base_url='http://127.0.0.1:8123/v1',api_key='***',max_concurrency=64,max_retries=4,max_output_tokens=8000)
report={'status':'running','slurm_job_id':os.environ.get('SLURM_JOB_ID'),'sources':[],'responses_api_supported':server.if_support_response,'serving':serving};start=time.perf_counter()
try:
 for source in sources:
  directory=Path(source['directory']);manifest=json.loads((directory/'manifest.json').read_text());cache=directory/'qa.jsonl';done=directory/'complete.json'
  if done.exists():
   record=json.loads(done.read_text());assert file_hash(cache)==record['qa_sha256'];report['sources'].append(record);continue
  if cache.exists():raise ValueError('Unsealed cache requires inspection '+str(cache))
  t=time.perf_counter();parsed=[]
  parsed=sample_source(server,[r['messages'] for r in manifest['requests']],ESQAList,source,root)
  if parsed is None:
   report['sources'].append(failure_for(root,source['source_id'],source['source_hash']));continue
  assert len(parsed)==len(manifest['requests'])
  temporary=directory/'qa.complete.tmp';temporary.write_text('\n'.join(parsed)+'\n');temporary.replace(cache)
  record={'source_id':source['source_id'],'cache_key':source['cache_key'],'source_hash':source['source_hash'],'qa_sha256':file_hash(cache),'requests':len(parsed),'qa_pairs':sum(len(json.loads(l)['qa_list']) for l in parsed),'generation_seconds':time.perf_counter()-t,'status':'ok'}
  write_json(done,record)
  archive=root/'artifacts/analysis_round1/teacher_archives'/f"{source['source_id']}.zip";archive.parent.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
   for f in directory.rglob('*'):
    if f.is_file():z.write(f,str(f.relative_to(directory)))
  record['persistent_archive']=str(archive);record['archive_sha256']=file_hash(archive);report['sources'].append(record);write_json(root/f'reports/priority_v2_remaining/teacher-{args.shard:03d}.json',report)
 report.update(status='completed_with_failures' if any(s['status']=='writer_error' for s in report['sources']) else 'ok',wall_seconds=time.perf_counter()-start,usage=server.usage);write_json(root/f'reports/priority_v2_remaining/teacher-{args.shard:03d}.json',report)
except Exception as e:
 report.update(status='failed',exception=str(e),traceback=traceback.format_exc(),wall_seconds=time.perf_counter()-start);write_json(root/f'reports/priority_v2_remaining/teacher-{args.shard:03d}.json',report);raise
