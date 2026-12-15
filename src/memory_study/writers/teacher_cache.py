"""Local immutable request cache; delegates structured parsing to pinned OpenAI SDK."""
import asyncio, fcntl, json, os, time, uuid
from pathlib import Path
from memory_study.core import digest, write_json

def request_record(endpoint, arguments, serving):
    args={k:(v.__module__+'.'+v.__qualname__ if isinstance(v,type) else v) for k,v in arguments.items()}
    return {'endpoint':endpoint,'arguments':args,'serving':serving,'cache_version':1}

def restore_response(data, text_format):
    from openai.types.responses import Response
    from openai._models import construct_type_unchecked
    from openai.lib._parsing._responses import parse_response
    return parse_response(response=construct_type_unchecked(type_=Response,value=data),text_format=text_format,input_tools=[])

async def cached_response(call, kwargs, serving, cache_root, attempt_directory):
    request=request_record('responses.parse',kwargs,serving);key=digest(request)
    cache_root=Path(cache_root);cache_root.mkdir(parents=True,exist_ok=True)
    path=cache_root/(key+'.json');attempt_directory=Path(attempt_directory)
    # Serialize identical concurrent requests without blocking the asyncio event loop.
    with (cache_root/(key+'.lock')).open('a') as lock:
        while True:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:await asyncio.sleep(.1)
        try:
            if path.exists():
                record=json.loads(path.read_text());assert record['request']==request
                response=restore_response(record['response'],kwargs['text_format'])
                write_json(attempt_directory/(key+'-reuse-'+uuid.uuid4().hex+'.json'),{'request':request,'cache_hit':True,'cache_path':str(path),'response':record['response'],'seconds':0,'charged_generation_tokens':0})
                return response
            start=time.perf_counter()
            try:
                response=await call(**kwargs)
                record={'request':request,'response':response.model_dump(mode='json'),'seconds':time.perf_counter()-start,'cache_hit':False,'slurm_job_id':os.environ.get('SLURM_JOB_ID')}
                write_json(attempt_directory/(key+'-'+uuid.uuid4().hex+'.json'),record)
                # Cache only complete, natively parsed output. Native retry handles failures.
                if response.status=='completed' and response.output_parsed is not None:
                    restored=restore_response(record['response'],kwargs['text_format'])
                    assert restored.output_parsed.model_dump()==response.output_parsed.model_dump()
                    write_json(path,record,immutable=True)
                return response
            except Exception as e:
                write_json(attempt_directory/(key+'-error-'+uuid.uuid4().hex+'.json'),{'request':request,'exception':str(e),'seconds':time.perf_counter()-start});raise
        finally:fcntl.flock(lock,fcntl.LOCK_UN)
