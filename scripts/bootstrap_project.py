from pathlib import Path
import json, hashlib
R=Path(__file__).resolve().parents[1]
if (R/'configs/artifacts.lock.json').exists():
 raise SystemExit('Project already initialized; edit versioned configuration explicitly.')
def put(name, obj):
 p=R/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,indent=2)+'\n' if not isinstance(obj,str) else obj)
models=[('reader','mistralai/Mistral-7B-Instruct-v0.2','63a8b081895390a26e140280378bc85ec8bce07a'),('ga','generative-adaptor/Generative-Adapter-Mistral-7B-Instruct-v0.2','dd44e9ee7d0831c0e5553a71268bb286e542e256'),('d2l','SakanaAI/doc-to-lora','7514da3cf18439265aef805f2a00170199e44456'),('lift_teacher','Qwen/Qwen2.5-72B-Instruct','495f39366efef23836d0cfae4fbe635880d2be31'),('entigraph','zitongyang/llama-3-8b-entigraph-quality','05e25760dd3dc1d7390be869ebaacd284a3ae776'),('entigraph_base','meta-llama/Meta-Llama-3-8B','8cde5ca8380496c9a6cc7ef3a8b46a0372a1d920')]
repos=[('ga','chentong0/generative-adapter','1fb05e310418c361a855250a55cd0aa628980417'),('d2l','SakanaAI/doc-to-lora','baa85db4d5df9b29d618af432d6ebf28b3ad5a29'),('lift','MuLabPKU/LIFT','31fd7bc7d8e62fe9e2ec90936766ce7b5c96224b'),('entigraph','ZitongYang/Synthetic_Continued_Pretraining','d56a84e2da0b1de2680c2e7aaf7d60f699563ab5')]
put('configs/artifacts.lock.json',{'schema_version':1,'plan_sha256':hashlib.sha256((R/'PROJECT_PLAN.txt').read_bytes()).hexdigest(),'models':{k:{'repo_id':r,'revision':v} for k,r,v in models},'code':{k:{'url':'https://github.com/'+r,'revision':v} for k,r,v in repos},'dataset_policy':'Resolve immutable revisions in preparation; never evaluate moving main.'})
put('configs/stage0.json',{'study_version':'v1','panel':'mistral','stage':'native_smoke','split_seed':20261113,'methods':['ga','d2l','lift'],'artifact_lock':'artifacts.lock.json','recipe_policy':'official_general_qa_with_documented_mistral_port','writer_question_access':'forbidden','reader':{'precision':'bfloat16','do_sample':False,'reset_conversation_per_question':True},'ga':{'seed':42,'smoke_merge_strategy':'concat','max_window_size':1024},'lift':{'training_seed':42,'synthetic_questions_per_sentence':5,'learning_rate':5e-5,'num_train_epochs':5,'lora_rank':128,'lora_alpha':256,'target_modules':'all-linear','teacher_cache_required':True},'retrieval':{'kind':'bm25','chunk_tokens':512,'overlap_tokens':64,'evidence_budgets_tokens':[512,1024,2048],'k1':1.2,'b':0.75},'runner':{'resume':True,'dry_run_before_execution':True,'budget_config_required_for_batch':True,'budget_config':'startup_budget.json'}})
put('configs/startup_budget.json',{'account':'PAS2836','partition_requested':'preemptive-quad','partition_resolved':'preemptible-quad','initial_jobs_only':True,'prepare':{'cpus':4,'memory_gb':32,'hours':2,'gpus':0},'ga_smoke':{'cpus':8,'memory_gb':96,'hours':1,'gpus':1},'max_automatic_submissions':2,'max_gpu_hours_requested':1,'full_sweep_enabled':False,'teacher_download_enabled':False,'note':'Deployment starting limits, not scientific hyperparameters. Preemption mode CANCEL; rerun manually using exact cache keys.'})
put('environments/ga.in','''torch==2.3.1
transformers==4.42.4
peft==0.11.1
accelerate==0.32.1
huggingface-hub==0.24.6
numpy==1.26.4
safetensors==0.4.4
sentencepiece==0.2.0
protobuf==5.28.0
datasets==2.20.0
pytest==8.3.3
PyYAML==6.0.2
''')
put('environments/d2l.in','-e ../third_party/d2l\n')
put('environments/lift.in','-e ../third_party/lift\n')
put('environments/entigraph.in','# Native upstream requirements preserved in third_party/entigraph/requirements.txt\n-r ../third_party/entigraph/requirements.txt\n')
put('pyproject.toml','''[build-system]
requires = ["setuptools>=61"]
build-backend = "setuptools.build_meta"
[project]
name = "parametric-memory-analysis"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = []
[project.scripts]
memory-study = "memory_study.cli:main"
[tool.setuptools.packages.find]
where = ["src"]
[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
''')
put('.gitignore','.venvs/\n.cache/\nartifacts/\nlogs/\nthird_party/\n__pycache__/\n*.pyc\n.pytest_cache/\n*.egg-info/\n')
put('src/memory_study/__init__.py','__version__ = "0.1.0"\n')
