"""Seal all parallel CPU packing outputs before either model can evaluate them."""
import json,gzip,shutil,collections
from pathlib import Path
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];out=root/'manifests/entigraph_extensions';index=json.loads((root/'reports/entigraph/extensions_index.json').read_text());parts=[]
for i in range(32):
 d=json.loads((root/'reports/entigraph'/f'packing-{i:02d}.json').read_text());assert d['status']=='ok' and d['config_sha256']==index['config_sha256'];parts.append(d)
hashes={};counts={};full=collections.Counter();maximum=0
for split,expected in [('dev',932),('test',3677)]:
 dest=out/(split+'_retrieval.jsonl.gz');ids=set();n=0
 with dest.open('wb') as output:
  for part in parts:
   p=root/part['outputs'][split]['path'];assert file_hash(p)==part['outputs'][split]['sha256']
   with p.open('rb') as f:shutil.copyfileobj(f,output)
 with gzip.open(dest,'rt') as f:
  for r in map(json.loads,f):
   key=(r['question_id'],r['retriever'],r['budget']);assert key not in ids;ids.add(key);n+=1
   if r['retriever']=='full_source':full[split+':'+r['status']]+=1
   else:maximum=max(maximum,r['prompt_tokens'])
 assert n==expected*7;(counts.update({split:n}));hashes[split]=file_hash(dest)
index.update(status='ok',read_counts_per_model=counts,read_manifest_hashes=hashes,full_context_status=dict(full),max_retrieval_prompt_tokens=maximum,packing_parts=parts,packing_code_sha256=file_hash(root/'scripts/pack_entigraph_extensions.py'),seal_code_sha256=file_hash(Path(__file__)));write_json(root/'reports/entigraph/extensions_preparation.json',index);print('Sealed full paired read manifests',counts)
