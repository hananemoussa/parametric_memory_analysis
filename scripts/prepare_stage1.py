"""Prepare the plan's eight development episodes; no model-performance selection."""
import argparse,json,tarfile,urllib.request,zipfile,subprocess,collections
from pathlib import Path
from dataclasses import asdict
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.data.fixtures import derangement
p=argparse.ArgumentParser();p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve();prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);cache=root/'.cache/study_data/natural';cache.mkdir(parents=True,exist_ok=True)
def fetch(url,name):
 path=cache/name
 if not path.exists():
  with urllib.request.urlopen(url,timeout=180) as response:blob=response.read(300*1024*1024+1)
  if len(blob)>300*1024*1024:raise ValueError('Dataset download exceeds cap')
  temp=path.with_suffix('.tmp');temp.write_bytes(blob);temp.replace(path)
 return path
train_dev=fetch('https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz','qasper-train-dev-v0.3.tgz')
evaltar=fetch('https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-test-and-evaluator-v0.3.tgz','qasper-test-and-evaluator-v0.3.tgz')
with tarfile.open(train_dev) as archive:
 member=next(m for m in archive.getmembers() if m.name.endswith('qasper-dev-v0.3.json'));qasper=json.load(archive.extractfile(member))
# Extract only evaluator source, not hidden questions into writer inputs.
with tarfile.open(evaltar) as archive:
 evaluator_members=[m for m in archive.getmembers() if m.name.endswith('.py')]
 for m in evaluator_members:
  destination=root/'third_party/qasper_evaluator'/Path(m.name).name;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(archive.extractfile(m).read())
lb=prep['datasets']['longbench'];zpath=Path(hf_hub_download(lb['repo_id'],revision=lb['revision'],repo_type='dataset',filename='data.zip'))
with zipfile.ZipFile(zpath) as z:
 name=next(n for n in z.namelist() if n.endswith('/multifieldqa_en.jsonl') or n=='multifieldqa_en.jsonl');multifield=[json.loads(l) for l in z.read(name).decode().splitlines()]
# Freeze the official LongBench evaluator code at its resolved revision before use.
repo=root/'third_party/longbench'
if not (repo/'.git').exists():
 revision=subprocess.check_output(['git','ls-remote','https://github.com/THUDM/LongBench.git','HEAD'],text=True).split()[0]
 subprocess.run(['git','init',str(repo)],check=True,capture_output=True);subprocess.run(['git','-C',str(repo),'remote','add','origin','https://github.com/THUDM/LongBench.git'],check=True);subprocess.run(['git','-C',str(repo),'fetch','--depth','1','origin',revision],check=True);subprocess.run(['git','-C',str(repo),'checkout','--detach','FETCH_HEAD'],check=True)
revision=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
bytask=collections.defaultdict(list);exclusions=[]
for sid,paper in qasper.items():
 pieces=[paper['title'],paper['abstract']]
 for section in paper['full_text']:pieces.extend([section['section_name']]+section['paragraphs'])
 pieces.extend(x['caption'] for x in paper.get('figures_and_tables',[]) if x.get('caption'))
 text='\n\n'.join(x for x in pieces if x);count=len(tok.encode(text,add_special_tokens=False));questions=[]
 for q in paper['qas']:
  annotations=[x['answer'] for x in q['answers']];answers=[];evidence=[];types=[]
  for ans in annotations:
   if ans['unanswerable']:continue
   if ans.get('extractive_spans'):value=', '.join(ans['extractive_spans']);kind='extractive'
   elif ans.get('free_form_answer'):value=ans['free_form_answer'];kind='abstractive'
   elif ans.get('yes_no') is not None:value='Yes' if ans['yes_no'] else 'No';kind='boolean'
   else:continue
   answers.append(value);types.append(kind);evidence.extend(e for e in ans.get('evidence',[]) if e and e in text)
  if answers:questions.append({'question_id':q['question_id'],'question':q['question'],'answers':answers,'answer_type':'natural','annotation_types':types,'qasper_annotations':annotations,'evidence':'\n\n'.join(dict.fromkeys(evidence)),'dataset':'qasper','max_new_tokens':512})
 if not questions or not 512<=count<=16000:
  exclusions.append({'dataset':'qasper','id':sid,'tokens':count,'reason':'source-length eligibility or no answerable questions'});continue
 sid='qasper-'+sid;bytask['qasper'].append({'source':SourceEpisode(sid,sid,'dev',paper['title'],text),'questions':sorted(questions,key=lambda q:digest(q['question_id']))[:4],'tokens':count,'official_id':sid.removeprefix('qasper-')})
seen=set()
for i,item in enumerate(multifield):
 text=item['context'];family=digest(text);count=len(tok.encode(text,add_special_tokens=False))
 if family in seen:continue
 seen.add(family)
 if not 512<=count<=16000:
  exclusions.append({'dataset':'multifieldqa','id':item.get('_id',i),'tokens':count,'reason':'source-length eligibility'});continue
 sid='multifieldqa-'+family[:20];bytask['multifieldqa'].append({'source':SourceEpisode(sid,sid,'dev','Document '+family[:12],text),'questions':[{'question_id':sid+'-q','question':item['input'],'answers':item['answers'],'answer_type':'natural','evidence':'','dataset':'multifieldqa','max_new_tokens':512}],'tokens':count,'official_id':item.get('_id',i)})
natural=[];selection=[]
for task,pool in bytask.items():
 bins=collections.defaultdict(list)
 for row in pool:bins[0 if row['tokens']<4096 else 1 if row['tokens']<8192 else 2].append(row)
 for bucket in bins:bins[bucket].sort(key=lambda r:digest({'seed':20261113,'id':r['source'].source_id}))
 dev=[]
 while len(dev)<8:
  changed=False
  for bucket in [1,0,2]:
   if bins[bucket] and len(dev)<8:dev.append(bins[bucket].pop(0));changed=True
  if not changed:raise ValueError('Not enough dev sources')
 # Select two members of the same broad length stratum for the W pairing.
 pairs=[(a,b) for n,a in enumerate(dev) for b in dev[n+1:] if (a['tokens']//4096)==(b['tokens']//4096)]
 first,second=min(pairs,key=lambda pair:(abs(pair[0]['tokens']-pair[1]['tokens']),digest([r['source'].source_id for r in pair])))
 selection.extend([first,second]);natural.extend(dev)
chosen=json.loads((root/'manifests/stage1_synthetic_selection.json').read_text())['source_ids']
sources=[json.loads(l) for l in (root/'manifests/synthetic_dev_sources.jsonl').read_text().splitlines() if json.loads(l)['source_id'] in chosen]
questions=[json.loads(l)|{'dataset':'synthetic','answers':[json.loads(l)['gold']],'max_new_tokens':64} for l in (root/'manifests/synthetic_dev_evaluation.jsonl').read_text().splitlines() if json.loads(l)['source_id'] in chosen]
wrong=derangement(chosen)
for task in bytask:
 pair=[r for r in selection if r in bytask[task]];wrong.update(derangement([r['source'].source_id for r in pair]))
for row in selection:
 s=row['source'];sources.append(asdict(s))
 for q in row['questions']:questions.append(q|{'source_id':s.source_id,'family_id':s.family_id,'split':'dev'})
if len(sources)!=8:raise ValueError('Expected the eight-source Stage 1 manifest')
for name,rows in [('stage1_sources.jsonl',sources),('stage1_evaluation.jsonl',questions),('natural_dev_candidates.jsonl',[{'source':asdict(r['source']),'tokens':r['tokens'],'official_id':r['official_id'],'selected_for_stage1':r in selection} for r in natural])]:
 path=root/'manifests'/name;content=''.join(json.dumps(x,sort_keys=True)+'\n' for x in rows)
 if path.exists() and path.read_text()!=content:raise ValueError('Frozen Stage 1 manifest changed')
 path.write_text(content)
write_json(root/'manifests/stage1_wrong_sources.json',wrong,immutable=True)
write_json(root/'configs/datasets.lock.json',{'qasper':{'dataset_revision':prep['datasets']['qasper']['revision'],'train_dev_url':'https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz','archive_sha256':file_hash(train_dev),'evaluator_archive_sha256':file_hash(evaltar),'evaluator_files':{str(p.relative_to(root)):file_hash(p) for p in (root/'third_party/qasper_evaluator').glob('*.py')}},'multifieldqa':{'repo_id':lb['repo_id'],'revision':lb['revision'],'archive_sha256':file_hash(zpath),'official_code_revision':revision}},immutable=True)
report={'status':'prepared','source_count':8,'questions':len(questions),'questions_per_dataset':dict(collections.Counter(q['dataset'] for q in questions)),'sources':[{'source_id':s['source_id'],'tokens':len(tok.encode(s['text'],add_special_tokens=False))} for s in sources],'source_hash':file_hash(root/'manifests/stage1_sources.jsonl'),'evaluation_hash':file_hash(root/'manifests/stage1_evaluation.jsonl'),'exclusions':exclusions,'selection':'hash-ranked eight dev candidates within source-length strata per benchmark; two same-stratum closest-length dev candidates per natural benchmark, independent of scores','exposure':'Upstream training-family metadata audited; exact/near overlap with unreleased writer examples unknown. No unseen-source claim. QASPER source includes title, abstract, sections, paragraph text and caption text.'}
write_json(root/'reports/stage1_preparation.json',report);print(json.dumps({k:v for k,v in report.items() if k!='exclusions'},indent=2))
