"""Source-reusing two-fact transfer and answerability probes; no new memory writes."""
import json,random,string,re,tarfile,shutil,collections
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.data.fixtures import make_records
root=Path(__file__).resolve().parents[1];base=root/'manifests/analysis_round1';out=base/'read_extensions';prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
with tarfile.open(root/'.cache/study_data/natural/qasper-test-and-evaluator-v0.3.tgz') as z:
 member=next(m for m in z.getmembers() if m.name.endswith('.json') and 'test' in m.name);papers=json.load(z.extractfile(member))
all_questions=[]
for shard in range(16):
 path=out/'shards'/f'{shard:03d}';path.mkdir(parents=True,exist_ok=True);sourcepath=base/'shards'/f'{shard:03d}';ss=list(map(json.loads,(sourcepath/'sources.jsonl').read_text().splitlines()));primary=list(map(json.loads,(sourcepath/'evaluation.jsonl').read_text().splitlines()));qs=[]
 for s in ss:
  sid=s['source_id']
  if sid.startswith('round1-synthetic-'):
   records=make_records(20261113+100000+int(sid.rsplit('-',1)[1]),32);anchors=[1,5,9,13,17,21,25,29]
   # Four predeclared comparisons use the same eight anchor facts.
   for i,(left,right) in enumerate(zip(anchors[::2],anchors[1::2])):
    a,b=records[left],records[right];gold=a['key'] if int(a['suffix'])>int(b['suffix']) else b['key']
    qs.append({'source_id':sid,'family_id':sid,'question_id':sid+f'-compare-{i}','dataset':'synthetic_transfer','answer_type':'identifier','question':f"Compare the six-digit numeric suffixes of the values for registry entries {a['key']} and {b['key']}. Which entry has the larger suffix? Return only its12-character identifier.",'gold':gold,'answers':[gold],'evidence':a['sentence']+'\n'+b['sentence'],'max_new_tokens':64})
   rng=random.Random(digest([sid,'absent-keys']));keys=[]
   while len(keys)<8:
    key=''.join(rng.choices(string.ascii_uppercase+string.digits,k=12))
    if key not in s['text'] and key not in keys:keys.append(key)
   for i,key in enumerate(keys):qs.append({'source_id':sid,'family_id':sid,'question_id':sid+f'-absent-{i}','dataset':'answerability','answer_type':'absent','question':f'What is the complete assigned value for registry entry {key}?','gold':'Unanswerable','answers':['Unanswerable'],'evidence':'','max_new_tokens':64,'key_verified_absent':True})
   for q in primary:
    if q['source_id']==sid and q['answer_type']=='value':qs.append(q|{'question_id':q['question_id']+'-answerability','dataset':'answerability','answer_type':'present_value'})
  else:
   for q in primary:
    if q['source_id']==sid:qs.append(q|{'question_id':q['question_id']+'-answerability','dataset':'answerability','answer_type':'present_natural'})
   paper=papers[sid.removeprefix('qasper-')];eligible=[q for q in paper['qas'] if q['answers'] and all(x['answer']['unanswerable'] for x in q['answers'])]
   for q in sorted(eligible,key=lambda q:digest(q['question_id']))[:4]:qs.append({'source_id':sid,'family_id':sid,'question_id':q['question_id']+'-answerability','dataset':'answerability','answer_type':'absent','question':q['question'],'gold':'Unanswerable','answers':['Unanswerable'],'evidence':'','max_new_tokens':512,'qasper_annotations':[x['answer'] for x in q['answers']]})
 reads=[];sources={s['source_id']:s for s in ss}
 for q in qs:
  question=q['question']+('\nIf the source does not supply the answer, respond Unanswerable. Otherwise give a concise answer.' if q['dataset']=='answerability' else '')
  for c in ['M0','P','C','O']:
   ev=sources[q['source_id']]['text'] if c=='C' else q.get('evidence','') if c=='O' else '';req=ReadRequest(q['question_id'],question,sources[q['source_id']]['title'],evidence=ev,max_new_tokens=q['max_new_tokens']);ids=tok.apply_chat_template([{'role':'user','content':common_prompt(req)}],tokenize=True,add_generation_prompt=True)
   reads.append({'read_id':digest([q['question_id'],c]),'source_id':q['source_id'],'family_id':q['family_id'],'question_id':q['question_id'],'dataset':q['dataset'],'variant':'generation','condition':c,'request':asdict(req),'prompt_token_ids':ids,'status':'not_applicable' if c=='O' and not ev else 'unsupported' if len(ids)+req.max_new_tokens>32768 else 'scheduled','evidence_hash':digest(ev) if ev else None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None})
 for name in ['sources.jsonl','wrong_sources.json']:shutil.copyfile(sourcepath/name,path/name)
 for name,rows in [('evaluation.jsonl',qs),('reads.jsonl',reads),('choice_gold.jsonl',[])]:
  content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
  if (path/name).exists():assert (path/name).read_text()==content
  else:(path/name).write_text(content)
 write_json(path/'config.json',{'scope':'analysis_round1_read_extensions','shard':shard,'source_count':len(ss),'conditions':['M0','P','C','O'],'source_manifest_hash':file_hash(path/'sources.jsonl'),'evaluation_manifest_hash':file_hash(path/'evaluation.jsonl'),'reads_manifest_hash':file_hash(path/'reads.jsonl'),'scheduled_reads':sum(r['status']=='scheduled' for r in reads),'all_rows':len(reads),'statuses':dict(collections.Counter(r['status'] for r in reads))},immutable=True);all_questions.extend(qs)
write_json(out/'selection.json',{'source_memory_reuse':True,'question_count':len(all_questions),'counts':dict(collections.Counter(q['answer_type'] for q in all_questions)),'source_families_by_type':{kind:len({q['family_id'] for q in all_questions if q['answer_type']==kind}) for kind in {q['answer_type'] for q in all_questions}},'answerability_metric':'Explicit lexical abstention recognition; not calibrated uncertainty. No confidence threshold or risk-coverage claim. QASPER absent requires unanimous public unanswerable annotations.'},immutable=True)
print('SEALED',len(all_questions),'read-only extension questions',flush=True)
