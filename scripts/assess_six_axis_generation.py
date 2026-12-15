"""Gold-blind extraction and method-blind semantic grading, with retained calibration.

This is a local supplementary scorer, never labelled an official benchmark metric.
Automatic calibration is not a substitute for human validation of the study outputs.
"""
import asyncio,json,os,collections
from openai import AsyncOpenAI
from six_axis_common import *
from memory_study.evaluation.released_facts import generation_metrics
EXTRACT='''Extract the answer the response actually gives to the question. Return JSON
{"answer": "...", "status": "answer|abstention|contradictory|unclear"}.
Do not answer the question yourself, correct the response, or use outside knowledge.
Keep all substantive answer parts and qualifiers. Do not drop a negation or select
one answer from contradictory alternatives. You receive no reference answer.'''
GRADE='''Judge a response against the question and accepted reference answers. Ignore
sentence framing, harmless extra explanation, synonyms and equivalent paraphrases.
Require every essential answer part. Wrong relations, negation of the right answer,
contradictions, guessing multiple incompatible answers, and abstention are not correct.
Return JSON {"verdict":"correct|incorrect|partial|unclear", "reason":"..."}.
Evaluate only the supplied response; do not infer what the model probably intended.'''
def parse(s):
 s=s.strip()
 if s.startswith('```'):s=s.split('\n',1)[1].rsplit('```',1)[0]
 return json.loads(s)
async def main():
 client=AsyncOpenAI(base_url='http://127.0.0.1:8123/v1',api_key='local',max_retries=1,timeout=600);sem=asyncio.Semaphore(16)
 async def call(instruction,payload):
  messages=[{'role':'system','content':instruction},{'role':'user','content':json.dumps(payload)}]
  r=await client.chat.completions.create(model='pma-lift-teacher',messages=messages,temperature=0,max_tokens=512)
  assert r.choices[0].finish_reason=='stop'
  return {'parsed':parse(r.choices[0].message.content),'raw':r.choices[0].message.content,'usage':r.usage.model_dump(),'request_hash':digest(messages)}
 # Known-label transformations of released references; used only to test scoring.
 ss,qq=originals();fixtures=[]
 for q in sorted(qq,key=lambda q:digest(['scorer-calibration',q['question_id']]))[:12]:
  for raw,label in [(q['gold'],'correct'),('The answer is '+q['gold']+'.','correct'),('I do not know.','incorrect'),('It is definitely not '+q['gold']+'.','incorrect')]:fixtures.append(dict(question=q['question'],answers=q['answers'],response=raw,expected=label))
 cal=[]
 for f in fixtures:
  r=await call(GRADE,{k:v for k,v in f.items() if k!='expected'});cal.append(f|{'judge':r,'match':r['parsed']['verdict']==f['expected']})
 calibration=sum(x['match'] for x in cal)/len(cal)
 worker=int(os.environ.get('SLURM_ARRAY_TASK_ID','0'));scopes=os.environ.get('SIX_SCOPES','core').split(':');scopekey=os.environ.get('SIX_ASSESSMENT_LABEL','-'.join(scopes))
 target=ROOT/'reports/six_axis/assessment'/scopekey;write_json(target/f'calibration-{worker}.json',dict(accuracy=calibration,threshold=.95,passed=calibration>=.95,fixtures=cal,status='automatic calibration only; human validation pending'),immutable=True)
 predictions=[]
 allowed_runs=None
 if os.environ.get('SIX_READY_PLAN'):
  folder=Path(os.environ['SIX_READY_PLAN']).parent;allowed_runs=set()
  for f in folder.glob('eval-*.json'):
   for task in json.loads(f.read_text())['completed']:
    if task['scope'] in scopes:allowed_runs.add(task['run_id'])
  if 'composition' in scopes:
   for f in folder.glob('composition-*.json'):
    for group in json.loads(f.read_text())['completed']:
     report=ROOT/f'reports/six_axis/composition/lift-{group:04d}.json'
     allowed_runs.add(json.loads(report.read_text())['run_id'])
  assert allowed_runs,'No completed ready-wave predictions to assess'
 for scope in scopes:
  for f in sorted((ROOT/f'results/six_axis/{scope}').glob('*/scores.jsonl')):
   if allowed_runs is not None and f.parent.name not in allowed_runs:continue
   for r in rows(f):
    if os.environ.get('SIX_ASSESSMENT_METHOD') and r.get('method')!=os.environ['SIX_ASSESSMENT_METHOD']:continue
    if r.get('variant')=='generation' and r.get('resource_status')=='ok':predictions.append((f,r))
 async def one(f,r):
  key=digest([str(f),r.get('read_id'),r.get('question_id'),r.get('rule'),r.get('blocks'),r.get('condition'),r.get('raw_output')]);dest=target/'predictions'/(key+'.json')
  if dest.exists():return
  async with sem:
   record=dict(result_file=str(f),read_id=r.get('read_id'),question_id=r.get('question_id'),condition=r.get('condition'),rule=r.get('rule'),blocks=r.get('blocks'),raw_output=r.get('raw_output'),source_id=r.get('source_id'),scorer='local Qwen2.5-72B extraction plus grading',calibration_passed=calibration>=.95,status='provisional_human_validation_pending')
   try:
    record['extraction']=await call(EXTRACT,dict(question=r['question'],response=r['raw_output']))
    record['semantic']=await call(GRADE,dict(question=r['question'],accepted_answers=r['answers'],response=r['raw_output']))
    extracted=record['extraction']['parsed']['answer'];metrics=[generation_metrics(extracted,g) for g in r['answers']]
    record.update(extracted_exact_match=max(x['exact_match'] for x in metrics),extracted_f1=max(x['answer_f1'] for x in metrics))
   except Exception as e:record.update(status='assessment_error',exception=str(e))
   write_json(dest,record,immutable=True)
 await asyncio.gather(*(one(f,r) for i,(f,r) in enumerate(predictions) if i%2==worker))
 print(scopekey,len(predictions),'eligible predictions; provisional assessment',flush=True)
if __name__=='__main__':asyncio.run(main())
