"""Literature-motivated controls on released FictionalQA and MuSiQue data."""
import collections,itertools,json,re,subprocess
from pathlib import Path
from dataclasses import asdict
import pyarrow.parquet as pq
from transformers import AutoTokenizer
from memory_study.core import *
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'manifests/robust_evals';SEED=20261119
CONDITIONS=['B','M0','P','W','C','O']
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text,path
 else:path.write_text(text)
def spans(text,value):return list(re.finditer(r'(?<!\w)'+re.escape(value)+r'(?!\w)',text,re.I))
def main():
 lock=json.loads((ROOT/'configs/released_fact_evals.datasets.lock.json').read_text());fp=Path(lock['fictionalqa']['local_path'])
 for name,sha in lock['fictionalqa']['files'].items():assert file_hash(fp/name)==sha
 prep=json.loads((ROOT/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
 sources=[s for s in map(json.loads,(ROOT/'manifests/released_fact_evals/sources.jsonl').read_text().splitlines()) if s['source_id'].startswith('rf-fictionalqa-')]
 originals=[q for q in map(json.loads,(ROOT/'manifests/released_fact_evals/evaluation.jsonl').read_text().splitlines()) if q['dataset']=='fictionalqa']
 questions=[q|{'question_id':q['question_id']+'--promptstudy','study_task':'prompt_robustness','forms':['official','memory_title','concise'],'read_variants':['generation','multiple_choice'],'original_question_id':q['question_id']} for q in originals]
 provenance=[{'source_id':s['source_id'],'study_task':'prompt_robustness','unchanged_released_source':True} for s in sources]
 docs=pq.read_table(fp/'fictions/train-00000-of-00001.parquet').to_pylist();qa={q['question_id']:q for q in pq.read_table(fp/'fict_qa/train-00000-of-00001.parquet').to_pylist()};mc=pq.read_table(fp/'gend_mcq_w_grades_03-01-26/train-00000-of-00001.parquet').to_pylist();by=collections.defaultdict(list)
 for q in mc:by[q['fiction_id']].append(q)
 parts=json.loads((ROOT/'manifests/natural_axes/selection.json').read_text())['partitions'];reserved=set(parts['dev_targets']+parts['dev_background']);eligible=collections.defaultdict(list);exclusions=collections.Counter()
 for d in docs:
  if d['event_id'] in reserved:exclusions['development_event']+=1;continue
  linked=by[d['fiction_id']];candidates=[]
  for q in linked:
   gold=q['target'];matches=spans(d['fiction'],gold)
   if not 1<=len(gold.split())<=5 or len(gold)<3 or len(matches)!=1:continue
   if any(gold.lower() in qa[x['question_id']]['question'].lower() for x in linked):continue
   if any(gold.lower() in x['target'].lower() or x['target'].lower() in gold.lower() for x in linked if x['question_id']!=q['question_id']):continue
   choices=[]
   for j,value in enumerate(q['topk_choices']):
    if j==q['target_idx'] or not 1<=len(value.split())<=5 or len(value)<3:continue
    if spans(d['fiction'],value) or gold.lower() in value.lower() or value.lower() in gold.lower():continue
    if bool(re.search(r'\d',value))!=bool(re.search(r'\d',gold)):continue
    if any(value.lower() in qa[x['question_id']]['question'].lower() or value.lower() in x['target'].lower() for x in linked):continue
    choices.append(j)
   if choices:candidates.append((q,sorted(choices,key=lambda j:digest([SEED,q['question_id'],j])),matches[0].span()))
  candidates.sort(key=lambda v:digest([SEED,'edit-order',v[0]['question_id']]))
  plan=None
  for triplet in itertools.combinations(candidates,3):
   for indices in itertools.product(*(x[1] for x in triplet)):
    values=[x[0]['topk_choices'][j] for x,j in zip(triplet,indices)]
    if len({v.lower() for v in values})!=3:continue
    if any(a.lower() in b.lower() for i,a in enumerate(values) for j,b in enumerate(values) if i!=j):continue
    trial=[dict(official_question_id=x[0]['question_id'],old=x[0]['target'],old_target_idx=x[0]['target_idx'],new=x[0]['topk_choices'][j],new_target_idx=j,start=x[2][0],end=x[2][1],official_fact=qa[x[0]['question_id']]['fict']) for x,j in zip(triplet,indices)]
    valid=True
    for version in [1,2,3]:
     changed_text=d['fiction']
     for edit in sorted(trial[:version],key=lambda e:-e['start']):changed_text=changed_text[:edit['start']]+edit['new']+changed_text[edit['end']:]
     if any(spans(changed_text,e['old']) or len(spans(changed_text,e['new']))!=1 for e in trial[:version]):valid=False;break
     if any(len(spans(changed_text,e['old']))!=1 for e in trial[version:]):valid=False;break
    if not valid:continue
    plan=trial;break
   if plan:break
  if plan:eligible[d['event_id']].append((d,plan))
  else:exclusions['fewer_than_three_disjoint_eligible_literal_edits']+=1
 assert len(eligible)>=64,('eligible events',len(eligible))
 events=sorted(eligible,key=lambda e:digest([SEED,'edit-event',e]))[:64];edit_plans=[]
 for event in events:
  d,plan=min(eligible[event],key=lambda x:digest([SEED,x[0]['fiction_id']]));family='robust-edit-'+d['fiction_id'];edit_plans.append(dict(event_id=event,fiction_id=d['fiction_id'],family_id=family,edits=plan))
  for version in range(4):
   text=d['fiction']
   for edit in sorted(plan[:version],key=lambda x:-x['start']):text=text[:edit['start']]+edit['new']+text[edit['end']:]
   sid=family+f'--edit{version}';s=asdict(SourceEpisode(sid,family,'test','Fictional document',text));sources.append(s)
   provenance.append(dict(source_id=sid,study_task='fictionalqa_edits',version=version,official_fiction_id=d['fiction_id'],event_id=event,source_tokens=len(tok.encode(text,add_special_tokens=False)),modified_spans=plan[:version]))
   changed={e['official_question_id']:e for e in plan[:version]}
   for q in sorted(by[d['fiction_id']],key=lambda q:q['question_id']):
    original=qa[q['question_id']];edit=changed.get(q['question_id']);idx=edit['new_target_idx'] if edit else q['target_idx'];gold=q['topk_choices'][idx]
    if edit:assert not spans(text,edit['old']) and len(spans(text,edit['new']))==1
    questions.append(dict(source_id=sid,family_id=family,question_id=sid+'::'+q['question_id'],split='test',dataset='fictionalqa',study_task='fictionalqa_edits',version=version,changed=bool(edit),question=original['question'],gold=gold,answers=[gold],old_gold=q['target'],old_target_idx=q['target_idx'],answer_type='fictional_fact',evidence='',max_new_tokens=64,official_question_id=q['question_id'],official_fiction_id=d['fiction_id'],event_id=event,mc_input=q['input'],options=q['topk_choices'],target_idx=idx,blind_sub_thresh_ex_dedup=False,forms=['official'],read_variants=['generation','multiple_choice'],paired_question_id=family+'::'+q['question_id']))
 # Author-released answerable/unanswerable pairs, preserving all20 paragraphs.
 mu_path=ROOT/'.cache/study_data/natural/musique/musique_full_v1.0_dev.jsonl';mu=list(map(json.loads,mu_path.read_text().splitlines()));pairs=collections.defaultdict(dict)
 for row in mu:pairs[row['id']][bool(row['answerable'])]=row
 assert all(set(v)=={False,True} for v in pairs.values())
 chosen=[];used_support=set();used_hops=set();mu_exclusions=collections.Counter()
 for hop_count,n in [(4,16),(3,16),(2,32)]:
  count=0
  for qid in sorted(pairs,key=lambda x:digest([SEED,'musique',x])):
   row=pairs[qid][True]
   if len(row['question_decomposition'])!=hop_count:continue
   support={digest([p['title'],p['paragraph_text']]) for p in row['paragraphs'] if p['is_supporting']};hop_ids={h['id'] for h in row['question_decomposition']}
   if support&used_support or hop_ids&used_hops:mu_exclusions['shared_support_or_singlehop']+=1;continue
   assert len(row['paragraphs'])==20 and pairs[qid][False]['question']==row['question']
   chosen.append(qid);used_support|=support;used_hops|=hop_ids;count+=1
   if count==n:break
  assert count==n,(hop_count,count)
 def serialize(paragraphs):return '\n\n'.join(p['title']+'\n'+p['paragraph_text'] for p in paragraphs)
 for qid in chosen:
  family='robust-musique-'+qid
  for answerable in [True,False]:
   row=pairs[qid][answerable];sid=family+('--answerable' if answerable else '--unanswerable');text=serialize(row['paragraphs']);s=asdict(SourceEpisode(sid,family,'test','MuSiQue document collection',text));sources.append(s)
   assert len(tok.encode(text,add_special_tokens=False))<30000
   provenance.append(dict(source_id=sid,study_task='musique',official_id=qid,official_split='dev',answerable=answerable,paragraph_count=20,source_tokens=len(tok.encode(text,add_special_tokens=False))))
   evidence=serialize([p for p in row['paragraphs'] if p['is_supporting']]) if answerable else ''
   common=dict(source_id=sid,family_id=family,split='test',dataset='musique',study_task='musique',official_id=qid,answerable=answerable,hops=len(row['question_decomposition']),question=row['question'],gold=row['answer'],answers=[row['answer']]+row['answer_aliases'],answer_type='natural_qa',evidence=evidence,max_new_tokens=64,blind_sub_thresh_ex_dedup=False)
   questions.append(common|dict(question_id=sid+'::main',probe='main',forms=['memory_title','longbench'],read_variants=['generation']))
   questions.append(common|dict(question_id=sid+'::sufficiency',probe='sufficiency',gold='Yes' if answerable else 'No',answers=['Yes' if answerable else 'No'],options=['Yes','No'],target_idx=0 if answerable else 1,forms=['sufficiency'],read_variants=['multiple_choice']))
   if answerable:
    paragraphs={p['idx']:p for p in row['paragraphs']};prior=[]
    for i,hop in enumerate(row['question_decomposition']):
     query=re.sub(r'#(\d+)',lambda m:prior[int(m.group(1))-1],hop['question']);assert not re.search(r'#\d',query)
     assert hop['paragraph_support_idx'] is not None
     questions.append(common|dict(question_id=sid+f'::atomic{i}',probe='atomic',hop_index=i,question=query,gold=hop['answer'],answers=[hop['answer']],evidence=serialize([paragraphs[hop['paragraph_support_idx']]]),forms=['memory_title','longbench'],read_variants=['generation'],oracle_resolved_subquestion=True,official_singlehop_id=hop['id']))
     prior.append(hop['answer'])
 assert len(sources)==448
 longbench=json.loads((ROOT/'third_party/longbench/LongBench/config/dataset2prompt.json').read_text())['musique']
 qmap=collections.defaultdict(list)
 for q in questions:qmap[q['source_id']].append(q)
 reads_count=collections.Counter();source_indices={};prompt_cache={}
 for offset in range(0,len(sources),8):
  ss=sources[offset:offset+8];path=OUT/'shards'/f'{offset//8:03d}';evals=[];reads=[]
  for source in ss:
   source_indices[source['source_id']]=offset//8
   for q in qmap[source['source_id']]:
    for form in q['forms']:
     eq=q|{'question_id':q['question_id']+'::'+form,'base_question_id':q['question_id'],'prompt_form':form};evals.append(eq)
     for condition in CONDITIONS:
      evidence=source['text'] if condition=='C' else q['evidence'] if condition=='O' else ''
      status='not_applicable' if condition=='O' and not evidence else 'scheduled'
      req=ReadRequest(eq['question_id'],q['question'],source['title'],evidence=evidence,max_new_tokens=q['max_new_tokens'])
      if form=='official':prompt=(('Evidence:\n'+evidence+'\n\n') if evidence else '')+q['mc_input']
      elif form=='memory_title':prompt=common_prompt(req)
      elif form=='concise':prompt=(('Evidence:\n'+evidence+'\n\n') if evidence else '')+'Give only the short answer, without an explanation.\nQuestion: '+q['question']+'\nAnswer:'
      elif form=='longbench':prompt=longbench.format(context=evidence,input=q['question'])
      else:prompt=(('Evidence:\n'+evidence+'\n\n') if evidence else '')+'Does the information in "'+source['title']+'" provide all the facts needed to answer this question? Judge the document information, not your knowledge from elsewhere.\nQuestion: '+q['question']+'\nAnswer Yes or No:'
      rendered=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=False,add_generation_prompt=True);ids=tok.encode(rendered,add_special_tokens=False)
      for variant in q['read_variants']:
       candidates=q['options'] if variant=='multiple_choice' else [q['gold']];cont=[]
       for answer in candidates:
        full=tok.encode(rendered+answer,add_special_tokens=False);assert full[:len(ids)]==ids;assert full[len(ids):];cont.append(full[len(ids):])
       assert len(ids)+max(q['max_new_tokens'],max(map(len,cont)))<=32768
       reads.append(dict(read_id=digest(['robust_evals_v1',eq['question_id'],condition,variant]),source_id=source['source_id'],family_id=source['family_id'],question_id=eq['question_id'],dataset=q['dataset'],variant=variant,condition=condition,request=asdict(req),prompt_token_ids=ids,continuation_token_ids=cont,status=status,evidence_hash=digest(evidence) if evidence else None,retrieval_spans=None,retrieval_budget=None,retriever=None));reads_count[status]+=1
  # Same condition/version, different independent document/question group.
  if offset<64:wrong={s['source_id']:ss[j^1]['source_id'] for j,s in enumerate(ss)}
  elif offset<320:wrong={s['source_id']:ss[j^4]['source_id'] for j,s in enumerate(ss)}
  else:wrong={s['source_id']:ss[j^2]['source_id'] for j,s in enumerate(ss)}
  assert all(s['family_id']!=next(x['family_id'] for x in ss if x['source_id']==wrong[s['source_id']]) for s in ss)
  for name,rows in [('sources',ss),('evaluation',evals),('reads',reads),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
  write_json(path/'wrong_sources.json',wrong,immutable=True)
  write_json(path/'config.json',dict(scope='robust_evals',shard=offset//8,source_count=8,conditions=CONDITIONS,source_manifest_hash=file_hash(path/'sources.jsonl'),evaluation_manifest_hash=file_hash(path/'evaluation.jsonl'),reads_manifest_hash=file_hash(path/'reads.jsonl'),wrong_sources_hash=file_hash(path/'wrong_sources.json'),scheduled_reads=sum(r['status']=='scheduled' for r in reads),all_rows=len(reads)),immutable=True)
  print('Sealed shard',offset//8,flush=True)
 for name,rows in [('sources',sources),('evaluation',questions),('provenance',provenance),('fictionalqa_edit_plans',edit_plans),('musique_official_records',[pairs[qid][a] for qid in chosen for a in [True,False]])]:freeze(OUT/(name+'.jsonl'),rows)
 write_json(OUT/'source_shards.json',source_indices,immutable=True)
 files=[mu_path,ROOT/'.cache/study_data/natural/musique/musique_v1.0.zip',ROOT/'third_party/musique/evaluate_v1.0.py',*sorted((ROOT/'third_party/musique/metrics').glob('*.py'))]
 write_json(ROOT/'configs/robust_evals.datasets.lock.json',{'fictionalqa_lock_sha256':file_hash(ROOT/'configs/released_fact_evals.datasets.lock.json'),'musique_author_repo':'https://github.com/stonybrooknlp/musique','musique_commit':subprocess.check_output(['git','-C',str(ROOT/'third_party/musique'),'rev-parse','HEAD'],text=True).strip(),'musique_author_download':'https://drive.google.com/file/d/1tGdADlNjWFaHLeZZGShh2IRcpO6Lv24h/view','files':{str(p.relative_to(ROOT)):file_hash(p) for p in files}},immutable=True)
 write_json(OUT/'selection.json',dict(seed=SEED,contexts=448,shards=56,counts=dict(reads_count),prompt_robustness={'documents':64,'questions':320,'forms':['official','memory_title','concise'],'readouts':['generation','multiple_choice'],'fully_crossed':True},fictionalqa_edits={'documents':64,'contexts':256,'questions_per_version':320,'versions':[0,1,2,3],'eligible_events':len(eligible),'structural_exclusions':dict(exclusions),'construction':'Local literal-span counterfactual edits, substituting an existing released distractor answer for a unique released answer span. All five original questions and all choices fixed. One, two or three declared spans change; full semantic coherence is not guaranteed by string checks. No model-based filtering; dev events excluded.'},musique={'question_groups':64,'contexts':128,'unique_main_questions':64,'answerability_queries':128,'atomic_questions':sum(len(pairs[qid][True]['question_decomposition']) for qid in chosen),'hops':{2:32,3:16,4:16},'official_split':'dev','selected_ids':chosen,'structural_exclusions':dict(mu_exclusions),'source_policy':'All20 released paragraphs retained in released order. No question, support flags, decompositions, or gold answers enter writers.','atomic_policy':'Use released subquestions with prior gold subanswers substituted into numbered references, only at read time. This isolates constituent recall; it is not a model-generated decomposition.','metrics':'Authors AnswerMetric and GroupAnswerSufficiencyMetric; separate likelihood-based Yes/No sufficiency read. No support-retrieval score claimed.'},analysis={'primary':'All prespecified examples, failure-inclusive. Do not select a best prompt or a model-correct subset as the main result.','conditional':'Report compositionality gap and edit success on initially-correct examples only as descriptive conditional results with denominators; zero denominator is undefined.','unit':'FictionalQA event or MuSiQue matched question group; support paragraphs and single-hop IDs disjoint across selected MuSiQue groups; distractors may repeat.','adaptivity':'These new experiments are motivated by earlier results; this is an exploratory analysis study, not a retrospectively preregistered confirmatory study.'}),immutable=True)
 print('SEALED robust_evals',len(sources),'sources',dict(reads_count),flush=True)
if __name__=='__main__':main()
