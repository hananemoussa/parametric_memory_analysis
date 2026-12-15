"""Parallel CPU execution of the unchanged exact token-prefix evidence packer."""
import argparse,json,gzip,collections
from pathlib import Path
import numpy as np
from transformers import AutoTokenizer
from memory_study.core import digest,file_hash,write_json
from memory_study.retrieval.bm25 import Chunk
from memory_study.retrieval.packing import pack_batched
from memory_study.evaluation.entigraph_extensions import evidence_prompt
p=argparse.ArgumentParser();p.add_argument('--part',type=int,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'configs/entigraph_extensions.json').read_text());work=root/'work/analysis_round1/entigraph_extensions';assets=json.loads((root/'reports/entigraph_artifact_preparation.json').read_text());index=json.loads((root/'reports/entigraph/extensions_index.json').read_text());assert index['status']=='index_ready'
for name,h in index['index_artifacts'].items():assert file_hash(work/name)==h
sources={s['source_id']:s for s in map(json.loads,(root/'manifests/entigraph_sources.jsonl').read_text().splitlines())};qs=[q for i,q in enumerate(map(json.loads,(root/'manifests/entigraph_evaluation.jsonl').read_text().splitlines())) if i%32==a.part];tok=AutoTokenizer.from_pretrained(assets['models']['entigraph_base']['local_path'],local_files_only=True);global_ids=np.load(work/'source_tokens.npy').tolist();lookup={r['chunk_id']:Chunk(**r) for r in json.loads((work/'chunks.json').read_text())};ranks={r['question_id']:r for r in json.loads((work/'rankings.json').read_text())};cache=work/'packing'/digest([index['index_artifacts'],file_hash(Path(__file__)),file_hash(root/'src/memory_study/retrieval/packing.py'),cfg]);cache.mkdir(parents=True,exist_ok=True)
report={'status':'running','part':a.part,'questions':len(qs),'completed_questions':0,'code_sha256':file_hash(Path(__file__))};status=root/'reports/entigraph'/f'packing-{a.part:02d}.json';write_json(status,report);rows=[]
for q in qs:
 dest=cache/(q['question_id']+'.json')
 if dest.exists():batch=json.loads(dest.read_text())
 else:
  batch=[]
  for retriever in ['bm25','dense']:
   ranked=[lookup[k] for k in ranks[q['question_id']][retriever]]
   for budget in cfg['evidence_budgets']:
    evidence,spans=pack_batched(ranked,global_ids,tok,budget-len(tok.encode('Evidence:\n',add_special_tokens=False))-2);assert len(tok.encode('Evidence:\n'+evidence,add_special_tokens=False))<=budget;assert len(tok.encode(evidence,add_special_tokens=False))>budget-50
    prompt=evidence_prompt(q,evidence);length=len(tok.encode(prompt));assert length+cfg['max_new_tokens']<=8192
    batch.append({'question_id':q['question_id'],'source_id':q['source_id'],'family_id':q['family_id'],'split':q['split'],'retriever':retriever,'budget':budget,'prompt':prompt,'prompt_tokens':length,'prompt_sha256':digest(prompt),'evidence_sha256':digest(evidence),'spans':spans,'status':'scheduled'})
  prompt=evidence_prompt(q,sources[q['source_id']]['text']);length=len(tok.encode(prompt));state='scheduled' if length+cfg['max_new_tokens']<=8192 else 'unsupported';batch.append({'question_id':q['question_id'],'source_id':q['source_id'],'family_id':q['family_id'],'split':q['split'],'retriever':'full_source','budget':None,'prompt':prompt if state=='scheduled' else None,'prompt_tokens':length,'prompt_sha256':digest(prompt),'evidence_sha256':digest(sources[q['source_id']]['text']),'status':state});write_json(dest,batch,immutable=True)
 rows+=batch;report['completed_questions']+=1;write_json(status,report)
outputs={};out=root/'manifests/entigraph_extensions'
for split in ['dev','test']:
 path=out/f'{split}_part-{a.part:02d}.jsonl.gz'
 with gzip.open(path,'wt') as f:
  for r in rows:
   if r['split']==split:f.write(json.dumps(r)+'\n')
 outputs[split]={'path':str(path.relative_to(root)),'sha256':file_hash(path),'rows':sum(r['split']==split for r in rows)}
report.update(status='ok',outputs=outputs,config_sha256=index['config_sha256']);write_json(status,report)
