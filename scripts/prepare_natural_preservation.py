"""Reuse the frozen official preservation probes with released FictionalQA memories."""
import json,collections
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import *
root=Path(__file__).resolve().parents[1];out=root/'manifests/natural_preservation'
prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
probes=list(map(json.loads,(root/'manifests/analysis_round1/preservation/probes.jsonl').read_text().splitlines()))
all_sources={s['source_id']:s for s in map(json.loads,(root/'manifests/released_fact_evals/sources.jsonl').read_text().splitlines()) if s['source_id'].startswith('rf-fictionalqa-')}
ordered=list(all_sources);assert len(ordered)==64 and len(probes)==290
selected={s: s for s in ordered}
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text
 else:tmp=path.with_suffix('.tmp');tmp.write_text(text);tmp.replace(path)
freeze(out/'probes.jsonl',probes)
for shard in range(32):
 fs=ordered[shard*2:shard*2+2];ss=[all_sources[selected[f]] for f in fs];qs=[];reads=[];path=out/'shards'/f'{shard:03d}'
 for source in ss:
  for q in probes:
   qid=source['source_id']+'::'+q['probe_id'];qs.append(q|{'source_id':source['source_id'],'family_id':source['family_id'],'question_id':qid})
   # No title or document evidence in preservation prompts.
   ids=tok.apply_chat_template([{'role':'user','content':q['question']}],tokenize=True,add_generation_prompt=True);req=ReadRequest(qid,q['question'],'',max_new_tokens=q['max_new_tokens'])
   candidates=[]
   for label in q.get('candidate_labels',[]):
    full=tok.encode(tok.decode(ids,skip_special_tokens=False)+' '+label,add_special_tokens=False);assert full[:len(ids)]==ids
    candidates.append({'label':label,'token_ids':full[len(ids):]});assert candidates[-1]['token_ids']
   for c in ['B','M0','P']:reads.append({'read_id':digest([qid,c]),'source_id':source['source_id'],'family_id':source['family_id'],'question_id':qid,'dataset':q['dataset'],'variant':'likelihood' if candidates else 'generation','condition':c,'request':asdict(req),'prompt_token_ids':ids,'status':'scheduled' if len(ids)+q['max_new_tokens']<=32768 else 'unsupported','evidence_hash':None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None,'likelihood_candidates':candidates,'stop_strings':q.get('stop_strings',[])})
 for name,rows in [('sources',ss),('evaluation',qs),('reads',reads),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
 write_json(path/'wrong_sources.json',{ss[0]['source_id']:ss[1]['source_id'],ss[1]['source_id']:ss[0]['source_id']},immutable=True)
 write_json(path/'config.json',{'scope':'natural_preservation','shard':shard,'source_count':2,'conditions':['B','M0','P'],'source_manifest_hash':file_hash(path/'sources.jsonl'),'evaluation_manifest_hash':file_hash(path/'evaluation.jsonl'),'reads_manifest_hash':file_hash(path/'reads.jsonl'),'scheduled_reads':sum(r['status']=='scheduled' for r in reads),'all_rows':len(reads),'statuses':dict(collections.Counter(r['status'] for r in reads)),'likelihood_scoring':'Joint candidate-token log likelihood; all exact continuation token IDs frozen; no single-token assumption','practical_margin':.03},immutable=True)
write_json(out/'selection.json',{'contexts':64,'dataset':'released FictionalQA','selected_memory_ids':selected,'probe_counts':dict(collections.Counter(q['dataset'] for q in probes)),'probe_manifest_sha256':file_hash(root/'manifests/analysis_round1/preservation/probes.jsonl'),'no_title_or_evidence':True,'statistical_unit':'Crossed source-memory and probe-question resampling, preserving method pairing','practical_degradation_margin':.03},immutable=True)
print('SEALED 64 natural memories, 290 unchanged preservation probes')
