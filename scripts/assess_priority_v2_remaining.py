"""Method-blind local content scorer. Automatic scores remain provisional."""
import argparse,asyncio,json,os
from pathlib import Path
from openai import AsyncOpenAI
from priority_judgment_cache import cached_judgment
from memory_study.core import digest,file_hash,write_json
ROOT=Path(__file__).resolve().parents[1]
EXTRACT='''Extract the answer actually asserted by the response. Return JSON {answer,status} where status is answer, abstention, contradictory or unclear. Preserve qualifiers, uncertainty, units and negation. Never answer the question yourself or correct the response. No reference answer is supplied.'''
GRAN='''Score the response to ONE fact question at TWO nested levels of precision. Return JSON {coarse_correct:bool,fine_correct:bool,reason}. The supplied fine answer, aliases, coarse answer, hierarchy and source quote define correctness. Accept equivalent units, number words, paraphrases and harmless framing. Do not require exact string matching. For quantity: coarse correct means an asserted estimate/value is wholly within the stated lower-inclusive upper-exclusive bin, with correct units; fine correct requires the exact source value to its stated precision, including equivalent unit conversions. For date: year is coarse; complete stated date is fine. For location: correct country is coarse; correct city is fine; the source quote supplies the city-country relation. A fine answer implicitly supplies its coarse category unless contradicted. Fine correct MUST imply coarse correct. A coarse-only answer is not fine correct. Ambiguous guesses crossing categories, incompatible alternatives, negations of the correct answer, wrong units, or abstention are not correct. Do not infer an answer the response did not assert. Score the entire response including contradictions.'''
EDIT='''Judge ONLY the response actually given, using accepted_answers as the correctness reference (it may be either the old or the new value). Accept equivalent units, synonyms and harmless phrasing; require all essential content. Do not answer the question yourself.
First identify whether each supplied old/new value is ASSERTED as the answer, explicitly NEGATED, merely MENTIONED, ABSENT, or offered as an UNRESOLVED alternative. Mere occurrence of a numeral is not assertion. A contrast explicitly rejecting one value and affirming another negates the first and asserts the second. If multiple incompatible answers are offered without a final resolution, classify each as unresolved and mark the response incorrect. For unchanged questions without old/new values, both statuses must be absent.
Return JSON in this order: {reason:string,old_value_status:"asserted|negated|mentioned|absent|unresolved",new_value_status:"asserted|negated|mentioned|absent|unresolved",correct:bool}.
The statuses must agree with the explanation. Abstention, incompatible alternatives, wrong relations, or negating the accepted answer are incorrect. Correctness is against accepted_answers, not automatically the new value.'''

def parse(s):
 s=s.strip()
 if s.startswith('```'):s=s.split('\n',1)[1].rsplit('```',1)[0]
 return json.loads(s)
def check(mode,x):
 x=dict(x)
 if mode!='granularity':
  allowed={'asserted','negated','mentioned','absent','unresolved'}
  assert x.get('old_value_status') in allowed and x.get('new_value_status') in allowed,'missing or invalid value assertion classes'
  x['old_asserted']=x['old_value_status'] in {'asserted','unresolved'}
  x['new_asserted']=x['new_value_status'] in {'asserted','unresolved'}
 keys=['coarse_correct','fine_correct'] if mode=='granularity' else ['correct','old_asserted','new_asserted']
 assert all(type(x[k]) is bool for k in keys),x
 if mode=='granularity':assert not x['fine_correct'] or x['coarse_correct'],'inconsistent hierarchy judgment'
 else:
  assert not (x['correct'] and (x['old_value_status']=='unresolved' or x['new_value_status']=='unresolved')),'unresolved alternative marked correct'
  assert not (x['correct'] and x['old_asserted'] and x['new_asserted']),'contradictory target marked correct'
 return x
async def main():
 ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,default=0);a=ap.parse_args();method=os.environ['PRIORITY_METHOD'];scope_filter=os.environ.get('PRIORITY_SCOPE','all')
 client=AsyncOpenAI(base_url='http://127.0.0.1:8123/v1',api_key='local',timeout=600,max_retries=1);sem=asyncio.Semaphore(16)
 cache=ROOT/'work/priority_v2_remaining/judgments';cache.mkdir(parents=True,exist_ok=True)
 async def call(instruction,payload):
  messages=[{'role':'system','content':instruction},{'role':'user','content':json.dumps(payload,sort_keys=True)}];key=digest([messages,'pinned-Qwen2.5-72B',0,768]);p=cache/(key+'.json')
  async def produce():
   r=await client.chat.completions.create(model='pma-lift-teacher',messages=messages,temperature=0,max_tokens=768,response_format={'type':'json_object'});assert r.choices[0].finish_reason=='stop'
   return {'parsed':parse(r.choices[0].message.content),'raw':r.choices[0].message.content,'usage':r.usage.model_dump(),'request_hash':digest(messages),'scorer_file_sha256':file_hash(__file__),'response_format':'json_object'}
  return await cached_judgment(cache,key,digest(messages),produce)

 # Known-label fixtures validate equivalent forms, abstention, negation, contradictory answers and bin boundaries.
 base=dict(question='How many participants were enrolled?',fine_answer='1250 participants',fine_aliases=['1,250'],coarse_answer='at least 1000 and fewer than 10000 participants',hierarchy=dict(type='quantity',lower=1000,upper=10000,unit='participants'),evidence='The study enrolled 1,250 participants.')
 fixtures=[]
 for response,c,f in [('One thousand two hundred and fifty participants.',True,True),('About 1200 participants.',True,False),('Ten thousand participants.',False,False),('It was not 1250 participants. I do not know.',False,False)]:fixtures.append(('granularity',base|dict(response=response),dict(coarse_correct=c,fine_correct=f)))
 ebase=dict(question='In what year was the club founded?',accepted_answers=['1981'],old_answer='1974',new_answer='1981')
 for response,c,o,n in [('It was founded in 1981.',True,False,True),('1974.',False,True,False),('Either 1974 or 1981; I cannot decide.',False,True,True),('Not 1974: it was founded in 1981.',True,False,True)]:fixtures.append(('edits',ebase|dict(response=response),dict(correct=c,old_asserted=o,new_asserted=n)))
 for answers,response,c,o,n in [(['1974'],'The club was founded in 1974, not 1981.',True,True,False),(['1974'],'The club was founded in 1981.',False,False,True),(['1981'],'I do not know.',False,False,False)]:fixtures.append(('edits',ebase|dict(accepted_answers=answers,response=response),dict(correct=c,old_asserted=o,new_asserted=n)))
 calibration=[]
 for mode,payload,expected in fixtures:
  if scope_filter=='granularity' and mode!='granularity':continue
  r=await call(GRAN if mode=='granularity' else EDIT,payload)
  try:
   x=check(mode,r['parsed']);record=dict(mode=mode,payload=payload,expected=expected,judge=r,passed=all(x[k]==v for k,v in expected.items()))
  except (AssertionError,KeyError,TypeError) as e:record=dict(mode=mode,payload=payload,expected=expected,judge=r,passed=False,validation_error=str(e))
  calibration.append(record)
 passed=all(f['passed'] for f in calibration)
 seed_filter=os.environ.get('PRIORITY_GRADE_SEEDS','all')
 label=method+'-'+scope_filter+'-seeds'+seed_filter;write_json(ROOT/'reports/priority_v2_remaining/assessment'/f'{label}-calibration.json',dict(passed=passed,fixtures=calibration,human_review='pending'),immutable=True)
 assert passed,'Scorer failed known-label calibration; do not publish primary scores'
 processed=0
 for scope in ['granularity','edits']:
  if scope_filter not in ['all',scope]:continue
  for f in sorted((ROOT/'results/priority_v2_remaining'/scope).glob('*/scores.jsonl')):
   data=list(map(json.loads,f.read_text().splitlines()))
   if not data or data[0]['method']!=method:continue
   if seed_filter!='all' and data[0]['seed'] not in [int(v) for v in seed_filter.split(':')]:continue
   existing=ROOT/'results/priority_v2_remaining/assessed'/f.parent.name/'scores.jsonl'
   if existing.exists():processed+=len(data);continue
   manifest=json.loads((f.parent/'run_manifest.json').read_text());shard=manifest['config']['shard'];qs={q['question_id']:q for q in map(json.loads,(ROOT/'manifests/priority_v2_remaining'/scope/'shards'/f'{shard:04d}'/'evaluation.jsonl').read_text().splitlines())}
   async def one(r):
    out=r|dict(primary_scoring='local_content_judge',human_review_status='pending',provisional=True,calibration_passed=True)
    if r['variant']=='multiple_choice':return out|dict(primary_scoring='choice_log_likelihood',correct=r.get('acc'),scoring_status='ok')
    if r['resource_status']!='ok':return out|dict(scoring_status='resource_failure',coarse_correct=False,fine_correct=False,correct=False,old_asserted=False,new_asserted=False)
    async with sem:
     try:
      q=qs[r['question_id']]
      extraction=await call(EXTRACT,dict(question=q['question'],response=r['raw_output']))
      payload=dict(question=q['question'],response=r['raw_output'],extracted_response=extraction['parsed'])
      if scope=='granularity':payload.update(fine_answer=q['gold'],fine_aliases=q['fine_aliases'],coarse_answer=q['coarse_answer'],hierarchy=q['hierarchy'],evidence=q['evidence'])
      else:
       payload['accepted_answers']=q['answers']
       if q['question_role']=='target':payload.update(old_answer=q['old_answer'],new_answer=q['new_answer'])
      instruction=GRAN if scope=='granularity' else EDIT
      assessment=await call(instruction,payload);attempts=[assessment]
      try:result=check(scope,assessment['parsed'])
      except (AssertionError,KeyError,TypeError) as error:
       # One bounded independent recheck, never coerce an inconsistent verdict.
       instruction+='\nRecheck the entire response. A value status concerns the COMPLETE alternative answer to the question: shared words or shared members of old/new answer lists do not assert both full answers. Distinguish historical mentions and explicit corrections from the final asserted answer. Ensure all returned fields agree; fine correctness implies coarse correctness. Return valid JSON only.'
       assessment=await call(instruction,payload|{'previous_judgment':assessment['parsed'],'validation_error':str(error)});attempts.append(assessment);result=check(scope,assessment['parsed'])
      extra={'assessment_attempts':attempts} if len(attempts)>1 else {}
      return out|result|dict(extraction=extraction,assessment=assessment,scoring_status='ok')|extra
     except Exception as error:
      # Unknown judgment is not an incorrect model answer and does not abort other documents.
      return out|dict(scoring_status='assessment_error',assessment_error=type(error).__name__+': '+str(error),assessment_attempts=locals().get('attempts',[]))

   scored=await asyncio.gather(*(one(r) for r in data));dest=ROOT/'results/priority_v2_remaining/assessed'/f.parent.name/'scores.jsonl';dest.parent.mkdir(parents=True,exist_ok=True)
   text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in scored)
   if dest.exists():assert dest.read_text()==text
   else:dest.write_text(text)
   processed+=len(scored);print(method,scope,f.parent.name,len(scored),flush=True)
 write_json(ROOT/'reports/priority_v2_remaining/assessment'/f'{label}-complete.json',dict(status='ok',rows=processed,scorer_sha256=file_hash(__file__),human_review='pending'))
 import subprocess,sys
 subprocess.run([sys.executable,str(ROOT/'scripts/summarize_priority_v2_remaining.py'),'--label',label],check=True)
 subprocess.run([sys.executable,str(ROOT/'scripts/archive_priority_v2_remaining.py')],check=True)
if __name__=='__main__':asyncio.run(main())
