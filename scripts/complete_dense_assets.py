"""Complete pinned official BGE-M3 weights omitted by the original suffix filter."""
import json
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];path=root/'reports/analysis_assets.json';report=json.loads(path.read_text());asset=report['dense_retriever'];repo=asset['repo_id'];revision=asset['revision'];files=HfApi().list_repo_files(repo,revision=revision);selected=[f for f in files if '/' not in f and f.endswith(('.bin','.pt','.safetensors'))];assert 'pytorch_model.bin' in selected or 'model.safetensors' in selected
rows=[]
for name in selected:
 p=Path(hf_hub_download(repo,filename=name,revision=revision,cache_dir=str(root/'.cache/huggingface/hub')));rows.append({'file':name,'path':str(p),'bytes':p.stat().st_size,'sha256':file_hash(p)});print('Verified',name,flush=True)
asset['files']=[f for f in asset['files'] if f['file'] not in selected]+rows;asset['weight_assets_verified']=True;write_json(root/'configs/dense_retriever_weights.lock.json',{'repo_id':repo,'revision':revision,'files':rows,'reason':'Original preparation suffix filter omitted.binand.pt; same pinned checkpoint, no replacement'},immutable=True);write_json(path,report)
