"""Independent Axis 1/2 annotation eligibility; no evaluation predictions accessed."""
import os,json,asyncio,argparse
from pathlib import Path
from openai import AsyncOpenAI
from transformers import AutoTokenizer
from memory_study.core import digest,write_json,file_hash
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'manifests/priority_v2_remaining';REP=ROOT/'reports/priority_v2_remaining'
AUTHOR='''Construct annotations ONLY from this unmodified released document. Return JSON with granularity (up to 3 candidates) and edit (up to 3 candidates). They are INDEPENDENT: failure to support one must not reject the other. Never invent source facts. Prefer supplied benchmark questions for an edit when suitable, but new document-grounded questions are allowed.
Granularity candidate schema: {question,fine_answer,fine_aliases:[...],coarse_answer,hierarchy:{type:quantity|date|location,rule,lower,upper,unit},evidence, broad_distractors:[three strings],close_distractors:[three strings]}. One SAME fact with nested precision, NOT two related facts. Ask a neutral direct question. For quantities use a positive exact number >=10 and the fixed order-of-magnitude bin [10^floor(log10(value)),10^(floor(log10(value))+1)); supply lower/upper and units. For dates require explicit year AND month/day, coarse=year, fine=full stated date. For locations require explicit city AND country in document, coarse=country, fine=city. No external geography needed. Evidence is an EXACT quote. Correct fine answer implies coarse. Close distractors are distinct wrong answers inside the correct coarse category/bin/year; broad distractors are outside it. No ambiguous equivalent choices. Fine and coarse use ONE generated response, not different questions. Do not create granularity comparisons based on gist versus an unrelated number.
Edit candidate schema: {old,new,question,old_answer,new_answer,evidence,unchanged:[{question,answer,evidence},{question,answer,evidence}]}. Change ONE fact to a plausible counterfactual value of the same type. old is an exact contiguous source span; literal replacement of ALL its occurrences with new must only change that one fact. Prefer local numeric/date/person/event details, not pervasive entities. All repeated statements must be consistent after replacement; reject edits requiring changes to derived quantities, comparisons or other facts. The target question is identical before/after and its answer changes. Two distinct unaffected factual questions must remain answerable with their original answers. Each evidence string must be an exact source quotation. Do not demand three simultaneous edits. Return empty candidate lists only if the component cannot be supported. Concise answers; no evaluation predictions are supplied.'''
REVIEW='''Review against the COMPLETE ORIGINAL document. Return JSON {granularity_valid:[indices],edit_valid:[indices],reasons}. Approve only supported unambiguous items. For granularity check genuinely nested precision of ONE fact, exact quotation, fixed order-of-magnitude quantity bin, explicit date or city/country, all three close distractors inside the coarse category and all broad distractors outside, exactly one correct choice. For edits mentally apply ALL literal occurrences of old->new. Reject changed facts elsewhere, contradictions, ambiguous target answers, or affected unchanged questions. It is sufficient to support ONE edit. Components have independent eligibility. Reject unsupported items; never repair by inventing facts.'''
EDIT_REVIEW='''Check this complete EDITED document and three question-answer pairs. Return JSON {target_supported:bool,old_answer_incorrect:bool,unchanged_supported:[bool,bool],no_contradictions:bool,reason}. Require unique new target answer, old target answer no longer correct, both unchanged answers correct, and no conflicting repeated assertions. Ignore the annotation author's claims.'''
def parse(s):
 s=s.strip()
 if s.startswith('```'):s=s.split('\n',1)[1].rsplit('```',1)[0]
 return json.loads(s)
def hard_gran(g,text):
 import math
 assert g['question'] and g['fine_answer'] and g['coarse_answer'] and g['evidence'] in text and g['evidence']
 h=g['hierarchy'];assert h['type'] in ['quantity','date','location']
 assert len(g['broad_distractors'])==len(g['close_distractors'])==3
 for opts in [g['broad_distractors'],g['close_distractors']]:assert len({s.strip().casefold() for s in [g['fine_answer']]+opts})==4
 if h['type']=='quantity':
  lo=float(h['lower']);hi=float(h['upper']);assert lo>=10 and hi==10*lo and abs(math.log10(lo)-round(math.log10(lo)))<1e-8
 return True
def hard_edit(e,text):
 assert e['old'] and e['new'] and e['old']!=e['new'] and e['old'] in text and e['new'] not in text
 assert e['old_answer']!=e['new_answer'] and e['question'] and e['evidence'] in text
 assert len(e['unchanged'])==2 and len({q['question'] for q in e['unchanged']}|{e['question']})==3
 for q in e['unchanged']:assert q['answer'] and q['evidence'] and q['evidence'] in text
 return True
async def main():
 a=argparse.ArgumentParser();a.add_argument('--shard',type=int,required=True);args=a.parse_args();ds=['qasper','multifieldqa','fictionalqa'][args.shard]
 items=[json.loads(l) for l in (BASE/(ds+'-candidates.jsonl')).open()];tok=AutoTokenizer.from_pretrained(json.loads((ROOT/'reports/lift_teacher_preparation.json').read_text())['local_path'],local_files_only=True)
 client=AsyncOpenAI(base_url='http://127.0.0.1:8123/v1',api_key='local',timeout=1800,max_retries=1);sem=asyncio.Semaphore(4)
 async def call(instruction,payload,budget):
  messages=[{'role':'system','content':instruction},{'role':'user','content':json.dumps(payload,ensure_ascii=False)}];n=len(tok.apply_chat_template(messages,add_generation_prompt=True))
  if n+budget>32768:raise ValueError('full document plus annotation allowance exceeds context; no truncation')
  r=await client.chat.completions.create(model='pma-lift-teacher',messages=messages,temperature=0,max_tokens=budget)
  assert r.choices[0].finish_reason=='stop','incomplete JSON response'
  return {'raw':r.choices[0].message.content,'parsed':parse(r.choices[0].message.content),'usage':r.usage.model_dump(),'request_hash':digest(messages)}
 async def one(i,item):
  path=REP/'annotations'/ds/f'{i:04d}.json'
  if path.exists():return json.loads(path.read_text())
  async with sem:
   s=item['source'];r={'index':i,'dataset':ds,'source_id':s['source_id'],'source_hash':item['source_text_sha256'],'selected':{},'attempts':[],'validation':'automatic; human review pending','implementation_sha256':file_hash(__file__)}
   for attempt in range(3):
    if len(r['selected'])==2:break
    rec={'attempt':attempt}
    try:
     rec['proposal']=await call(AUTHOR,{'document':s['text'],'benchmark_questions':item['questions'],'already_completed_components':list(r['selected']),'previous_rejections':[x.get('review',{}).get('parsed',{}).get('reasons',x.get('exception')) for x in r['attempts']]},4500)
     proposal=rec['proposal']['parsed'];rec['review']=await call(REVIEW,{'document':s['text'],'proposal':proposal},1800)
     review=rec['review']['parsed']
     for component,check in [('granularity',hard_gran),('edit',hard_edit)]:
      if component in r['selected']:continue
      for j in review.get(component+'_valid',[]):
       try:
        assert isinstance(j,int) and j>=0;entry=proposal[component][j];check(entry,s['text'])
        if component=='edit':
         changed=s['text'].replace(entry['old'],entry['new']);vr=await call(EDIT_REVIEW,{'document':changed,'target':{'question':entry['question'],'answer':entry['new_answer'],'old_answer':entry['old_answer']},'unchanged':entry['unchanged']},1200)
         rec.setdefault('edited_document_checks',[]).append(vr);v=vr['parsed'];assert v.get('target_supported') is True and v.get('old_answer_incorrect') is True and v.get('no_contradictions') is True and v.get('unchanged_supported')==[True,True]
        r['selected'][component]=entry;break
       except (AssertionError,KeyError,ValueError,TypeError,IndexError) as e:rec.setdefault('rejections',[]).append({'component':component,'index':j,'error':str(e)})
    except Exception as e:
     rec['exception']=type(e).__name__+': '+str(e)
     if 'exceeds context' in str(e):r['attempts'].append(rec);break
    r['attempts'].append(rec)
   r['status']='screened';write_json(path,r,immutable=True);print(ds,i,s['source_id'],list(r['selected']),flush=True);return r
 results=[]
 for start in range(0,len(items),8):
  results+=await asyncio.gather(*(one(i,items[i]) for i in range(start,min(start+8,len(items)))))
  counts={k:sum(k in r['selected'] for r in results) for k in ['granularity','edit']}
  write_json(REP/(ds+'-annotation-progress.json'),{'processed':len(results),'accepted':counts,'target':64})
  if min(counts.values())>=64:break
 chosen={k:[r['index'] for r in sorted(results,key=lambda r:r['index']) if k in r['selected']][:64] for k in ['granularity','edit']}
 write_json(REP/(ds+'-selection.json'),{'dataset':ds,'selected_indices':chosen,'counts':{k:len(v) for k,v in chosen.items()},'status':'ready' if all(len(v)==64 for v in chosen.values()) else 'insufficient_validated_cases','human_review_pending':True,'candidate_manifest_sha256':file_hash(BASE/(ds+'-candidates.jsonl'))},immutable=True)
 assert all(len(v)==64 for v in chosen.values()),'Target 64 not reached; record exclusions and STOP, do not silently launch tiny evaluation'
if __name__=='__main__':asyncio.run(main())
