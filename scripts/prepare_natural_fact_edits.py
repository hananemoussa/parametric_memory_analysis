"""Explicit counterfactual interventions on unchanged released BioCite contexts/QA."""
import collections,json,re
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import SourceEpisode,ReadRequest,common_prompt,digest,file_hash,write_json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'manifests/natural_fact_edits';SEED=20261118
CONDITIONS=['B','M0','P','W','C','O']
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text,path
 else:path.write_text(text)
def attribute(question):
 patterns=[('birth_date',r'When was (.+) born\?'),('birth_city',r'Where was (.+) born\?'),('university',r'What university did (.+) attend\?'),('major',r"What was (.+)'s major\?"),('employer',r'Where does (.+) work\?'),('work_city',r'In what city does (.+) work\?')]
 for kind,pattern in patterns:
  match=re.fullmatch(pattern,question)
  if match:return kind,match.group(1)
 raise ValueError('Unrecognized released question: '+question)
def main():
 spec=json.loads((ROOT/'configs/released_fact_evals.datasets.lock.json').read_text())['biocite'];directory=Path(spec['local_path'])
 for name,h in spec['files'].items():assert file_hash(directory/name)==h
 docs={d['url']:d for d in map(json.loads,(directory/'pretrain/train.jsonl').open())}
 qa=collections.defaultdict(list);pools=collections.defaultdict(set)
 for index,row in enumerate(map(json.loads,(directory/'qa/qa_eval_out_of_domain.jsonl').open())):
  assert len(row['url'])==len(row['metadata'])==1
  question,answer=row['text'].split('\n');kind,person=attribute(question);pools[kind].add(answer)
  qa[row['url'][0]].append((index,row))
 eligible=[];exclusions=collections.Counter()
 for url,rows in qa.items():
  d=docs[url]
  if len(d['facts'])!=6 or len(rows)!=6:exclusions['not_six_facts_and_questions']+=1;continue
  if ' '.join(d['facts'])!=d['text']:exclusions['noncanonical_fact_join']+=1;continue
  if len(set(d['qa']))!=6 or set(d['qa'])!={q['text'] for _,q in rows}:exclusions['qa_mapping']+=1;continue
  answers=[q.split('\n')[1] for q in d['qa']]
  if any(d['text'].count(a)!=1 or fact.count(a)!=1 for a,fact in zip(answers,d['facts'])):exclusions['ambiguous_answer_span']+=1;continue
  pairs=[attribute(q.split('\n')[0]) for q in d['qa']]
  if len(set(pairs))!=6:exclusions['repeated_person_attribute']+=1;continue
  eligible.append(url)
 selected=sorted(eligible,key=lambda u:digest([SEED,'six-fact-biocite',u]))[:64];assert len(selected)==64
 prep=json.loads((ROOT/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
 plans=[];examples=[]
 for url in selected:
  d=docs[url];family='nfe-biocite-'+digest(url)[:16]
  order=sorted(range(6),key=lambda i:digest([SEED,url,i]))[:3];changes=[]
  for i in order:
   question,old=d['qa'][i].split('\n');kind,person=attribute(question)
   candidates=[v for v in sorted(pools[kind]) if v!=old and v not in d['text'] and v not in question and old not in v and v not in old and v not in [c['new_answer'] for c in changes]]
   new=min(candidates,key=lambda v:digest([SEED,url,i,v]))
   changed=d['facts'][i].replace(old,new);assert changed!=d['facts'][i]
   changes.append(dict(fact_index=i,attribute=kind,person=person,old_answer=old,new_answer=new,original_sentence=d['facts'][i],edited_sentence=changed))
  plans.append(dict(family_id=family,official_url=url,original_text=d['text'],original_facts=d['facts'],edit_order=order,changes=changes,official_question_rows={q['text']:i for i,q in qa[url]}))
  if len(examples)<3:examples.append({'original_context':d['text'],'changes':changes})
 sources=[];questions=[];ledger=[];reads=[]
 # Versions grouped separately so original jobs can finish before modified-context jobs.
 for count in range(4):
  for plan in plans:
   family=plan['family_id'];url=plan['official_url'];d=docs[url];sid=f'{family}--edit{count}';facts=list(d['facts']);by_index={c['fact_index']:c for c in plan['changes'][:count]}
   for i,c in by_index.items():facts[i]=c['edited_sentence']
   text=' '.join(facts);assert sum(a!=b for a,b in zip(facts,d['facts']))==count
   source=SourceEpisode(sid,family,'test','Biographical facts',text);sources.append(asdict(source))
   ledger.append(dict(source_id=sid,family_id=family,official_url=url,edit_count=count,changes=plan['changes'][:count],source_sha256=source.source_hash,source_tokens=len(tok.encode(text,add_special_tokens=False)),token_delta=len(tok.encode(text,add_special_tokens=False))-len(tok.encode(d['text'],add_special_tokens=False))))
   for i,qa_text in enumerate(d['qa']):
    question,old=qa_text.split('\n');gold=by_index[i]['new_answer'] if i in by_index else old;kind,person=attribute(question)
    row=dict(source_id=sid,family_id=family,question_id=f'{sid}-q{i}',paired_question_id=f'{family}-q{i}',split='test',dataset='biocite_natural_edits',question=question,gold=gold,answers=[gold],answer_type='biographical_fact',attribute=kind,person=person,evidence=facts[i],max_new_tokens=64,official_url=url,official_qa_row=plan['official_question_rows'][qa_text],fact_index=i,edit_count=count,changed=i in by_index,original_gold=old)
    questions.append(row)
    for condition in CONDITIONS:
     evidence=text if condition=='C' else facts[i] if condition=='O' else ''
     request=ReadRequest(row['question_id'],question,source.title,evidence=evidence,max_new_tokens=64)
     rendered=tok.apply_chat_template([{'role':'user','content':common_prompt(request)}],tokenize=False,add_generation_prompt=True);ids=tok.encode(rendered,add_special_tokens=False)
     suffixes=[]
     for answer in [gold]+([old] if i in by_index else []):
      full=tok.encode(rendered+answer,add_special_tokens=False);assert full[:len(ids)]==ids;suffixes.append(full[len(ids):]);assert suffixes[-1]
     assert len(ids)+max(64,max(map(len,suffixes)))<=32768
     reads.append(dict(read_id=digest(['natural_fact_edits_v1',row['question_id'],condition]),source_id=sid,family_id=family,question_id=row['question_id'],dataset=row['dataset'],variant='generation',condition=condition,request=asdict(request),prompt_token_ids=ids,continuation_token_ids=suffixes,status='scheduled',evidence_hash=digest(evidence) if evidence else None,retrieval_spans=None,retrieval_budget=None,retriever=None))
 for name,rows in [('sources',sources),('evaluation',questions),('edits',ledger),('edit_plans',plans)]:freeze(OUT/(name+'.jsonl'),rows)
 for offset in range(0,256,8):
  chosen=sources[offset:offset+8];ids={s['source_id'] for s in chosen};path=OUT/'shards'/f'{offset//8:03d}';rr=[r for r in reads if r['source_id'] in ids]
  for name,rows in [('sources',chosen),('evaluation',[q for q in questions if q['source_id'] in ids]),('reads',rr),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
  # Stable unrelated-context mapping across all four versions, independent of token deltas.
  wrong={s['source_id']:chosen[i^1]['source_id'] for i,s in enumerate(chosen)};write_json(path/'wrong_sources.json',wrong,immutable=True)
  cfg=dict(scope='natural_fact_edits',shard=offset//8,edit_count=offset//64,split='test',source_count=8,conditions=CONDITIONS,source_manifest_hash=file_hash(path/'sources.jsonl'),evaluation_manifest_hash=file_hash(path/'evaluation.jsonl'),reads_manifest_hash=file_hash(path/'reads.jsonl'),wrong_sources_hash=file_hash(path/'wrong_sources.json'),scheduled_reads=len(rr),all_rows=len(rr));write_json(path/'config.json',cfg,immutable=True)
 selection=dict(seed=SEED,dataset=spec,original_contexts=64,facts_and_questions_per_context=6,unique_questions=384,edit_counts=[0,1,2,3],context_versions=256,questions_per_version=384,edited_questions_by_version={'1':64,'2':128,'3':192},unchanged_questions_by_version={'1':320,'2':256,'3':192},read_rows_per_method=len(reads),shards=32,eligible_six_fact_contexts=len(eligible),structural_exclusions=dict(exclusions),conditions=CONDITIONS,edit_attribute_counts=dict(collections.Counter(c['attribute'] for p in plans for c in p['changes'])),source_token_range=[min(p['source_tokens'] for p in ledger),max(p['source_tokens'] for p in ledger)],token_delta_range=[min(p['token_delta'] for p in ledger),max(p['token_delta'] for p in ledger)],source_manifest_hash=file_hash(OUT/'sources.jsonl'),evaluation_manifest_hash=file_hash(OUT/'evaluation.jsonl'),edit_manifest_hash=file_hash(OUT/'edits.jsonl'),selection_policy='64 fixed-hash contexts with six released QA-mapped facts and unambiguous answer spans; no model results used for selection; 1/2/3 cumulative fact edits fixed before initial inference.',intervention='Locally edited versions of author-released BioCite. Replacement values drawn from released answers of the same attribute. Original contexts and all question wording unchanged. Changed answers and evidence updated explicitly. This is not an official BioCite edit benchmark.',evaluation='Independent fresh encoding from source-free state for each version, not incremental editing of an existing adapter. Report full sample plus initially correct subset with denominators. Unchanged facts report retained/lost/gained counts.',seed_repeat_families=[p['family_id'] for p in plans[:8]],optimizer_seeds=[42,43,44],seed_repeat_shards=[0,8,16,24])
 write_json(OUT/'selection.json',selection,immutable=True);write_json(OUT/'examples.json',examples,immutable=True)
 print(json.dumps({k:selection[k] for k in ['original_contexts','unique_questions','context_versions','read_rows_per_method','eligible_six_fact_contexts','structural_exclusions','edit_attribute_counts','source_token_range','token_delta_range']},indent=2));print(json.dumps(examples[0],indent=2))
if __name__=='__main__':main()
