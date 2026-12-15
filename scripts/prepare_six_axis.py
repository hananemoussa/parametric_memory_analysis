"""Freeze released QA, identical-evidence retrieval, native scaling and piece composition."""
import json,collections,time
from dataclasses import asdict
from six_axis_common import *
from memory_study.retrieval.official_bm25 import OfficialBM25
from memory_study.retrieval.bm25 import chunks,lexical
from memory_study.retrieval.packing import pack_batched

def main():
 tok=tokenizer();ss,qq=originals();qmap=collections.defaultdict(list)
 for q in qq:qmap[q['source_id']].append(q)
 freeze(BASE/'original_sources.jsonl',ss);freeze(BASE/'original_questions.jsonl',qq)
 counts={};jobs=[];allnew={};timings=[]
 prior_cost=BASE/'retrieval_cost.jsonl'
 reusable_core=prior_cost.exists() and len(list((BASE/'core/shards').glob('*/config.json')))==48
 old_cost={r['source_id']:r for r in rows(prior_cost)} if reusable_core else {}
 for i in range(0,len(ss),4):
  sources=ss[i:i+4];questions=[];reads=[];wrong={}
  if reusable_core:
   path=BASE/'core/shards'/f'{i//4:04d}';cfg=json.loads((path/'config.json').read_text())
   assert rows(path/'sources.jsonl')==sources
   assert rows(path/'evaluation.jsonl')==sum([qmap[s['source_id']] for s in sources],[])
   for name,key in [('sources','source_manifest_hash'),('evaluation','evaluation_manifest_hash'),('reads','reads_manifest_hash')]:assert file_hash(path/(name+'.jsonl'))==cfg[key]
   timings.extend(old_cost[s['source_id']] for s in sources)
   continue
  for j,s in enumerate(sources):
   wrong[s['source_id']]=sources[j^1]['source_id'];assert s['family_id']!=sources[j^1]['family_id']
   assert s['text']!=sources[j^1]['text']
   t=time.perf_counter();ids=tok.encode(s['text'],add_special_tokens=False);cc=chunks(ids,tok,512,64);idx=OfficialBM25(cc,ROOT);build=time.perf_counter()-t
   retrieval=[]
   for q in qmap[s['source_id']]:
    questions.append(q);t=time.perf_counter();ranked=idx.search(q['question'])
    evidence,spans=pack_batched(ranked,ids,tok,1000);elapsed=time.perf_counter()-t
    assert len(tok.encode('Evidence:\n'+evidence,add_special_tokens=False))<=1024
    reads+=make_reads(tok,s,q,['B','P','W','C','R','H'],dict(text=evidence,spans=spans))
    retrieval.append({'question_id':q['question_id'],'seconds':elapsed,'evidence_hash':digest(evidence)})
   timings.append({'source_id':s['source_id'],'build_seconds':build,'source_text_bytes':len(s['text'].encode()),'index_storage_definition':'tokenized chunk text and offsets; Python resident object size not claimed','index_serialized_bytes':len(json.dumps([asdict(c) for c in cc]).encode()),'retrieval':retrieval})
  shard('core',i//4,sources,questions,reads,wrong)
 counts['core']=len(ss)//4
 cost_path=BASE/'retrieval_cost.jsonl'
 if cost_path.exists():
  old=rows(cost_path)
  assert [(r['source_id'],[(q['question_id'],q['evidence_hash']) for q in r['retrieval']]) for r in old]==[(r['source_id'],[(q['question_id'],q['evidence_hash']) for q in r['retrieval']]) for r in timings]
 else:freeze(cost_path,timings)
 # Fresh source identities force actual native writing, not a cached timing.
 # Text/title are unchanged; these are cost replicates, never substituted for originals.
 for i,s in enumerate(ss):
  v=source_variant(s,'cold-write-cost',s['text']);allnew[v['source_id']]=v
  qs=[q|dict(source_id=v['source_id'],question_id=q['question_id']+'--cold-write-cost',study_task='cold_writing_cost') for q in qmap[s['source_id']]]
  shard('coldwrite',i,[v],qs,sum([make_reads(tok,v,q,['P']) for q in qs],[]))
 counts['coldwrite']=len(ss)
 # Disjoint approved PG-19 text for distractors; original document bytes are intact.
 hay=json.loads((ROOT/'manifests/analysis_round1/haystacks_extended.json').read_text())['families']
 values=list(hay.values()) if isinstance(hay,dict) else hay
 paths=[v if isinstance(v,str) else v.get('path') or v.get('haystack_path') for v in values]
 books=[]
 for path in paths[:64]:
  book=Path(path).read_text()
  books.append(tok.encode(book,add_special_tokens=False))
 scaling=[]
 for k,s in enumerate(ss):
  for added,position in [(4096,.5),(12288,.5),(4096,0.),(4096,1.)]:
   b=books[k%64][:added];cut=int(added*position)
   text=tok.decode(b[:cut],skip_special_tokens=False)+'\n\n'+s['text']+'\n\n'+tok.decode(b[cut:],skip_special_tokens=False)
   v=source_variant(s,f'distractor{added}-position{position}',text);allnew[v['source_id']]=v
   qs=[q|dict(source_id=v['source_id'],question_id=q['question_id']+f'--{v["source_id"]}',study_task='scaling',added_distractor_tokens=added,evidence_position=position) for q in qmap[s['source_id']]]
   scaling.append((v,qs))
 for i in range(0,len(scaling),2):
  subset=scaling[i:i+2];shard('scaling',i//2,[x[0] for x in subset],sum([x[1] for x in subset],[]),sum([sum([make_reads(tok,s,q) for q in qs],[]) for s,qs in subset],[]))
 counts['scaling']=(len(scaling)+1)//2
 # Independent source blocks and matching native-combined controls.
 groups=[];write=[]
 for k,s in enumerate(ss):
  ds=qmap[s['source_id']][0]['dataset'];pool=[x for x in ss if x['source_id']!=s['source_id'] and qmap[x['source_id']][0]['dataset']==ds and x['family_id']!=s['family_id']]
  other=sorted(pool,key=lambda x:digest(['six_axis_distractors',s['source_id'],x['source_id']]))[:3]
  blocks=[s]+other;group=dict(index=len(groups),kind='distractors',dataset=ds,target=s['source_id'],blocks=[x['source_id'] for x in blocks],counts=[1,2,4],questions=qmap[s['source_id']],native={})
  for count in [2,4]:
   v=source_variant(s,'native-joined'+str(count),'\n\n'.join(x['text'] for x in blocks[:count]));allnew[v['source_id']]=v
   qs=[q|dict(source_id=v['source_id'],question_id=q['question_id']+'--'+v['source_id'],study_task='native_composition',block_count=count) for q in qmap[s['source_id']]]
   group['native'][str(count)]=v['source_id'];write.append((v,qs))
  groups.append(group)
 # Exactly the already selected 64 MuSiQue examples, split into required paragraphs.
 mu={r['id']:r for r in rows(ROOT/'.cache/study_data/natural/musique/musique_full_v1.0_dev.jsonl') if r['answerable']}
 selected=sorted({q['official_id'] for q in rows(ROOT/'manifests/robust_evals/evaluation.jsonl') if q['dataset']=='musique' and q['answerable']})
 assert len(selected)==64
 for qid in selected:
  r=mu[qid];support=[p for p in r['paragraphs'] if p['is_supporting']];family='six-musique-'+qid;blocks=[];qs=[];prior=[]
  import re
  for j,p in enumerate(support):
   v=asdict(SourceEpisode(family+'--piece'+str(j),family,'test',p['title'],p['title']+'\n'+p['paragraph_text']));blocks.append(v);allnew[v['source_id']]=v
  common=dict(source_id=family+'--combined',family_id=family,dataset='musique',split='test',study_task='cross_adapter',answer_type='natural',probe='main',question_id=family+'--main',question=r['question'],gold=r['answer'],answers=[r['answer']]+r['answer_aliases'])
  qs.append(common)
  for j,h in enumerate(r['question_decomposition']):
   query=re.sub(r'#(\d+)',lambda m:prior[int(m[1])-1],h['question']);prior.append(h['answer'])
   qs.append(common|dict(question_id=family+'--atomic'+str(j),question=query,gold=h['answer'],answers=[h['answer']],probe='atomic',oracle_resolved_subquestion=True))
  v=asdict(SourceEpisode(family+'--combined',family,'test','MuSiQue evidence','\n\n'.join(s['text'] for s in blocks)));allnew[v['source_id']]=v;write.append((v,qs))
  for b in blocks:write.append((b,[q|dict(source_id=b['source_id'],question_id=q['question_id']+'--'+b['source_id']) for q in qs]))
  groups.append(dict(index=len(groups),kind='musique',dataset='musique',target=v['source_id'],blocks=[s['source_id'] for s in blocks],counts=[len(blocks)],questions=qs,native={str(len(blocks)):v['source_id']},separation='Official supporting paragraphs; main and atomic questions also evaluated with each individual piece; annotation review must flag single-piece-solvable items.'))
 for i in range(0,len(write),2):
  subset=write[i:i+2];shard('pieces',i//2,[s for s,q in subset],sum([q for s,q in subset],[]),sum([sum([make_reads(tok,s,q) for q in qs],[]) for s,qs in subset],[]))
 counts['pieces']=(len(write)+1)//2
 freeze(BASE/'composition_groups.jsonl',groups)
 freeze(BASE/'new_sources.jsonl',list(allnew.values()))
 # Teacher inputs deliberately contain only SourceEpisode records.
 freeze(BASE/'sources.jsonl',ss+list(allnew.values()))
 write_json(BASE/'counts.json',counts,immutable=True)
 write_json(BASE/'protocol.json',dict(datasets=['qasper','multifieldqa','fictionalqa'],musique='composition only',n_documents_per_dataset=64,transfer=False,official_rank_bm25=True,scaling='native method; added book tokens, original context kept whole',composition='fixed scale 1; exact sum/concat, mean, official TIES density 0.2; no test selection; no rank compression',scoring='official metrics plus separately validated extraction/semantic adjudication; never gold containment accuracy',scope='local controlled derivatives of pinned released benchmarks'),immutable=True)
 print(counts,flush=True)
if __name__=='__main__':main()
