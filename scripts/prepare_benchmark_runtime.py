"""Pin the tokenizer hard-coded by the official RepoQA context constructor."""
import json
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];path=root/'configs/repoqa_tokenizer.lock.json'
if path.exists():spec=json.loads(path.read_text())
else:
 repo='codellama/CodeLlama-7b-Instruct-hf';spec={'repo_id':repo,'revision':HfApi().model_info(repo).sha};write_json(path,spec,immutable=True)
files=HfApi().list_repo_files(spec['repo_id'],revision=spec['revision']);records=[]
for name in files:
 if '/' not in name and (name.startswith('tokenizer') or name in ['special_tokens_map.json','config.json','added_tokens.json']):
  f=Path(hf_hub_download(**spec,filename=name));records.append({'file':name,'path':str(f),'sha256':file_hash(f)})
write_json(root/'reports/repoqa_tokenizer.json',spec|{'files':records,'local_path':str(Path(records[0]['path']).parent)},immutable=True)
print('Official RepoQA tokenizer pinned and downloaded')
