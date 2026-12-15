"""Released-document candidate pool; no model predictions used for selection."""
import json,collections,tarfile,zipfile
from pathlib import Path
from dataclasses import asdict
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
from six_axis_common import originals,ROOT,freeze
from memory_study.core import SourceEpisode,digest,file_hash,write_json
BASE=ROOT/'manifests/priority_v2_remaining';BASE.mkdir(parents=True,exist_ok=True)
ss,qq=originals();qmap=collections.defaultdict(list)
for q in qq:qmap[q['source_id']].append({'question_id':q['question_id'],'question':q['question'],'answers':q['answers']})
pool=collections.defaultdict(list);seen=set();families=set()
def add(ds,s,qs,original=False):
 h=digest(s['text'])
 if h in seen or (ds,s['family_id']) in families:return
 seen.add(h);families.add((ds,s['family_id']));pool[ds].append({'dataset':ds,'source':s,'questions':qs,'existing_document':original,'source_text_sha256':SourceEpisode(**s).source_hash})
for s in ss:add(next(q['dataset'] for q in qq if q['source_id']==s['source_id']),s,qmap[s['source_id']],True)
dev=[json.loads(l)['source'] for l in (ROOT/'manifests/natural_dev_candidates.jsonl').open()];devhash={digest(s['text']) for s in dev}
with tarfile.open(ROOT/'.cache/study_data/natural/qasper-test-and-evaluator-v0.3.tgz') as z:
 papers=json.load(z.extractfile(next(m for m in z.getmembers() if m.name.endswith('.json') and 'test' in m.name)))
for oid,p in sorted(papers.items(),key=lambda x:digest(['priority_v2_remaining',x[0]])):
 parts=[p['title'],p['abstract']]
 for sec in p['full_text']:parts.extend([sec['section_name']]+sec['paragraphs'])
 parts.extend(x['caption'] for x in p.get('figures_and_tables',[]) if x.get('caption'));text='\n\n'.join(x for x in parts if x)
 if digest(text) in devhash:continue
 qs=[]
 for q in p['qas']:
  aa=[]
  for x in q['answers']:
   a=x['answer']
   if a['unanswerable']:continue
   val=', '.join(a['extractive_spans']) if a.get('extractive_spans') else a.get('free_form_answer') or ('Yes' if a['yes_no'] else 'No') if a.get('yes_no') is not None or a.get('free_form_answer') or a.get('extractive_spans') else None
   if val:aa.append(val)
  if aa:qs.append({'question_id':q['question_id'],'question':q['question'],'answers':aa})
 sid='qasper-'+oid;add('qasper',asdict(SourceEpisode(sid,sid,'test',p['title'],text)),qs)
prep=json.loads((ROOT/'reports/artifact_preparation.json').read_text());lb=prep['datasets']['longbench'];path=hf_hub_download(lb['repo_id'],revision=lb['revision'],repo_type='dataset',filename='data.zip',local_files_only=True)
with zipfile.ZipFile(path) as z:mf=[json.loads(l) for l in z.read(next(n for n in z.namelist() if n.endswith('multifieldqa_en.jsonl'))).decode().splitlines()]
for r in sorted(mf,key=lambda r:digest(['priority_v2_remaining',r['context']])):
 text=r['context'];h=digest(text)
 if h in devhash:continue
 sid='multifieldqa-'+h[:20];add('multifieldqa',asdict(SourceEpisode(sid,sid,'test','Document '+h[:12],text)),[{'question_id':sid+'-q','question':r['input'],'answers':r['answers']}])
lock=json.loads((ROOT/'configs/released_fact_evals.datasets.lock.json').read_text());fp=Path(lock['fictionalqa']['local_path']);docs=pq.read_table(fp/'fictions/train-00000-of-00001.parquet').to_pylist();fq=pq.read_table(fp/'fict_qa/train-00000-of-00001.parquet').to_pylist();bydoc=collections.defaultdict(list)
for q in fq:bydoc[q['fiction_id']].append({'question_id':'rf-'+q['question_id'],'question':q['question'],'answers':[q['natural_answer']]})
for d in sorted(docs,key=lambda d:digest(['priority_v2_remaining',d['event_id'],d['fiction_id']])):
 sid='rf-fictionalqa-'+d['fiction_id'];add('fictionalqa',asdict(SourceEpisode(sid,'rf-fictionalqa-'+d['event_id'],'test','Fictional document',d['fiction'])),bydoc[d['fiction_id']])
for ds,items in pool.items():
 original=[r for r in items if r['existing_document']];reserve=[r for r in items if not r['existing_document']];items=original+reserve[:192]
 freeze(BASE/(ds+'-candidates.jsonl'),items);print(ds,len(items),'existing',len(original))
write_json(BASE/'protocol.json',{'version':2,'target_documents_per_benchmark_per_axis':64,'max_candidates_per_benchmark':256,'annotation_attempts_per_document':3,'selection':'existing 64 first, then fixed-hash released reserve documents; independent eligibility for each axis; no prediction-based selection','granularity':'one fact, one generated response, nested coarse/fine correctness; additional 4-way broad/close distractor recognition','sensitivity':'exactly one independent factual change; one target and two unaffected questions; original, edited and same-text-write controls','lift_seeds':[42,43,44],'lift_seed_intervention':'same native recipe and source-derived QA cache; only training/data seeds differ; cached teacher randomness is not estimated','annotations':'local automatic construction and review; human validation pending','scoring':'answer-content correctness, not token F1; per-document pairing and bootstrap; failures separated from inference correctness','source_only_writer':True,'data_lock_sha256':file_hash(ROOT/'configs/artifacts.lock.json')},immutable=True)
