"""Fetch immutable official sources; never rewrite existing native checkouts."""
import concurrent.futures,json,subprocess,traceback
from pathlib import Path
from memory_study.core import write_json,file_hash
root=Path(__file__).resolve().parents[1]
repos={'ties':('https://github.com/prateeky2806/ties-merging.git',None),'mergekit':('https://github.com/arcee-ai/mergekit.git',None),'ruler':('https://github.com/NVIDIA/RULER.git',None),'babilong':('https://github.com/booydar/babilong.git',None),'qasper':('https://github.com/allenai/qasper-led-baseline.git',None),'mmlu_pro':('https://github.com/TIGER-AI-Lab/MMLU-Pro.git',None),'gsm8k':('https://github.com/openai/grade-school-math.git',None),'ifeval':('https://github.com/google-research/google-research.git','instruction_following_eval'),'repoqa':('https://github.com/evalplus/repoqa.git',None),'quality':('https://github.com/nyu-mll/quality.git',None),'flagembedding':('https://github.com/FlagOpen/FlagEmbedding.git',None),'rank_bm25':('https://github.com/dorianbrown/rank_bm25.git',None)}
def git(args):return subprocess.check_output(['git',*args],text=True,stderr=subprocess.STDOUT).strip()
def one(item):
 name,(url,sparse)=item;path=root/'third_party'/name
 try:
  if not (path/'.git').exists():
   revision=git(['ls-remote',url,'HEAD']).split()[0];git(['init',str(path)]);git(['-C',str(path),'remote','add','origin',url]);git(['-C',str(path),'fetch','--depth','1','--filter=blob:none','origin',revision])
   if sparse:git(['-C',str(path),'sparse-checkout','set',sparse])
   git(['-C',str(path),'checkout','--detach','FETCH_HEAD'])
  return name,{'url':url,'revision':git(['-C',str(path),'rev-parse','HEAD']),'path':str(path),'sparse_path':sparse,'working_tree_status':git(['-C',str(path),'status','--porcelain']),'status':'ready'}
 except Exception as e:return name,{'url':url,'status':'failed','error':str(e),'traceback':traceback.format_exc()}
result={}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for name,record in pool.map(one,repos.items()):result[name]=record;print(name,record['status'],flush=True);write_json(root/'reports/analysis_dependencies.json',result)
original=json.loads((root/'configs/artifacts.lock.json').read_text())
for name,spec in original['code'].items():
 path=root/'third_party'/name;result[name]=spec|{'path':str(path),'status':'ready','working_tree_status':git(['-C',str(path),'status','--porcelain'])}
path=root/'third_party/longbench';result['longbench']={'url':git(['-C',str(path),'remote','get-url','origin']),'revision':git(['-C',str(path),'rev-parse','HEAD']),'path':str(path),'status':'ready','working_tree_status':git(['-C',str(path),'status','--porcelain'])}
write_json(root/'configs/analysis_code.lock.json',result,immutable=True);write_json(root/'reports/analysis_dependencies.json',result)
if any(r['status']!='ready' or r.get('working_tree_status') for r in result.values()):raise RuntimeError('Dependency inventory contains failed or modified native sources')
