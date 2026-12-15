"""Pin and download official remaining benchmark assets and reader-side dependencies."""
import concurrent.futures,json,urllib.request,gzip,traceback
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download,snapshot_download
from memory_study.core import write_json,file_hash
root=Path(__file__).resolve().parents[1];report={};api=HfApi()
specs=[('mmlu_pro','dataset','TIGER-Lab/MMLU-Pro'),('babilong','dataset','RMT-team/babilong'),('babi','dataset','facebook/babi_qa'),('dense_retriever','model','BAAI/bge-m3'),('lift_native_control','model','Qwen/Qwen3-8B')]
def one(spec):
 role,kind,repo=spec
 try:
  info=api.repo_info(repo_id=repo,repo_type=kind);revision=info.sha;files=api.list_repo_files(repo_id=repo,repo_type=kind,revision=revision)
  if role=='babilong':selected=[f for f in files if ('16k' in f or '16K' in f) and any(t in f for t in ['qa1.','qa2.','qa3.','qa1/','qa2/','qa3/','qa1-','qa2-','qa3-'])]
  elif role=='mmlu_pro':selected=[f for f in files if f.endswith(('.parquet','.json','.jsonl')) and ('test' in f or 'validation' in f)]
  elif kind=='model':selected=[f for f in files if '/' not in f and f.endswith(('.json','.safetensors','.model','.txt'))]
  else:selected=[f for f in files if f.endswith(('.parquet','.py','.json','.jsonl'))]
  if not selected:raise ValueError('No matching official assets; files='+str(files[:30]))
  paths=[]
  for f in selected:
   path=Path(hf_hub_download(repo_id=repo,repo_type=kind,revision=revision,filename=f));paths.append({'file':f,'path':str(path),'bytes':path.stat().st_size,'sha256':file_hash(path)})
  return role,{'repo_id':repo,'repo_type':kind,'revision':revision,'files':paths,'status':'ready'}
 except Exception as e:return role,{'repo_id':repo,'status':'failed','exception':str(e),'traceback':traceback.format_exc()}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for role,r in pool.map(one,specs):report[role]=r;write_json(root/'reports/analysis_assets.json',report);print(role,r['status'],flush=True)
# Preserve author's released RepoQA artifact version selected by the pinned loader.
try:
 url='https://github.com/evalplus/repoqa_release/releases/download/2024-06-23/repoqa-2024-06-23.json.gz';path=root/'.cache/study_data/repoqa-2024-06-23.json.gz';path.parent.mkdir(parents=True,exist_ok=True)
 if not path.exists():urllib.request.urlretrieve(url,path)
 decoded=path.with_suffix('');decoded.write_bytes(gzip.decompress(path.read_bytes()));report['repoqa']={'url':url,'path':str(decoded),'archive_sha256':file_hash(path),'sha256':file_hash(decoded),'status':'ready'}
except Exception as e:report['repoqa']={'status':'failed','exception':str(e)}
for role,path in [('gsm8k',root/'third_party/gsm8k/grade_school_math/data/test.jsonl'),('ifeval',root/'third_party/ifeval/instruction_following_eval/data/input_data.jsonl')]:
 report[role]={'path':str(path),'sha256':file_hash(path),'status':'ready'} if path.exists() else {'status':'failed','reason':'Locate official data path'}
# Recheck access rather than replacing the gated scientific baseline.
lock=json.loads((root/'configs/artifacts.lock.json').read_text())
try:
 spec=lock['models']['entigraph_base'];path=hf_hub_download(**spec,filename='config.json');report['entigraph_base_access']={'status':'available','config_path':path}
except Exception as e:report['entigraph_base_access']={'status':'blocked','exception':str(e)}
write_json(root/'reports/analysis_assets.json',report);write_json(root/'configs/analysis_datasets.lock.json',report,immutable=True)
