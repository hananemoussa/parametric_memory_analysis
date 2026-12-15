"""Frozen 64-family round: official natural assets and declared synthetic derivative."""
import json,tarfile,zipfile,urllib.request,concurrent.futures,collections
from pathlib import Path
from dataclasses import asdict,replace
from transformers import AutoTokenizer
from huggingface_hub import hf_hub_download
from memory_study.core import *
from memory_study.data.synthetic import assemble_records
root=Path(__file__).resolve().parents[1];out=root/'manifests/analysis_round1';out.mkdir(parents=True,exist_ok=True)
prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);seed=20261113
sources=[];evaluation=[];construction=[];excluded=[]
# Data preparation never imports a model or reads its predictions.
spec=prep['datasets']['pg19'];listing=Path(hf_hub_download(spec['repo_id'],revision=spec['revision'],repo_type='dataset',filename='data/validation_files.txt'))
dev=[json.loads(l) for l in (root/'manifests/synthetic_dev_construction.jsonl').read_text().splitlines()];dev_books={r['book_file'] for r in dev}
names=sorted([s for s in listing.read_text().splitlines() if s not in dev_books],key=lambda s:digest([seed,s]));cache=root/'.cache/study_data/pg19';cache.mkdir(parents=True,exist_ok=True)
def fetch(name):
 p=cache/Path(name).name
 if not p.exists():
  with urllib.request.urlopen('https://storage.googleapis.com/deepmind-gutenberg/'+name,timeout=120) as r:data=r.read(30*1024*1024)
  temp=p.with_suffix('.tmp');temp.write_bytes(data);temp.replace(p)
 return name,p
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:books=list(pool.map(fetch,names))
blocks=[];inventory=[]
for name,p in books:
 ids=tok.encode(p.read_text(),add_special_tokens=False);inventory.append({'book':name,'tokens':len(ids),'sha256':file_hash(p)});blocks.append((name,p,ids))
# Reserve disjoint haystack regions before selecting any results. Same region serves paired lengths.
total=sum(len(ids) for _,_,ids in blocks);reserve=min(132096,total//64);reserve=(reserve//1024)*1024
if reserve<16384:raise ValueError('PG19 validation corpus cannot supply 64 disjoint minimum haystacks')
write_json(root/'reports/round_pg19_inventory.json',{'total_tokens_excluding_dev_books':total,'reserved_tokens_per_family':reserve,'supports_128k_disjoint':reserve>=129024,'books':inventory,'note':'No dev books used. All families receive disjoint contiguous allocations from this pinned corpus stream. Longer variants requiring more text must be resolved explicitly, not repeated or truncated.'})
book_index=0;cursor=0
for i in range(64):
 collected=[];allocation=[];remaining=reserve
 while remaining:
  name,p,ids=blocks[book_index];take=min(remaining,len(ids)-cursor)
  collected.extend(ids[cursor:cursor+take]);allocation.append({'book':name,'sha256':file_hash(p),'token_start':cursor,'token_end':cursor+take});remaining-=take;cursor+=take
  if cursor==len(ids):book_index+=1;cursor=0
 sid=f'round1-synthetic-{i:03d}';hay=tok.decode(collected,skip_special_tokens=False);hpath=out/'haystacks'/f'{sid}.txt';hpath.parent.mkdir(parents=True,exist_ok=True)
 if hpath.exists():assert hpath.read_text()==hay
 else:hpath.write_text(hay)
 source,qs,entry=assemble_records(tok,hay,seed+100000+i,sid,4096);source=replace(source,split='test');sources.append(asdict(source))
 for q in qs:evaluation.append(q|{'split':'test','dataset':'synthetic','answers':[q['gold']],'max_new_tokens':64})
 construction.append(entry|{'source_id':sid,'family_id':sid,'haystack_path':str(hpath),'haystack_hash':file_hash(hpath),'reserved_tokens':reserve,'allocations':allocation,'dataset_revision':spec['revision'],'task_status':'our controlled record-recall derivative; not an unmodified official RULER task'})
print('synthetic64 prepared; reserved',reserve,'tokens/family',flush=True)
# Official QASPER test material. Exclude source-text overlap with every reserved natural dev source.
dev_sources=[json.loads(l)['source'] for l in (root/'manifests/natural_dev_candidates.jsonl').read_text().splitlines()];dev_hashes={digest(s['text']) for s in dev_sources};dev_ids={s['source_id'] for s in dev_sources}
pool=collections.defaultdict(list)
with tarfile.open(root/'.cache/study_data/natural/qasper-test-and-evaluator-v0.3.tgz') as z:
 member=next(m for m in z.getmembers() if m.name.endswith('.json') and 'test' in m.name);qasper=json.load(z.extractfile(member))
for oid,paper in qasper.items():
 pieces=[paper['title'],paper['abstract']]
 for section in paper['full_text']:pieces.extend([section['section_name']]+section['paragraphs'])
 pieces.extend(x['caption'] for x in paper.get('figures_and_tables',[]) if x.get('caption'))
 text='\n\n'.join(p for p in pieces if p);sid='qasper-'+oid;n=len(tok.encode(text,add_special_tokens=False));qs=[]
 if sid in dev_ids or digest(text) in dev_hashes:excluded.append({'id':sid,'reason':'reserved development overlap'});continue
 for q in paper['qas']:
  answers=[];ev=[];types=[];annotations=[x['answer'] for x in q['answers']]
  for ans in annotations:
   if ans['unanswerable']:continue
   if ans.get('extractive_spans'):value=', '.join(ans['extractive_spans']);kind='extractive'
   elif ans.get('free_form_answer'):value=ans['free_form_answer'];kind='abstractive'
   elif ans.get('yes_no') is not None:value='Yes' if ans['yes_no'] else 'No';kind='boolean'
   else:continue
   answers.append(value);types.append(kind);ev.extend(x for x in ans.get('evidence',[]) if x and x in text)
  if answers:qs.append({'question_id':q['question_id'],'question':q['question'],'answers':answers,'answer_type':'natural','annotation_types':types,'qasper_annotations':annotations,'evidence':'\n\n'.join(dict.fromkeys(ev)),'dataset':'qasper','max_new_tokens':512})
 if not qs:excluded.append({'id':sid,'reason':'no answerable questions'});continue
 pool['qasper'].append({'source':SourceEpisode(sid,sid,'test',paper['title'],text),'questions':sorted(qs,key=lambda q:digest(q['question_id']))[:4],'tokens':n,'official_id':oid})
lb=prep['datasets']['longbench'];p=Path(hf_hub_download(lb['repo_id'],revision=lb['revision'],repo_type='dataset',filename='data.zip'));seen=set()
with zipfile.ZipFile(p) as z:
 name=next(n for n in z.namelist() if n.endswith('multifieldqa_en.jsonl'));mf=[json.loads(l) for l in z.read(name).decode().splitlines()]
for i,row in enumerate(mf):
 text=row['context'];h=digest(text);sid='multifieldqa-'+h[:20]
 if h in seen or h in dev_hashes or sid in dev_ids:excluded.append({'id':sid,'reason':'duplicate or reserved development source'});continue
 seen.add(h);qs=[{'question_id':sid+'-q','question':row['input'],'answers':row['answers'],'answer_type':'natural','evidence':'','dataset':'multifieldqa','max_new_tokens':512}]
 pool['multifieldqa'].append({'source':SourceEpisode(sid,sid,'test','Document '+h[:12],text),'questions':qs,'tokens':len(tok.encode(text,add_special_tokens=False)),'official_id':row.get('_id',i)})
for task,items in pool.items():
 strata=collections.defaultdict(list)
 for row in items:strata[0 if row['tokens']<4096 else 1 if row['tokens']<8192 else 2 if row['tokens']<16384 else 3].append(row)
 for bucket in strata:strata[bucket].sort(key=lambda r:digest([seed,r['source'].source_id]))
 chosen=[]
 while len(chosen)<64:
  available=[b for b in sorted(strata) if strata[b]]
  if not available:raise ValueError(task+' has fewer than64 eligible sources')
  for b in available:
   if len(chosen)<64:chosen.append(strata[b].pop(0))
 # Sorting within selected set makes wrong-source controls similar in length; never changes selection.
 chosen.sort(key=lambda r:(r['tokens'],r['source'].source_id))
 for row in chosen:
  source=row['source'];sources.append(asdict(source));construction.append({'source_id':source.source_id,'family_id':source.family_id,'dataset':task,'source_tokens_without_special':row['tokens'],'official_id':row['official_id'],'source_sha256':source.source_hash})
  evaluation.extend(q|{'source_id':source.source_id,'family_id':source.family_id,'split':'test'} for q in row['questions'])
 print(task,64,'sources prepared',flush=True)
def frozen_lines(path,rows):
 content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==content,path
 else:temp=path.with_suffix('.tmp');temp.write_text(content);temp.replace(path)
for name,data in [('sources',sources),('evaluation',evaluation),('construction',construction)]:frozen_lines(out/(name+'.jsonl'),data)
shards=[]
for i in range(0,len(sources),8):
 ss=sources[i:i+8];sids={s['source_id'] for s in ss};path=out/'shards'/f'{i//8:03d}';path.mkdir(parents=True,exist_ok=True)
 frozen_lines(path/'sources.jsonl',ss);frozen_lines(path/'evaluation.jsonl',[q for q in evaluation if q['source_id'] in sids])
 # Adjacent length pairs for natural documents; same pair mapping for every method.
 wrong={}
 for j in range(0,len(ss),2):wrong[ss[j]['source_id']]=ss[j+1]['source_id'];wrong[ss[j+1]['source_id']]=ss[j]['source_id']
 write_json(path/'wrong_sources.json',wrong,immutable=True);shards.append({'index':i//8,'path':str(path),'source_ids':[s['source_id'] for s in ss],'sources_sha256':file_hash(path/'sources.jsonl'),'evaluation_sha256':file_hash(path/'evaluation.jsonl')})
write_json(out/'shards.json',shards,immutable=True);write_json(out/'selection.json',{'seed':seed,'source_count':len(sources),'question_count':len(evaluation),'n_per_dataset':64,'questions_per_dataset':dict(collections.Counter(q['dataset'] for q in evaluation)),'exclusions':excluded,'official_qasper_partition':'test','multifieldqa_partition':'hash-selected untouched public examples','natural_length_policy':'stratified selection without maximum-length exclusion; unavailable context reads explicitly marked','development_source_overlap':False,'model_score_access':False,'source_manifest_hash':file_hash(out/'sources.jsonl'),'evaluation_manifest_hash':file_hash(out/'evaluation.jsonl')},immutable=True)
print('DONE',len(sources),len(evaluation),flush=True)
