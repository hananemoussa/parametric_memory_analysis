"""Post-selection overlap audit of pinned readable official GA SFT/MetaICL releases.
Never removes sources or changes evaluation. Pretraining exposure remains unknown.
"""
import json,re,hashlib,collections,os
from pathlib import Path
from huggingface_hub import hf_hub_download
from memory_study.core import digest,file_hash,write_json
root=Path(__file__).resolve().parents[1];inventory=json.loads((root/'configs/ga_training_data_inventory.json').read_text());files=[f for f in inventory['files'] if f['path'].endswith('.jsonl') and f['path'].split('/')[0]=='sft'];files.sort(key=lambda x:(not x['path'].startswith('sft/'),x['path']))
ss=[s for s in map(json.loads,(root/'manifests/analysis_round1/sources.jsonl').read_text().splitlines()) if not s['source_id'].startswith('round1-synthetic')];assert len(ss)==128
normalize=lambda text:re.findall(r'\w+',text.lower());anchors=collections.defaultdict(list);exact=collections.defaultdict(list)
for s in ss:
 words=normalize(s['text']);exact[digest(words)].append(s['source_id'])
 starts=sorted({int(i*max(0,len(words)-64)/15) for i in range(16)})
 for k,start in enumerate(starts):
  shingle=tuple(words[start:start+64])
  if len(shingle)==64:anchors[shingle[:8]].append((s['source_id'],k,shingle))
cache=root/'work/analysis_round1/exposure_audit';cache.mkdir(parents=True,exist_ok=True);report={'status':'running','job_id':os.environ.get('SLURM_JOB_ID'),'revision':inventory['revision'],'files_planned':len(files),'scope':'Released readable sft/sft-v4.jsonl, including its decoded MetaICL component. The910MetaICL auxiliary .jsonl files are actually torch-serialized Llama2 tokens per official preparation code, and are excluded rather than decoded with an assumed tokenizer.','source_count':len(ss),'selection_changes_permitted':False};status=root/'reports/ga_exposure_audit.json'
def strings(x,path=''):
 if isinstance(x,str):
  if len(x)>=200:yield path,x
 elif isinstance(x,dict):
  for k,v in x.items():yield from strings(v,path+'/'+k)
 elif isinstance(x,list):
  for i,v in enumerate(x):yield from strings(v,path+'/'+str(i))
results=[];dataset_counts=collections.Counter()
for entry in files:
 key=digest([inventory['revision'],entry['path'],file_hash(root/'manifests/analysis_round1/sources.jsonl'),file_hash(Path(__file__))]);dest=cache/(key+'.json')
 if dest.exists():results.append(json.loads(dest.read_text()));continue
 path=Path(hf_hub_download(repo_id=inventory['repo'],repo_type='dataset',revision=inventory['revision'],filename=entry['path'],cache_dir=str(root/'.cache/huggingface/hub')));hits=[];exact_hits=[];fields=0;lines=0
 with path.open() as f:
  for line_index,line in enumerate(f):
   row=json.loads(line);lines+=1;dataset_counts[str(row.get('id','unknown')).split('.')[0]]+=1
   for field,text in strings(row):
    words=normalize(text);fields+=1
    for sid in exact.get(digest(words),[]):exact_hits.append({'source_id':sid,'row':line_index,'field':field})
    seen=set()
    for i in range(max(0,len(words)-63)):
     for sid,k,shingle in anchors.get(tuple(words[i:i+8]),[]):
      if (sid,k) not in seen and tuple(words[i:i+64])==shingle:seen.add((sid,k));hits.append({'source_id':sid,'shingle':k,'row':line_index,'field':field})
 result={'file':entry['path'],'sha256':file_hash(path),'bytes':path.stat().st_size,'rows':lines,'text_fields':fields,'exact_normalized_source_matches':exact_hits,'long_shingle_matches':hits};write_json(dest,result,immutable=True);results.append(result);report.update(files_complete=len(results),matched_sources=len({h['source_id'] for r in results for h in r['long_shingle_matches']}));write_json(status,report)
summary=collections.defaultdict(set)
for r in results:
 for h in r['long_shingle_matches']:summary[h['source_id']].add(h['shingle'])
report.update(dataset_row_counts=dict(dataset_counts),excluded_tokenized_auxiliary_files=910,official_tokenizer_evidence='third_party/ga/scripts/data/instruction-tuning-data-v4.ipynb, explicit Llama-2-7b-hf and torch.load for MetaICL; decoded component included in sft-v4',status='ok',files_complete=len(results),source_shingle_matches={sid:sorted(v) for sid,v in summary.items()},files=results,method='16 deterministically spaced64-word normalized shingles per selected source; match8-word anchors then verify full64words; exact normalized full-source hash also checked',limitations='Post-selection audit, no retroactive exclusion. Matches are exposure candidates requiring review; no matches cannot rule out pretraining, unexposed data, or paraphrases. D2L exposure remains separately unknown.',source_manifest_sha256=file_hash(root/'manifests/analysis_round1/sources.jsonl'),script_sha256=file_hash(Path(__file__)));write_json(status,report);print('GA exposure audit complete',len(results),'files')
