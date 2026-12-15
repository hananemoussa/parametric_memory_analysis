"""Frozen R/H parity for official dense retrieval and distractor-library indexes."""
import argparse,json,collections,shutil
from pathlib import Path
from dataclasses import asdict
import numpy as np
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.retrieval.bm25 import Chunk
from memory_study.retrieval.packing import pack_batched
p=argparse.ArgumentParser();p.add_argument('--shard',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];base=root/'manifests/analysis_round1/shards'/f'{a.shard:03d}';out=root/'manifests/analysis_round1/retrieval/shards'/f'{a.shard:03d}';out.mkdir(parents=True,exist_ok=True)
assert json.loads((root/'reports/packing_parity.json').read_text())['status']=='ok'
for name in ['sources.jsonl','evaluation.jsonl','wrong_sources.json']:
 if (out/name).exists():assert file_hash(out/name)==file_hash(base/name)
 else:shutil.copyfile(base/name,out/name)
sources={s.source_id:s for s in [SourceEpisode(**json.loads(l)) for l in (out/'sources.jsonl').read_text().splitlines()]};evaluation=list(map(json.loads,(out/'evaluation.jsonl').read_text().splitlines()));work=root/'work/analysis_round1/retrieval';ranks={r['question_id']:r for r in json.loads((work/'rankings.json').read_text())};chunks=json.loads((work/'chunks.json').read_text());global_tokens=np.load(work/'global_source_tokens.npy').tolist();source_tokens=json.loads((work/'source_tokens.json').read_text());prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);instructions=json.loads((root/'configs/ga_synthetic_pilot.json').read_text())['output_instructions'];reads=[]
for q in evaluation:
 s=sources[q['source_id']]
 for retrieval in ['dense_episode','dense_library','bm25_library']:
  ranked=[]
  for i in ranks[q['question_id']][retrieval]:
   chunk=chunks[i];start,end=(chunk['local_start'],chunk['local_end']) if retrieval=='dense_episode' else (chunk['start'],chunk['end']);ranked.append(Chunk(chunk['chunk_id'],start,end,chunk['text']))
  ids=source_tokens[s.source_id] if retrieval=='dense_episode' else global_tokens
  for budget in [512,1024,2048]:
   ev,meta=pack_batched(ranked,ids,tok,budget-len(tok.encode('Evidence:\n',add_special_tokens=False))-2);assert len(tok.encode('Evidence:\n'+ev,add_special_tokens=False))<=budget
   question=q['question']+'\n'+(instructions[q['answer_type']] if q['dataset']=='synthetic' else 'Give a concise answer to the question.');req=ReadRequest(q['question_id'],question,s.title,evidence=ev,max_new_tokens=q['max_new_tokens']);tokens=tok.apply_chat_template([{'role':'user','content':common_prompt(req)}],tokenize=True,add_generation_prompt=True)
   for c in ['R','H']:reads.append({'read_id':digest([q['question_id'],'generation',c,retrieval,budget]),'source_id':s.source_id,'family_id':s.family_id,'question_id':q['question_id'],'dataset':q['dataset'],'variant':'generation','condition':c,'request':asdict(req),'prompt_token_ids':tokens,'status':'scheduled' if len(tokens)+req.max_new_tokens<=32768 else 'unsupported','evidence_hash':digest(ev),'retrieval_spans':meta,'retrieval_budget':budget,'retriever':retrieval})
for name,rows in [('reads.jsonl',reads),('choice_gold.jsonl',[])]:
 text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows);path=out/name
 if path.exists():assert path.read_text()==text
 else:tmp=path.with_suffix('.tmp');tmp.write_text(text);tmp.replace(path)
write_json(out/'config.json',{'scope':'analysis_round1_retrieval','shard':a.shard,'source_count':len(sources),'conditions':['R','H'],'source_manifest_hash':file_hash(out/'sources.jsonl'),'evaluation_manifest_hash':file_hash(out/'evaluation.jsonl'),'reads_manifest_hash':file_hash(out/'reads.jsonl'),'scheduled_reads':sum(r['status']=='scheduled' for r in reads),'all_rows':len(reads),'statuses':dict(collections.Counter(r['status'] for r in reads)),'rankings_sha256':file_hash(work/'rankings.json'),'packing_sha256':file_hash(root/'src/memory_study/retrieval/packing.py')},immutable=True)
print(a.shard,len(reads),flush=True)
