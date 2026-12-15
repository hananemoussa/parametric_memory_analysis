"""Declared local question/edit construction, separate from source-only memory writing.

Two model passes are an automatic screen, not independent human validation.
Every proposal, rejection and review is retained; no test predictions are read.
"""
import os,json,asyncio,time
from pathlib import Path
from openai import AsyncOpenAI
from transformers import AutoTokenizer
from six_axis_common import *
INSTRUCTION='''You are constructing evaluation annotations for an existing document. Return JSON only.
Do not change the document, invent source facts, paraphrase existing questions for transfer,
or use outside knowledge. Your JSON has these keys:
support: [{question_id, supported: boolean, evidence: exact document quote, reason}]
mc: [{question_id, distractors: [three plausible but false answers]}] for every supplied question.
granularity: [{coarse:{question,answer,evidence}, fine:{question,answer,evidence}}] (two pairs).
Each pair asks about the SAME source statement, first its broad claim or category,
then a precise detail (number, named entity, qualifier). Both must be unambiguous and
answerable from the document, not a comparison or multi-hop transfer question.
edits: exactly three {old,new,question,old_answer,new_answer,evidence,benchmark_question_id}.
Each old is an exact short contiguous factual span occurring once. new replaces that
span with a coherent counterfactual value of the same type. Choose independent facts.
At least the first edit must affect a supplied supported benchmark question; set
benchmark_question_id accordingly (null allowed for other edits). Match that question
verbatim if linked. For other edits add a direct factual question. Replacements must
not contradict other mentions or require other facts to change. Do not swap referents,
ambiguous pronouns, titles or entities mentioned throughout the document.
irrelevant_edit: {old,new,reason}: a different unique factual span with no effect on any
supplied or proposed question's answer. If the document cannot support a component,
return an empty list or null for it. Never fabricate an eligible example.
Evidence strings must quote the original document exactly. Answers should be concise.
All existing question_ids must be preserved. Do not infer facts merely from associations.'''
REVIEW='''Independently check this proposed benchmark annotation against the ORIGINAL document.
Return JSON with support_ok (list of supported question_ids), mc_ok (list of question_ids
whose four choices have exactly one defensible correct answer), granularity_ok
(list of valid pair indices), edits_ok (boolean), irrelevant_ok (boolean), reasons.
For granularity require same factual statement with broad versus precise recall,
not merely two unrelated questions. Check exact evidence and clear unique answers.
Also return factload_ok: pair indices whose fine question is answerable from its
quoted evidence ALONE, without the rest of the document or outside knowledge.
Reject an evidence passage with unresolved pronouns, missing entities or qualifiers
for this standalone test, even if the question is valid with the full document.
For edits mentally apply the literal replacements, cumulatively 1 then 2 then 3.
Check that every new answer follows from the resulting document, old answers no longer
apply, all other benchmark/added answers remain correct, and no other passage contradicts
the changes. Require the first edit to affect its linked benchmark question. Reject the
entire edit set if any case is ambiguous. Check irrelevant edit against ALL questions.
Do not approve unsupported facts. This is an adversarial review, not an instruction to agree.'''
def parse(s):
 s=s.strip()
 if s.startswith('```'):s=s.split('\n',1)[1].rsplit('```',1)[0]
 return json.loads(s)
async def main():
 ss,qq=originals();qmap=collections.defaultdict(list)
 for q in qq:qmap[q['source_id']].append(q)
 tok=AutoTokenizer.from_pretrained(json.loads((ROOT/'reports/lift_teacher_preparation.json').read_text())['local_path'],local_files_only=True)
 client=AsyncOpenAI(base_url='http://127.0.0.1:8123/v1',api_key='local',max_retries=1,timeout=1800)
 semaphore=asyncio.Semaphore(4)
 async def call(system,payload,max_tokens):
  msgs=[{'role':'system','content':system},{'role':'user','content':json.dumps(payload,ensure_ascii=False)}]
  n=len(tok.apply_chat_template(msgs,add_generation_prompt=True))
  if n+max_tokens>32768:raise ValueError(f'Full source plus annotation allowance exceeds 32768 tokens: {n}+{max_tokens}; no truncation')
  r=await client.chat.completions.create(model='pma-lift-teacher',messages=msgs,max_tokens=max_tokens,temperature=0)
  return dict(messages=msgs,raw=r.choices[0].message.content,finish_reason=r.choices[0].finish_reason,usage=r.usage.model_dump())
 async def one(s):
  dest=ROOT/'reports/six_axis/annotations'/f'{s["source_id"]}.json'
  if dest.exists():return
  async with semaphore:
   rec=dict(source_id=s['source_id'],source_hash=digest(s['text']),status='started',review='Qwen2.5-72B two-pass automatic screen; human review pending',job_id=os.environ.get('SLURM_JOB_ID'),code_sha256=file_hash(__file__),model=json.loads((ROOT/'configs/artifacts.lock.json').read_text())['models']['lift_teacher'])
   try:
    payload=dict(document=s['text'],questions=[dict(question_id=q['question_id'],question=q['question'],answers=q['answers'],options=q.get('options')) for q in qmap[s['source_id']]])
    rec['proposal_call']=await call(INSTRUCTION,payload,6000);proposal=parse(rec['proposal_call']['raw']);rec['proposal']=proposal
    assert rec['proposal_call']['finish_reason']=='stop','Truncated annotation'
    # Hard checks before semantic review. Do not silently repair malformed proposals.
    bad_pairs=[]
    for i,pair in enumerate(proposal.get('granularity',[])):
     try:
      assert set(pair)=={'coarse','fine'}
      for q in pair.values():assert q['evidence'] and q['evidence'] in s['text'] and q['answer'] and q['question']
     except (AssertionError,TypeError,KeyError):bad_pairs.append(i)
    edits=proposal.get('edits') or [];edits_hard_ok=True
    try:
     if edits:
      assert len(edits)==3 and len({e['old'] for e in edits})==3
      for e in edits:assert e['old']!=e['new'] and s['text'].count(e['old'])==1 and e['new'] not in s['text'] and e['evidence'] in s['text']
      assert all(a['old'] not in b['old'] and a['old'] not in b['new'] for a in edits for b in edits if a!=b)
      known={q['question_id']:q for q in qmap[s['source_id']]};assert edits[0]['benchmark_question_id'] in known
      assert edits[0]['question']==known[edits[0]['benchmark_question_id']]['question']
    except (AssertionError,KeyError,TypeError) as e:
     edits_hard_ok=False;rec['edit_structural_rejection']=str(e) or 'Literal edit constraints failed'
    ie=proposal.get('irrelevant_edit');irrelevant_hard_ok=True
    if ie:
     try:assert s['text'].count(ie['old'])==1 and ie['new'] not in s['text']
     except (AssertionError,TypeError,KeyError):irrelevant_hard_ok=False
    rec['review_call']=await call(REVIEW,payload|dict(proposal=proposal),2500)
    rec['review_result']=parse(rec['review_call']['raw']);assert rec['review_call']['finish_reason']=='stop'
    rec['review_result']['granularity_ok']=[i for i in rec['review_result'].get('granularity_ok',[]) if i not in bad_pairs]
    if not irrelevant_hard_ok:rec['review_result']['irrelevant_ok']=False
    if not edits_hard_ok:rec['review_result']['edits_ok']=False
    if rec['review_result'].get('edits_ok') is True:
     checks=[]
     for count in [1,2,3]:
      modified=s['text']
      for e in edits[:count]:modified=modified.replace(e['old'],e['new'])
      questions=[dict(question=q['question'],answer=q['gold']) for q in qmap[s['source_id']] if q['question_id'] in rec['review_result'].get('support_ok',[])]
      for j,e in enumerate(edits):
       questions=[q for q in questions if q['question']!=e['question']]
       questions.append(dict(question=e['question'],answer=e['new_answer'] if j<count else e['old_answer']))
      check=await call('Check this complete counterfactual document and proposed question-answer pairs. Return JSON {"all_supported":boolean,"no_contradictions":boolean,"reason":string}. Require every answer to be supported by the document and no internal contradiction about any changed fact. Reject ambiguity. Do not use outside knowledge.',dict(document=modified,questions=questions),1500)
      checks.append(check)
     rec['edited_document_reviews']=checks
     rec['review_result']['edits_ok']=all(c['finish_reason']=='stop' and parse(c['raw']).get('all_supported') is True and parse(c['raw']).get('no_contradictions') is True for c in checks)
    rec['status']='screened'
   except Exception as e:rec.update(status='excluded',reason=str(e))
   write_json(dest,rec,immutable=True);print(s['source_id'],rec['status'],flush=True)
 worker=int(os.environ.get('SLURM_ARRAY_TASK_ID','0'));await asyncio.gather(*(one(s) for i,s in enumerate(ss) if i%2==worker))
if __name__=='__main__':asyncio.run(main())
