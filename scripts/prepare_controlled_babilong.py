"""Pre-model structural selection and exact-byte BABILong within/across placements."""
import argparse,json,collections
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from babilong.prompts import get_formatted_input,DEFAULT_PROMPTS
from memory_study.core import *
from memory_study.data.babilong_placement import relocate,atomic_probes
p=argparse.ArgumentParser();p.add_argument('--task',required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];task=a.task;out=root/'manifests/analysis_round1/controlled_babilong'/task
prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);ctx=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);ctx.chat_template=(root/'third_party/d2l/chat_templates/mistralai/Mistral-7B-Instruct-v0.2.jinja').read_text().replace('    ','').replace('\n','')
assets=json.loads((root/'reports/analysis_assets.json').read_text());asset=next(f for f in assets['babilong']['files'] if '/'+task+'/' in f['file']);original=json.loads(Path(asset['path']).read_text());annotations=json.loads((root/f'manifests/analysis_round1/babilong_support_test/{task}.json').read_text())['instances'];indices=sorted(range(len(original)),key=lambda i:digest([20261113,task,i]));selected=[];exclusions=[];ss=[];qs=[];reads=[];ledger=[]
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text
 else:path.write_text(text)
for index in indices[8:]:
 row=original[index];annotation=annotations[index];assert annotation['status']=='ok' and digest(row['input'])==annotation['source_sha256'];family=f'babilong-{task}-{index:03d}';placements=[]
 for condition in ['within','across']:
  cache=out/'construction_cache'/f'{index:03d}-{condition}.json'
  if cache.exists():entry=json.loads(cache.read_text());text,audit=entry['text'],entry['audit']
  else:text,audit=relocate(tok,ctx,row['input'],annotation,condition);write_json(cache,{'text':text,'audit':audit},immutable=True)
  if text is None:exclusions.append({'official_index':index,**audit});break
  placements.append((condition,text,audit))
 if len(placements)!=2:continue
 atoms=atomic_probes(annotation);selected.append(index)
 for condition,text,audit in placements:
  sid=family+'--'+condition;source=SourceEpisode(sid,family,'test',family,text);ss.append(asdict(source));ledger.append({'source_id':sid,'family_id':family,'official_index':index,'official_asset_sha256':asset['sha256'],'source_hash':source.source_hash,**audit})
  probes=[{'question':row['question'],'answer':row['target'],'evidence':'\n'.join(annotation['facts'][i] for i in annotation['support_indices']),'probe_role':'joint'}]+[x|{'probe_role':'atomic'} for x in atoms]
  for j,probe in enumerate(probes):
   q={'source_id':sid,'family_id':family,'question_id':f'{sid}-q{j}','paired_question_id':f'{family}-q{j}','split':'test','dataset':'babilong','task':task,'question':probe['question'],'answers':[probe['answer']],'answer_type':probe['probe_role'],'probe_role':probe['probe_role'],'placement':condition,'evidence':probe['evidence'],'max_new_tokens':64};qs.append(q)
   for c in ['M0','P','C','O']:
    evidence=text if c=='C' else q['evidence'] if c=='O' else '';prompt=get_formatted_input(context=evidence,question=q['question'],**DEFAULT_PROMPTS[task]);request=ReadRequest(q['question_id'],q['question'],family,evidence=evidence,max_new_tokens=64);ids=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=True,add_generation_prompt=True);assert len(ids)+64<=32768
    reads.append({'read_id':digest([q['question_id'],c]),'source_id':sid,'family_id':family,'question_id':q['question_id'],'dataset':'babilong','variant':'generation','condition':c,'request':asdict(request),'prompt_token_ids':ids,'status':'scheduled','evidence_hash':digest(evidence) if evidence else None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None})
 print(task,'selected',len(selected),'index',index,'exclusions',len(exclusions),flush=True)
 if len(selected)==64:break
write_json(out/'selection.json',{'construction_script_sha256':file_hash(__file__),'placement_module_sha256':file_hash(root/'src/memory_study/data/babilong_placement.py'),'user_authorized_qa1_structural_sample':31,'task':task,'selected_indices':selected,'development_reserved':indices[:8],'families':len(selected),'structural_exclusions':exclusions,'search_trials_per_condition':1500,'native_boundary_audit':['ga','d2l'],'lift_placement_label':'Matched source placements; native whole-source LIFT has no fixed writer block boundary','qa1_across_definition':'One supporting sentence straddles writing boundaries; distinct from multiple-event integration','atomic_probe_definition':'Deterministic event-type/person ordinal questions; local derivative, not an official benchmark task','test_scores_accessed':False},immutable=True)
if len(selected)!=(31 if task=='qa1' else 64):raise ValueError(f'{task}: only{len(selected)}eligible families; no model-dependent replacement or hidden sample reduction')
for name,rows in [('sources',ss),('evaluation',qs),('construction',ledger)]:freeze(out/(name+'.jsonl'),rows)
for shard in range((len(ss)+7)//8):
 chosen=ss[shard*8:(shard+1)*8];ids={s['source_id'] for s in chosen};directory=out/'shards'/f'{shard:03d}';rr=[r for r in reads if r['source_id'] in ids]
 for name,rows in [('sources',chosen),('evaluation',[q for q in qs if q['source_id'] in ids]),('reads',rr),('choice_gold',[])]:freeze(directory/(name+'.jsonl'),rows)
 write_json(directory/'wrong_sources.json',{},immutable=True);write_json(directory/'config.json',{'scope':'analysis_round1_controlled_babilong','shard':shard,'source_count':len(chosen),'conditions':['M0','P','C','O'],'source_manifest_hash':file_hash(directory/'sources.jsonl'),'evaluation_manifest_hash':file_hash(directory/'evaluation.jsonl'),'reads_manifest_hash':file_hash(directory/'reads.jsonl'),'scheduled_reads':len(rr),'all_rows':len(rr)},immutable=True)
