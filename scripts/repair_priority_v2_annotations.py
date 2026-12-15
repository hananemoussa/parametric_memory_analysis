"""Independent Axis 1/2 annotation eligibility; no evaluation predictions accessed."""
import os,json,asyncio,argparse
from pathlib import Path
from openai import AsyncOpenAI
from transformers import AutoTokenizer
from memory_study.core import digest,write_json,file_hash
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'manifests/priority_v2';REP=ROOT/'reports/priority_v2_repair';PREVIOUS=ROOT/'reports/priority_v2'
AUTHOR='''Construct annotations ONLY from this unmodified released document. Return JSON with granularity (up to 3 candidates) and edit (up to 3 candidates). They are INDEPENDENT: failure to support one must not reject the other. Never invent source facts. Prefer supplied benchmark questions for an edit when suitable, but new document-grounded questions are allowed.
Granularity candidate schema: {question,fine_answer,fine_aliases:[...],coarse_answer,hierarchy:{type:quantity|date|location,rule,lower,upper,unit},evidence, broad_distractors:[three strings],close_distractors:[three strings]}. One SAME fact with nested precision, NOT two related facts. Ask a neutral direct question. For quantities use a positive exact number >=10 and the fixed order-of-magnitude bin [10^floor(log10(value)),10^(floor(log10(value))+1)); supply lower/upper and units. For dates require explicit year AND month/day, coarse=year, fine=full stated date. For locations require explicit city AND country in document, coarse=country, fine=city. No external geography needed. Evidence is an EXACT quote. Correct fine answer implies coarse. Close distractors are distinct wrong answers inside the correct coarse category/bin/year; broad distractors are outside it. No ambiguous equivalent choices. Fine and coarse use ONE generated response, not different questions. Do not create granularity comparisons based on gist versus an unrelated number.
Edit candidate schema: {old,new,question,old_answer,new_answer,evidence,unchanged:[{question,answer,evidence},{question,answer,evidence}]}. Change ONE fact to a plausible counterfactual value of the same type. old is an exact contiguous source span; literal replacement of ALL its occurrences with new must only change that one fact. Prefer local numeric/date/person/event details, not pervasive entities. All repeated statements must be consistent after replacement; reject edits requiring changes to derived quantities, comparisons or other facts. The target question is identical before/after and its answer changes. Two distinct unaffected factual questions must remain answerable with their original answers. Each evidence string must be an exact source quotation. Do not demand three simultaneous edits. Return empty candidate lists only if the component cannot be supported. Concise answers; no evaluation predictions are supplied.'''
REVIEW='''Review against the COMPLETE ORIGINAL document. Return JSON {granularity_valid:[indices],edit_valid:[indices],reasons}. Approve only supported unambiguous items. For granularity check genuinely nested precision of ONE fact, exact quotation, fixed order-of-magnitude quantity bin, explicit date or city/country, all three close distractors inside the coarse category and all broad distractors outside, exactly one correct choice. For edits mentally apply ALL literal occurrences of old->new. Reject changed facts elsewhere, contradictions, ambiguous target answers, or affected unchanged questions. It is sufficient to support ONE edit. Components have independent eligibility. Reject unsupported items; never repair by inventing facts.'''
EDIT_REVIEW='''Check this complete EDITED document and three question-answer pairs. Return JSON {target_supported:bool,old_answer_incorrect:bool,unchanged_supported:[bool,bool],no_contradictions:bool,reason}. Require unique new target answer, old target answer no longer correct, both unchanged answers correct, and no conflicting repeated assertions. Ignore the annotation author's claims.'''
# Correct the review specification, without relaxing factual consistency checks.
AUTHOR += "\nReturn the required JSON schema exactly. Already completed components need no new candidates. For remaining granularity, choose a DIFFERENT supported fact if a prior candidate failed. Quantities MUST be >=10 in their stated units (not fractions below 10); lower is an exact power of ten, upper=10*lower. The evidence must be copied verbatim, including whitespace. Do not invent a month from a year or an early-months statement. Rejection messages describe hard constraints that must actually be fixed."
REVIEW = """This is a CONTROLLED COUNTERFACTUAL experiment. New values deliberately differ from the original facts; that difference is required, not grounds for rejection. Do NOT demand that a replacement value be supported by the ORIGINAL document. For example, changing 'The trial enrolled 1250 people' to 'The trial enrolled 1350 people' is valid if no other unchanged claims impose a conflicting total, the target question's answer changes, and the two unaffected answers remain valid.
Review granularity against the full ORIGINAL document: one nested fact, explicit fine detail and coarse category, exact evidence quote, quantity>=10 with a correct power-of-ten bin, or explicit date/city-country; distinct 4-way options with only one correct choice; close distractors in the correct coarse category and broad ones outside.
For each edit, apply ALL literal old->new replacements, and assess the resulting document. Require old_answer to be supported by the original; new_answer by the EDITED document, old_answer then incorrect, precisely one independent fact changed, and both unaffected question-answer pairs still valid. Reject remaining conflicting statements, collateral independent fact changes, inconsistent dates/derived quantities, and unaffected questions that actually ask the edited fact. This does NOT require the edited document to remain true in the real world.
Return exactly JSON {granularity_valid:[integer indices],edit_valid:[integer indices],reasons:object}. Indices refer to proposal lists. Each array contains integers ONLY, not objects. Approve only candidates meeting all conditions. Components have independent eligibility."""
EDIT_REVIEW += "\nThis document has intentionally been counterfactually edited. Judge internal support and consistency in THIS edited text, not fidelity to the unedited real-world fact. A deliberate original/new difference is not a contradiction within the edited text."
REVIEW += "\nBefore deciding, explicitly audit numerical and temporal constraints: whenever a total is broken into subgroups, add the subgroup counts and compare with the edited total. Treat an exhaustive colon listing as a breakdown of that total, not permission to invent extra unmentioned participants. Check stated percentages, totals, durations, ages and anniversary dates. A source need not repeat the old numeral to constrain it. In reasons, give the relevant source quotation and arithmetic equality/inequality; then return the valid-index arrays. Do not mark a contradictory total valid just because the new numeral occurs in the edited text."
EDIT_REVIEW += "\nFirst audit constraints and return a consistency_checks array BEFORE the booleans. For each stated total with a breakdown, explicitly add the component counts and compare the sum to the claimed total; a colon listing is a breakdown, not permission to invent missing subgroups. Also check durations, ages, dates, proportions, negations and repeated assertions. Include relevant exact quotes and arithmetic in consistency_checks. If any equality fails or assertion conflicts, no_contradictions MUST be false even if the target answer string appears. Never invent extra facts to repair a conflict."
def parse(s):
 s=s.strip()
 if s.startswith('```'):s=s.split('\n',1)[1].rsplit('```',1)[0]
 return json.loads(s)
def hard_gran(g,text):
 import math
 assert g['question'] and g['fine_answer'] and g['coarse_answer'], 'Missing question or answer'
 assert g['evidence'] and g['evidence'] in text, 'Evidence quote is not a verbatim substring of the source'
 h=g['hierarchy'];assert h['type'] in ['quantity','date','location']
 assert len(g['broad_distractors'])==len(g['close_distractors'])==3
 for opts in [g['broad_distractors'],g['close_distractors']]:assert len({s.strip().casefold() for s in [g['fine_answer']]+opts})==4
 if h['type']=='quantity':
  lo=float(h['lower']);hi=float(h['upper']);assert lo>=10 and hi==10*lo and abs(math.log10(lo)-round(math.log10(lo)))<1e-8, 'Quantity lower must be a power of ten >=10; upper must be ten times lower'
 return True
def hard_edit(e,text):
 assert e['old'] and e['new'] and e['old']!=e['new'] and e['old'] in text and e['new'] not in text
 assert e['old_answer']!=e['new_answer'] and e['question'] and e['evidence'] in text
 assert len(e['unchanged'])==2 and len({q['question'] for q in e['unchanged']}|{e['question']})==3
 for q in e['unchanged']:assert q['answer'] and q['evidence'] and q['evidence'] in text
 return True
async def main():
 a=argparse.ArgumentParser();a.add_argument('--shard',type=int,required=True);args=a.parse_args();ds=['multifieldqa','fictionalqa'][args.shard]
 items=[json.loads(l) for l in (BASE/(ds+'-candidates.jsonl')).open()];tok=AutoTokenizer.from_pretrained(json.loads((ROOT/'reports/lift_teacher_preparation.json').read_text())['local_path'],local_files_only=True)
 client=AsyncOpenAI(base_url='http://127.0.0.1:8123/v1',api_key='local',timeout=1800,max_retries=1);sem=asyncio.Semaphore(4)
 async def call(instruction,payload,budget):
  messages=[{'role':'system','content':instruction},{'role':'user','content':json.dumps(payload,ensure_ascii=False)}];n=len(tok.apply_chat_template(messages,add_generation_prompt=True))
  if n+budget>32768:raise ValueError('full document plus annotation allowance exceeds context; no truncation')
  r=await client.chat.completions.create(model='pma-lift-teacher',messages=messages,temperature=0,max_tokens=budget)
  assert r.choices[0].finish_reason=='stop','incomplete JSON response'
  return {'raw':r.choices[0].message.content,'parsed':parse(r.choices[0].message.content),'usage':r.usage.model_dump(),'request_hash':digest(messages)}
 # Regression checks: a deliberate factual replacement is valid; collateral conflicts are not.
 calibration=[]
 for label,document,expected in [('valid','The study enrolled 1250 people. The lead researcher was Ada. The study took place in Paris.',True),('contradictory_total','The study enrolled 1250 people: 600 women and 650 men. The lead researcher was Ada. The study took place in Paris.',False)]:
  edit={'old':'1250','new':'1350','question':'How many people were enrolled?','old_answer':'1250','new_answer':'1350','evidence':'The study enrolled 1250 people','unchanged':[{'question':'Who was the lead researcher?','answer':'Ada','evidence':'The lead researcher was Ada.'},{'question':'Where did the study take place?','answer':'Paris','evidence':'The study took place in Paris.'}]}
  r=await call(REVIEW,{'document':document,'proposal':{'granularity':[],'edit':[edit]}},1800)
  edited=await call(EDIT_REVIEW,{'document':document.replace('1250','1350'),'target':{'question':edit['question'],'answer':'1350','old_answer':'1250'},'unchanged':edit['unchanged']},1200)
  v=edited['parsed'];approved=v.get('target_supported') is True and v.get('old_answer_incorrect') is True and v.get('no_contradictions') is True and v.get('unchanged_supported')==[True,True]
  calibration.append({'fixture':label,'expected':expected,'review':r,'edited_review':edited,'passed':((0 in r['parsed'].get('edit_valid',[]))==expected) and approved==expected})
 write_json(REP/('calibration-'+ds+'.json'),{'passed':all(x['passed'] for x in calibration),'fixtures':calibration},immutable=True)
 assert all(x['passed'] for x in calibration),'Counterfactual-review regression check failed'
 async def one(i,item):
  path=REP/'annotations'/ds/f'{i:04d}.json'
  if path.exists():return json.loads(path.read_text())
  async with sem:
   s=item['source'];prior=json.loads((PREVIOUS/'annotations'/ds/f'{i:04d}.json').read_text())
   r={'prior_record_sha256':file_hash(PREVIOUS/'annotations'/ds/f'{i:04d}.json'),'repair_reason':'Correct counterfactual-review specification and provide hard-check feedback; no inference outputs used','index':i,'dataset':ds,'source_id':s['source_id'],'source_hash':item['source_text_sha256'],'selected':dict(prior['selected']),'attempts':[],'validation':'automatic; human review pending','implementation_sha256':file_hash(__file__)}
   for attempt in range(3):
    if len(r['selected'])==2:break
    rec={'attempt':attempt}
    try:
     rec['proposal']=await call(AUTHOR,{'document':s['text'],'benchmark_questions':item['questions'],'already_completed_components':list(r['selected']),'previous_rejections':[{'review':x.get('review',{}).get('parsed',{}).get('reasons'),'hard_checks':x.get('rejections'),'error':x.get('exception')} for x in prior['attempts']+r['attempts']]},4500)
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
 print('Selection counts:',{k:len(v) for k,v in chosen.items()},'Only cells reaching 64 may launch.',flush=True)
if __name__=='__main__':asyncio.run(main())
