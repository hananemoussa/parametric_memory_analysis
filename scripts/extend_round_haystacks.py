"""User-approved official PG19 train extension; preserve every validation prefix."""
import json, urllib.request
from pathlib import Path
from transformers import AutoTokenizer
from huggingface_hub import hf_hub_download
from memory_study.core import digest,file_hash,write_json
root=Path(__file__).resolve().parents[1]
out=root/'manifests/analysis_round1'
prep=json.loads((root/'reports/artifact_preparation.json').read_text())
spec=prep['datasets']['pg19']
tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
listing=Path(hf_hub_download(spec['repo_id'],revision=spec['revision'],repo_type='dataset',filename='data/train_files.txt'))
names=sorted(listing.read_text().splitlines(),key=lambda s:digest([20261113,'long-context-train-extension',s]))
assert all('train/' in n for n in names)
cache=root/'.cache/study_data/pg19_train';cache.mkdir(parents=True,exist_ok=True)
construction=[json.loads(l) for l in (out/'construction.jsonl').read_text().splitlines() if json.loads(l).get('reserved_tokens')]
book_index=0;cursor=0;ids=[];name=None;sha=None;inventory=[];allocations=[]
# Enough headroom for exact token-aware construction at 128K; no repeated text.
target=140288
for family in construction:
 sid=family['source_id'];prefix=Path(family['haystack_path']).read_text();need=target-len(tok.encode(prefix,add_special_tokens=False));extra=[];segments=[]
 while need>0:
  if cursor==len(ids):
   if book_index>=min(512,len(names)):raise RuntimeError('Bounded book fetch exhausted; inspect corpus inventory')
   name=names[book_index];book_index+=1;p=cache/Path(name).name
   if not p.exists():
    with urllib.request.urlopen('https://storage.googleapis.com/deepmind-gutenberg/'+name,timeout=120) as r:data=r.read()
    assert data and len(data)<100*1024*1024
    tmp=p.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(p)
   sha=file_hash(p);ids=tok.encode(p.read_text(),add_special_tokens=False);cursor=0
   inventory.append({'book':name,'sha256':sha,'tokens':len(ids)})
   if not ids:continue
  take=min(need,len(ids)-cursor);extra.extend(ids[cursor:cursor+take]);segments.append({'split':'train','book':name,'sha256':sha,'token_start':cursor,'token_end':cursor+take});cursor+=take;need-=take
 text=prefix+'\n'+tok.decode(extra,skip_special_tokens=False)
 path=out/'haystacks_extended'/f'{sid}.txt';path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():assert path.read_text()==text
 else:tmp=path.with_suffix('.tmp');tmp.write_text(text);tmp.replace(path)
 assert text.startswith(prefix) and file_hash(Path(family['haystack_path']))==family['haystack_hash']
 allocations.append({'source_id':sid,'family_id':sid,'path':str(path),'sha256':file_hash(path),'tokens':len(tok.encode(text,add_special_tokens=False)),'validation_prefix_path':family['haystack_path'],'validation_prefix_sha256':family['haystack_hash'],'validation_allocations':family['allocations'],'training_allocations':segments,'dataset_revision':spec['revision'],'authorized_change':'Append disjoint official PG19 training text for64K/128K; shorter sources unchanged'})
 print(sid,allocations[-1]['tokens'],flush=True)
# Prove non-overlap for the added token intervals across all families.
by_book={}
for row in allocations:
 for s in row['training_allocations']:by_book.setdefault(s['book'],[]).append((s['token_start'],s['token_end'],row['family_id']))
for spans in by_book.values():
 spans.sort();assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
write_json(out/'haystacks_extended.json',{'families':allocations,'books':inventory,'listing_sha256':file_hash(listing),'seed':20261113,'disjoint_training_intervals':True,'validation_prefixes_unchanged':True,'conditions_using_extension':[64000,128000],'source':'Official PG19 train split, not newly collected text'},immutable=True)
print('SEALED',len(allocations),'families',len(inventory),'books',flush=True)
