"""Full encoded-corpus BM25/BGE-M3 index and immutable paired R/H read manifests."""
import json,time,gzip,collections,os
from pathlib import Path
from dataclasses import asdict
import numpy as np,torch
from transformers import AutoTokenizer
from FlagEmbedding import BGEM3FlagModel
from memory_study.core import digest,file_hash,write_json
from memory_study.retrieval.bm25 import chunks,Chunk
from memory_study.retrieval.official_bm25 import OfficialBM25
from memory_study.retrieval.packing import pack_batched
from memory_study.evaluation.entigraph_extensions import evidence_prompt,retrieval_query
root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'configs/entigraph_extensions.json').read_text());out=root/'manifests/entigraph_extensions';out.mkdir(exist_ok=True);work=root/'work/analysis_round1/entigraph_extensions';work.mkdir(parents=True,exist_ok=True)
assets=json.loads((root/'reports/entigraph_artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(assets['models']['entigraph_base']['local_path'],local_files_only=True)
source_rows=list(map(json.loads,(root/'manifests/entigraph_sources.jsonl').read_text().splitlines()));sources={r['source_id']:r for r in source_rows};unique={}
for row in source_rows:unique.setdefault(row['text_sha256'],row)
assert len(unique)==265
all_chunks=[];global_ids=[]
for s in unique.values():
 ids=tok.encode(s['text'],add_special_tokens=False);offset=len(global_ids);global_ids.extend(ids)
 for c in chunks(ids,tok,512,64):all_chunks.append(Chunk(s['source_id']+':'+c.chunk_id,offset+c.start,offset+c.end,c.text))
np.save(work/'source_tokens.npy',np.asarray(global_ids,dtype=np.int32));write_json(work/'chunks.json',[asdict(c) for c in all_chunks],immutable=True)
# Only question text enters retrieval; all visible options and gold labels are excluded.
qs=list(map(json.loads,(root/'manifests/entigraph_evaluation.jsonl').read_text().splitlines()));queries=[retrieval_query(q) for q in qs]
asset=json.loads((root/'reports/analysis_assets.json').read_text())['dense_retriever'];assert asset['weight_assets_verified']
from FlagEmbedding.finetune.embedder.encoder_only.m3 import runner as native_runner
original=native_runner.AutoModel.from_pretrained
def loader(*args,**kwargs):
 if 'dtype' in kwargs:kwargs['torch_dtype']=kwargs.pop('dtype')
 return original(*args,**kwargs)
native_runner.AutoModel.from_pretrained=staticmethod(loader)
try:model=BGEM3FlagModel(str(Path(asset['files'][0]['path']).parent),use_fp16=True,devices=['cuda:0'],normalize_embeddings=True,batch_size=32,query_max_length=8192,passage_max_length=8192,return_dense=True,return_sparse=False,return_colbert_vecs=False)
finally:native_runner.AutoModel.from_pretrained=original
assert max(len(model.tokenizer.encode(x)) for x in queries+[c.text for c in all_chunks])<=8192
start=time.perf_counter();passages=model.encode_corpus([c.text for c in all_chunks],batch_size=32,max_length=8192)['dense_vecs'];torch.cuda.synchronize();index_seconds=time.perf_counter()-start
start=time.perf_counter();qvec=model.encode_queries(queries,batch_size=32,max_length=8192)['dense_vecs'];torch.cuda.synchronize();query_seconds=time.perf_counter()-start
np.save(work/'passage_embeddings.npy',passages);np.save(work/'query_embeddings.npy',qvec)
# Native normalized dense similarity, batched on CPU; deterministic ID tie breaks.
bm=OfficialBM25(all_chunks,root);ranking=[];t=time.perf_counter()
for i in range(0,len(qs),64):
 scores=model.model.compute_dense_score(torch.from_numpy(qvec[i:i+64]).float(),torch.from_numpy(passages).float()).cpu().numpy()
 for j,q in enumerate(qs[i:i+64]):
  order=sorted(range(len(all_chunks)),key=lambda k:(-float(scores[j,k]),all_chunks[k].chunk_id))
  ranking.append({'question_id':q['question_id'],'dense':[all_chunks[k].chunk_id for k in order[:32]],'bm25':[c.chunk_id for c in bm.search(retrieval_query(q))[:32]]})
search_seconds=time.perf_counter()-t
#32chunks exceed every2048-token packed budget even after overlap removal; packing asserts fill.
write_json(work/'rankings.json',ranking,immutable=True);lookup={c.chunk_id:c for c in all_chunks};ranks={r['question_id']:r for r in ranking}
report={'status':'index_ready','source_articles':265,'source_records':266,'chunks':len(all_chunks),'query_count':len(qs),'query_fields':['question'],'corpus_scope':'entire encoded corpus; exact duplicate text indexed once','dense_model':asset['repo_id'],'dense_revision':asset['revision'],'dense_weight_lock_sha256':file_hash(root/'configs/dense_retriever_weights.lock.json'),'index_seconds':index_seconds,'query_seconds':query_seconds,'ranking_seconds':search_seconds,'embedding_bytes':passages.nbytes,'hardware':torch.cuda.get_device_name(),'config_sha256':file_hash(root/'configs/entigraph_extensions.json'),'source_sha256':file_hash(root/'manifests/entigraph_sources.jsonl'),'question_sha256':file_hash(root/'manifests/entigraph_evaluation.jsonl'),'index_artifacts':{f.name:file_hash(f) for f in work.glob('*') if f.is_file()},'code':{str(Path(__file__).relative_to(root)):file_hash(Path(__file__))},'R_H_parity':'Both roles consume the same CPU-packed sealed prompt/evidence rows','settings_selection':'Frozen plan values only; no closed-book test scores used'}
write_json(root/'reports/entigraph/extensions_index.json',report);print('Source-only index ready for parallel CPU packing',flush=True)
