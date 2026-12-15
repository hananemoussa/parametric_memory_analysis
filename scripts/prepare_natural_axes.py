"""Controlled packing of released documents; no generated facts or questions."""
import collections,json
from pathlib import Path
from dataclasses import asdict
import pyarrow.parquet as pq
from transformers import AutoTokenizer
from memory_study.core import SourceEpisode,ReadRequest,digest,file_hash,write_json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'manifests/natural_axes';SEED=20261118

def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text,path
 else:path.write_text(text)

def main():
 prep=json.loads((ROOT/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
 lock=json.loads((ROOT/'configs/released_fact_evals.datasets.lock.json').read_text());fp=Path(lock['fictionalqa']['local_path'])
 for name,sha in lock['fictionalqa']['files'].items():assert file_hash(fp/name)==sha
 docs=pq.read_table(fp/'fictions/train-00000-of-00001.parquet').to_pylist();questions={q['question_id']:q for q in pq.read_table(fp/'fict_qa/train-00000-of-00001.parquet').to_pylist()}
 mc=pq.read_table(fp/'gend_mcq_w_grades_03-01-26/train-00000-of-00001.parquet').to_pylist();by_doc=collections.defaultdict(list)
 for q in mc:by_doc[q['fiction_id']].append(q)
 original_sources={s['source_id']:s for s in map(json.loads,(ROOT/'manifests/released_fact_evals/sources.jsonl').read_text().splitlines()) if s['source_id'].startswith('rf-fictionalqa-')}
 original_q=[q for q in map(json.loads,(ROOT/'manifests/released_fact_evals/evaluation.jsonl').read_text().splitlines()) if q['dataset']=='fictionalqa']
 targets=list(original_sources.values());target_events=[s['family_id'].removeprefix('rf-fictionalqa-') for s in targets]
 remaining=sorted({d['event_id'] for d in docs}-set(target_events),key=lambda x:digest([SEED,'reserve',x]));assert len(remaining)==36
 partitions={'test_targets':target_events,'dev_targets':remaining[:8],'dev_background':remaining[8:16],'test_background':remaining[16:]}
 assert len(set(sum(partitions.values(),[])))==100
 sources=list(targets);evals=list(original_q);meta=[{'source_id':s['source_id'],'kind':'document','split':'test','target_document':s['source_id'],'tokens':len(tok.encode(s['text'],add_special_tokens=False))} for s in targets]
 event_source={event:s for event,s in zip(target_events,targets)}
 for group in ['dev_targets','dev_background','test_background']:
  for event in partitions[group]:
   d=min((d for d in docs if d['event_id']==event),key=lambda d:digest([SEED,d['fiction_id']]))
   sid='na-fictionalqa-'+d['fiction_id'];split='dev' if group.startswith('dev') else 'test';s=asdict(SourceEpisode(sid,'na-'+event,split,'Fictional document',d['fiction']))
   sources.append(s);event_source[event]=s;meta.append({'source_id':sid,'kind':'document','split':split,'target_document':sid,'tokens':len(tok.encode(s['text'],add_special_tokens=False))})
   for q in sorted(by_doc[d['fiction_id']],key=lambda q:q['question_id']):
    oq=questions[q['question_id']];assert q['target']==q['topk_choices'][q['target_idx']]==oq['natural_answer']
    evals.append(dict(source_id=sid,family_id=s['family_id'],question_id='na-'+q['question_id'],split=split,dataset='fictionalqa',question=oq['question'],gold=q['target'],answers=[q['target']],answer_type='fictional_fact',evidence='',max_new_tokens=64,official_question_id=q['question_id'],official_fiction_id=d['fiction_id'],event_id=event,mc_input=q['input'],options=q['topk_choices'],target_idx=q['target_idx'],blind_sub_thresh_ex_dedup=False))
 qmap=collections.defaultdict(list)
 for q in evals:qmap[q['source_id']].append(q)
 # Book text comes exclusively from the already approved official PG-19 corpus.
 hay=json.loads((ROOT/'manifests/analysis_round1/haystacks_extended.json').read_text())
 first=hay['families'];print('Haystack structure',type(first).__name__,flush=True)
 paths=[]
 for row in first.values() if isinstance(first,dict) else first:
  if isinstance(row,str):paths.append(row)
  else:
   paths.append(row.get('path') or row.get('haystack_path'))
 assert len(paths)>=64 and all(paths[:64]), 'Inspect approved haystack paths'
 backgrounds=[event_source[e] for e in partitions['test_background']]
 dev_backgrounds=[event_source[e] for e in partitions['dev_background']]
 groups=[]
 for split,events,bg in [('test',target_events,backgrounds),('dev',partitions['dev_targets'],dev_backgrounds)]:
  for index,event in enumerate(events):
   t=event_source[event];chosen=sorted(bg,key=lambda s:digest([SEED,t['source_id'],s['source_id']]))[:4]
   groups.append({'split':split,'index':index,'target':t['source_id'],'blocks':[t['source_id']]+[s['source_id'] for s in chosen[:3]],'replacement':chosen[3]['source_id'],'statistical_unit':'target event; distractor library shared within split'})
 testgroups={g['target']:g for g in groups if g['split']=='test'};smap={s['source_id']:s for s in sources}
 variants=collections.defaultdict(list)
 def add(target,kind,text,details):
  sid=target['source_id']+'--'+kind;s=asdict(SourceEpisode(sid,target['family_id'],'test',target['title'],text));variants[kind].append(s)
  meta.append(dict(source_id=sid,kind=kind,split='test',target_document=target['source_id'],tokens=len(tok.encode(text,add_special_tokens=False)),source_sha256=digest(text),**details))
  for q in qmap[target['source_id']]:evals.append(q|{'source_id':sid,'question_id':q['question_id']+'--'+kind})
 def pack(doc,book_ids,length,fraction,other=''):
  # Target document stays byte-identical and whole; only PG-19 edges are token sliced.
  doc_n=len(tok.encode(doc,add_special_tokens=False));other_n=len(tok.encode(other,add_special_tokens=False))
  available=length-doc_n-other_n-12;assert available>0
  before=min(int(length*fraction),available);after=available-before
  prefix=tok.decode(book_ids[:before],skip_special_tokens=True);suffix=tok.decode(book_ids[before:before+after],skip_special_tokens=True)
  text=prefix+'\n\n'+doc+'\n\n'+other+'\n\n'+suffix
  assert doc in text and text.count(doc)==1
  actual=len(tok.encode(text,add_special_tokens=False));assert abs(actual-length)<64,(length,actual)
  return text,{'requested_tokens':length,'actual_tokens':actual,'target_start_fraction':len(tok.encode(prefix,add_special_tokens=False))/actual,'target_document_sha256':digest(doc)}
 for i,t in enumerate(targets):
  book_path=Path(paths[i]);book=book_path.read_text();book_ids=tok.encode(book,add_special_tokens=False);assert len(book_ids)>=128000
  for length in [4096,16384,32000,64000,128000]:
   text,details=pack(t['text'],book_ids,length,.5);add(t,'length'+str(length),text,details|{'pg19_path':str(book_path),'pg19_sha256':file_hash(book_path),'document_count':1})
  for pos in [.1,.9]:
   text,details=pack(t['text'],book_ids,16384,pos);add(t,'position'+str(int(pos*100)),text,details|{'pg19_path':str(book_path),'document_count':1})
  ordered=sorted(backgrounds,key=lambda s:digest([SEED,t['source_id'],'load',s['source_id']]))
  for count in [4,16]:
   extra='\n\n'.join(s['text'] for s in ordered[:count-1]);text,details=pack(t['text'],book_ids,32000,.1,extra)
   # Matching load-one context has the same target start position as the other loads.
   add(t,'load'+str(count),text,details|{'pg19_path':str(book_path),'document_count':count,'additional_documents':[s['source_id'] for s in ordered[:count-1]]})
  text,details=pack(t['text'],book_ids,32000,.1);add(t,'load1',text,details|{'pg19_path':str(book_path),'document_count':1})
  original=next(s['text'] for s in variants['length4096'] if s['family_id']==t['family_id']);add(t,'identical',original,{'identical_to':t['source_id']+'--length4096','fresh_write':True})
  # Change only surrounding natural-language distractor text, retaining the target verbatim.
  alternate=book_ids[128000:]+book_ids[:128000]
  text,details=pack(t['text'],alternate,4096,.5);assert text!=original
  add(t,'irrelevant',text,details|{'pg19_path':str(book_path),'target_unchanged':True})
  g=testgroups[t['source_id']]
  for count in [2,4]:add(t,'combined'+str(count),'\n\n'.join(smap[sid]['text'] for sid in g['blocks'][:count]),{'documents':g['blocks'][:count]})
  ids=g['blocks'][:];ids[1]=g['replacement'];add(t,'replaced4','\n\n'.join(smap[sid]['text'] for sid in ids),{'documents':ids,'replaces_background_document':g['blocks'][1]})
  print('Packed',i+1,'/64',flush=True)
 # Ordering keeps each condition in contiguous groups and keeps base documents first.
 for kind,ss in variants.items():sources.extend(ss)
 assert len(sources)==len({s['source_id'] for s in sources})
 qmap=collections.defaultdict(list)
 for q in evals:qmap[q['source_id']].append(q)
 shard_index={};counts=collections.Counter();conditions=['B','M0','P','C']
 for offset in range(0,len(sources),4):
  ss=sources[offset:offset+4];path=OUT/'shards'/f'{offset//4:03d}';qq=[q for s in ss for q in qmap[s['source_id']]];reads=[]
  if (path/'config.json').exists():
   freeze(path/'sources.jsonl',ss);freeze(path/'evaluation.jsonl',qq)
   cfg=json.loads((path/'config.json').read_text());assert file_hash(path/'reads.jsonl')==cfg['reads_manifest_hash']
   counts.update(r['status'] for r in map(json.loads,(path/'reads.jsonl').read_text().splitlines()))
   for src in ss:shard_index[src['source_id']]=offset//4
   continue
  for s in ss:
   shard_index[s['source_id']]=offset//4
   for q in qmap[s['source_id']]:
    for c in conditions:
     evidence=s['text'] if c=='C' else '';known_unsupported=c=='C' and len(tok.encode(s['text'],add_special_tokens=False))>32768
     prompt=(('Evidence:\n'+evidence+'\n\n') if evidence and not known_unsupported else '')+q['mc_input']
     rendered=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=False,add_generation_prompt=True);ids=tok.encode(rendered,add_special_tokens=False)
     cont=[]
     for answer in q['options']:
      full=tok.encode(rendered+answer,add_special_tokens=False);assert full[:len(ids)]==ids;cont.append(full[len(ids):])
     status='scheduled' if not known_unsupported and len(ids)+max(64,max(map(len,cont)))<=32768 else 'unsupported';counts[status]+=1
     # Unsupported full-context inputs are counted, never silently truncated or scored zero.
     reads.append(dict(read_id=digest(['natural_axes_v1',q['question_id'],c]),source_id=s['source_id'],family_id=s['family_id'],question_id=q['question_id'],dataset='fictionalqa',variant='multiple_choice',condition=c,request=asdict(ReadRequest(q['question_id'],q['question'],s['title'],evidence='',max_new_tokens=64)),prompt_token_ids=ids if status=='scheduled' else [],continuation_token_ids=cont,status=status,evidence_hash=digest(evidence) if evidence else None,retrieval_spans=None,retrieval_budget=None,retriever=None))
  for name,rows in [('sources',ss),('evaluation',qq),('reads',reads),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
  write_json(path/'wrong_sources.json',{},immutable=True)
  write_json(path/'config.json',dict(scope='natural_axes',shard=offset//4,source_count=len(ss),conditions=conditions,source_manifest_hash=file_hash(path/'sources.jsonl'),evaluation_manifest_hash=file_hash(path/'evaluation.jsonl'),reads_manifest_hash=file_hash(path/'reads.jsonl'),wrong_sources_hash=file_hash(path/'wrong_sources.json'),scheduled_reads=sum(r['status']=='scheduled' for r in reads),all_rows=len(reads)),immutable=True)
 for name,rows in [('sources',sources),('evaluation',evals),('provenance',meta),('composition_groups',groups)]:freeze(OUT/(name+'.jsonl'),rows)
 write_json(OUT/'source_shards.json',shard_index,immutable=True)
 write_json(OUT/'selection.json',dict(seed=SEED,partitions=partitions,contexts=len(sources),shards=(len(sources)+3)//4,conditions=conditions,reads=dict(counts),target_documents=64,target_questions_per_setting=320,source_counts=dict(collections.Counter(m['kind'] for m in meta)),statistical_unit='64 distinct target events; shared background documents; paired bootstrap over targets',data_modifications='Local controlled packing of intact released FictionalQA documents in official PG-19 text, and concatenation of released documents. No invented facts, questions, answers or options. Token counts approximate, deviations under64 tokens recorded.',load_scope_change='1/4/16 documents, not32/128/512 exactly counted facts. No claim to have completed the original exact-fact-count test.',primary_metric='Official FictionalQA multiple-choice acc; character-normalized acc_norm secondary. All320 target questions retained; no model-correctness filtering.',adaptivity='Dataset selected after observing uninformative identifier scores and useful FictionalQA recall; new sweeps were frozen before their own results. Composition calibration uses8 disjoint dev events and8 disjoint background events.',reuse='First64 source documents exactly match already launched released_fact_evals; reuse their native writer caches and pending LIFT checkpoints.'),immutable=True)
 print('SEALED',len(sources),'sources',len(shard_index)//4,'shards',dict(counts),flush=True)
if __name__=='__main__':main()
