"""Native sentence teacher requests; this process never opens evaluation manifests."""
import json,spacy,yaml
from pathlib import Path
from transformers import AutoTokenizer,GenerationConfig
from lift.synqa.every_sentence import EverySentenceDataset,EverySentenceConfig
from memory_study.core import *
root=Path(__file__).resolve().parents[1];lock=json.loads((root/'configs/artifacts.lock.json').read_text());prep=json.loads((root/'reports/lift_teacher_preparation.json').read_text())
assert prep['status']=='downloaded_and_hashed';teacher=Path(prep['local_path'])
tok=AutoTokenizer.from_pretrained(teacher,local_files_only=True);nlp=spacy.load('en_core_web_sm');dsconfig=yaml.safe_load((root/'third_party/lift/configs/generator/vllm-qwen2.5-everysentence-5.yaml').read_text());resolved=EverySentenceConfig(**dsconfig)
server={'served_model_name':'pma-lift-teacher','teacher':lock['models']['lift_teacher'],'dtype':'bfloat16','tensor_parallel_size':4,'max_model_len':32768,'max_output_tokens':8000,'max_concurrency':64,'vllm_version':'0.10.0','generation_config':GenerationConfig.from_pretrained(teacher).to_dict(),'client_sampling_parameters':'native client supplies no temperature/top_p; server inherits pinned generation_config','gpu_memory_utilization':0.9,'host':'127.0.0.1','port':8123}
sources=[SourceEpisode(**json.loads(l)) for l in (root/'manifests/analysis_round1/variants/sources.jsonl').read_text().splitlines()];rows=[]
for source in sources:
 cached=[]
 for previous in (root/'work/analysis_round1/lift_teacher'/source.source_id).glob('*/manifest.json'):
  value=json.loads(previous.read_text());pv=value['provenance']
  if pv['source_hash']==source.source_hash and pv['native_generator_hash']==file_hash(root/'third_party/lift/lift/synqa/every_sentence.py') and pv['dataset_config']==vars(resolved) and pv['spacy_version']==spacy.__version__ and pv['sentence_model']==nlp.meta:cached.append(value)
 if cached:
  sentences=cached[0]['provenance']['sentences'];reqs=cached[0]['requests']
 else:
  sentences=[s.text for s in nlp(source.text).sents]
  messages=EverySentenceDataset._construct_messages(None,sentences,resolved.use_pydantic,resolved.system_role_name,resolved.num_tasks_per_sentence,resolved.extra_requirement)
  reqs=[]
  for i,msg in enumerate(messages):
   tokens=tok.apply_chat_template(msg,add_generation_prompt=True)
   reqs.append({'sentence_index':i,'sentence':sentences[i],'messages':msg,'input_token_ids':tokens,'input_tokens':len(tokens)})
 for request in reqs:
  if request['input_tokens']+8000>32768:raise ValueError('Native teacher request plus full8000 output exceeds32K for '+source.source_id)

 provenance={'source_id':source.source_id,'source_hash':source.source_hash,'sentences':sentences,'server':server,'dataset_config':vars(resolved),'spacy_version':spacy.__version__,'sentence_model':nlp.meta,'sentence_model_wheel':json.loads((root/'reports/lift_spacy_model.json').read_text()),'native_code_revision':lock['code']['lift']['revision'],'native_generator_hash':file_hash(root/'third_party/lift/lift/synqa/every_sentence.py'),'native_client_hash':file_hash(root/'third_party/lift/lift/synqa/synqa_server.py')}
 key=digest(provenance);directory=root/'work/analysis_round1/lift_teacher'/source.source_id/key;directory.mkdir(parents=True,exist_ok=True)
 write_json(directory/'manifest.json',{'cache_key':key,'provenance':provenance,'requests':reqs},immutable=True)
 rows.append({'source_id':source.source_id,'source_hash':source.source_hash,'cache_key':key,'directory':str(directory),'sentences':len(sentences),'input_tokens':sum(r['input_tokens'] for r in reqs)})
path=root/'manifests/analysis_round1/variants/lift_teacher_sources.jsonl';text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
if path.exists():assert path.read_text()==text
else:path.write_text(text)
write_json(root/'configs/lift_serving_variants.json',server,immutable=True)
write_json(root/'reports/analysis_round1/variants/lift_teacher_workload.json',{'source_count':len(rows),'requests':sum(r['sentences'] for r in rows),'input_tokens':sum(r['input_tokens'] for r in rows),'maximum_output_tokens':8000*sum(r['sentences'] for r in rows),'sources':rows,'estimated_gpu_hours':None,'note':'Counts are exact; runtime awaits measurement. No downstream questions/options/golds accessed.'})
print(json.dumps({'sources':len(rows),'requests':sum(r['sentences'] for r in rows)}))
