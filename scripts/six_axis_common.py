"""Local study orchestration; official writers/scorers remain in their pinned wrappers."""
import json,collections
from pathlib import Path
from dataclasses import asdict
from memory_study.core import SourceEpisode,ReadRequest,digest,file_hash,write_json
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'manifests/six_axis'
def rows(p):return list(map(json.loads,Path(p).read_text().splitlines()))
def freeze(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 s=''.join(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n' for r in x)
 if p.exists():assert p.read_text()==s,p
 else:p.write_text(s)
def originals():
 ss=[];qq=[]
 for scope,ds in [('analysis_round1',{'qasper','multifieldqa'}),('released_fact_evals',{'fictionalqa'})]:
  q=[q for q in rows(ROOT/f'manifests/{scope}/evaluation.jsonl') if q['dataset'] in ds]
  ids={q['source_id'] for q in q};ss += [s for s in rows(ROOT/f'manifests/{scope}/sources.jsonl') if s['source_id'] in ids]
  qq += [q|{'gold':q.get('gold',q['answers'][0]),'probe':'released','study_task':'retention'} for q in q]
 assert len(ss)==192 and len(qq)==572
 return ss,qq
def tokenizer():
 from transformers import AutoTokenizer
 p=json.loads((ROOT/'reports/artifact_preparation.json').read_text())
 return AutoTokenizer.from_pretrained(p['models']['reader']['local_path'],local_files_only=True)
def source_variant(s,suffix,text):return asdict(SourceEpisode(s['source_id']+'--six-'+suffix,s['family_id'],'test',s['title'],text))
def make_reads(tok,s,q,conditions=('B','P','C'),retrieved=None):
 result=[]
 for c in conditions:
  ev=s['text'] if c=='C' else (retrieved['text'] if c in ['R','H'] else '')
  prompt=('Evidence:\n'+ev+'\n\n' if ev else '')+'Question: '+q['question']+'\nGive only the answer, without explanation or restating the question.\nAnswer:'
  for variant in (['generation','multiple_choice'] if q.get('options') else ['generation']):
   variant_prompt=prompt
   if variant=='multiple_choice':
    variant_prompt=('Evidence:\n'+ev+'\n\n' if ev else '')+'Question: '+q['question']+'\nOptions:\n'+'\n'.join(f'{chr(65+i)}. {x}' for i,x in enumerate(q['options']))+'\nGive the correct answer text, without explanation.\nAnswer:'
   rendered=tok.apply_chat_template([{'role':'user','content':variant_prompt}],tokenize=False,add_generation_prompt=True)
   ids=tok.encode(rendered,add_special_tokens=False)
   answers=q['options'] if variant=='multiple_choice' else [q['gold']]
   cont=[]
   for answer in answers:
    full=tok.encode(rendered+' '+answer,add_special_tokens=False);assert full[:len(ids)]==ids
    cont.append(full[len(ids):]);assert cont[-1]
   maxnew=256
   result.append(dict(read_id=digest(['six_axis_v1',q['question_id'],c,variant,ids,cont]),source_id=s['source_id'],family_id=s['family_id'],question_id=q['question_id'],dataset=q['dataset'],variant=variant,condition=c,request=asdict(ReadRequest(q['question_id'],q['question'],s['title'],max_new_tokens=maxnew)),prompt_token_ids=ids,continuation_token_ids=cont,status='scheduled' if len(ids)+max(maxnew,max(map(len,cont)))<=32768 else 'unsupported',evidence_hash=digest(ev) if ev else None,retrieval_spans=retrieved['spans'] if c in ['R','H'] else None,retrieval_budget=1024 if c in ['R','H'] else None,retriever='official_rank_bm25_episode' if c in ['R','H'] else None))
 return result
def shard(scope,index,sources,questions,reads,wrong=None):
 p=BASE/scope/'shards'/f'{index:04d}'
 for name,data in [('sources',sources),('evaluation',questions),('reads',reads),('choice_gold',[])]:freeze(p/(name+'.jsonl'),data)
 wrong=wrong or {};write_json(p/'wrong_sources.json',wrong,immutable=True)
 cfg=dict(scope='six_axis_'+scope,shard=index,source_count=len(sources),conditions=list(dict.fromkeys(r['condition'] for r in reads)),scheduled_reads=sum(r['status']=='scheduled' for r in reads),all_rows=len(reads),source_manifest_hash=file_hash(p/'sources.jsonl'),evaluation_manifest_hash=file_hash(p/'evaluation.jsonl'),reads_manifest_hash=file_hash(p/'reads.jsonl'),wrong_sources_hash=file_hash(p/'wrong_sources.json'))
 write_json(p/'config.json',cfg,immutable=True)
 return cfg

def composition_handles(group,method,sources):
 from memory_study.core import MemoryHandle
 from memory_study.writers.teacher_failure import failure_for
 handles={};failures={}
 if method=='lift':
  for sid in group['blocks']:
   failure=failure_for(ROOT,sid,SourceEpisode(**sources[sid]).source_hash)
   if failure:failures[sid]=failure['exception'];continue
   p=ROOT/'artifacts/lift_handles'/f'{sid}.json'
   handles[sid]=MemoryHandle(**json.loads(p.read_text())['handle'])
 else:
  for scope in ['core','pieces']:
   for path in (ROOT/f'reports/six_axis/{scope}').glob(method+'-*.json'):
    r=json.loads(path.read_text())
    for sid in group['blocks']:
     f=ROOT/f'results/six_axis/{scope}'/r['run_id']/f'write-{sid}.json'
     if f.exists():
      record=json.loads(f.read_text())
      if record['status']=='ok':handles[sid]=MemoryHandle(**record['handle'])
      elif record['status']=='writer_error':failures[sid]=record['exception']
 assert set(group['blocks'])<=set(handles)|set(failures),'Unprocessed source dependency; not a scientific failure'
 return handles,failures

def record_unavailable_composition(group,method,failures,native=False):
 rules=['native_fixed_blocks'] if native else ['singleton','sum_concat','mean','sum_rank128','mean_rank128','ties_rank128']
 out=ROOT/'results/six_axis/composition'/digest([group,method,failures,native,'unavailable'])[:20];data=[]
 for count in group['counts']:
  for rule in rules:
   if rule=='singleton' and (group['blocks'][0] not in failures or count!=group['counts'][0]):continue
   for q in group['questions']:
    for variant in ['generation']+(['multiple_choice'] if q.get('options') else []):
     data.append(dict(group=group['index'],method=method,source_id=group['target'],family_id=q['family_id'],dataset=group['dataset'],question_id=q['question_id'],probe=q.get('probe','released'),rule=rule,blocks=count,variant=variant,condition='P',resource_status='writer_error',failures=failures,exact_match=0.,answer_f1=0.,acc=0. if variant=='multiple_choice' else None,raw_output=''))
 freeze(out/'scores.jsonl',data)
 write_json(ROOT/f'reports/six_axis/composition/{"native-" if native else ""}{method}-{group["index"]:04d}-unavailable.json',dict(status='completed_with_failures',run_id=out.name,group=group['index'],method=method,failures=failures,rows=len(data)))

def valid_composition_prefix(group,method,failures,native=False):
 bad=[n for n in group['counts'] if any(sid in failures for sid in group['blocks'][:n])]
 if bad:record_unavailable_composition(group|{'counts':bad},method,failures,native)
 good=[n for n in group['counts'] if n not in bad]
 return (group|{'counts':good,'blocks':group['blocks'][:max(good)]}) if good else None

_qa_scorers={}
def official_natural_f1(prediction,question):
 """Pinned QASPER/LongBench functions; FictionalQA F1 remains supplementary."""
 import ast,re,string,importlib.util
 from memory_study.evaluation.released_facts import generation_metrics
 ds=question['dataset']
 if ds=='qasper' and ds not in _qa_scorers:
  spec=importlib.util.spec_from_file_location('six_axis_qasper',ROOT/'third_party/qasper_evaluator/qasper_evaluator.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);_qa_scorers[ds]=mod.token_f1_score
 if ds=='multifieldqa' and ds not in _qa_scorers:
  p=ROOT/'third_party/longbench/LongBench/metrics.py';tree=ast.parse(p.read_text());ns=dict(re=re,string=string,Counter=collections.Counter)
  exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'normalize_answer','f1_score','qa_f1_score'}],type_ignores=[]),str(p),'exec'),ns);_qa_scorers[ds]=ns['qa_f1_score']
 if ds in _qa_scorers:return max(_qa_scorers[ds](prediction,g) for g in question['answers'])
 return max(generation_metrics(prediction,g)['answer_f1'] for g in question['answers'])
