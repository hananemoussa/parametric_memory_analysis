"""Official BGE-M3 dense retrieval; source-only indexes and question-only queries."""
import json,time,collections
from pathlib import Path
from dataclasses import asdict
import numpy as np,torch
from transformers import AutoTokenizer
from FlagEmbedding import BGEM3FlagModel
from memory_study.core import *
from memory_study.retrieval.bm25 import chunks,Chunk
from memory_study.retrieval.official_bm25 import OfficialBM25
root=Path(__file__).resolve().parents[1];base=root/'manifests/analysis_round1';out=root/'work/analysis_round1/retrieval';out.mkdir(parents=True,exist_ok=True)
prep=json.loads((root/'reports/artifact_preparation.json').read_text());asset=json.loads((root/'reports/analysis_assets.json').read_text())['dense_retriever'];tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
ss=list(map(json.loads,(base/'sources.jsonl').read_text().splitlines()));queries=[{k:r[k] for k in ['question_id','source_id','question','dataset']} for r in map(json.loads,(base/'evaluation.jsonl').read_text().splitlines())];source_types={q['source_id']:q['dataset'] for q in queries};all_chunks=[];ids_by_source={};global_ids=[]
for source in ss:
 ids=tok.encode(source['text'],add_special_tokens=False);ids_by_source[source['source_id']]=ids;offset=len(global_ids);global_ids.extend(ids)
 for c in chunks(ids,tok,512,64):all_chunks.append({'source_id':source['source_id'],'dataset':source_types[source['source_id']],'local_start':c.start,'local_end':c.end,'chunk_id':source['source_id']+':'+c.chunk_id,'start':offset+c.start,'end':offset+c.end,'text':c.text})
assert asset.get('weight_assets_verified'), 'Pinned BGE model weights must be present and hashed'
# Pinned FlagEmbedding uses the newer Transformers dtype keyword. Translate only
# that keyword for the pinned4.51 runtime; neural code and settings stay official.
from FlagEmbedding.finetune.embedder.encoder_only.m3 import runner as native_runner
original_loader=native_runner.AutoModel.from_pretrained
def compatible_loader(*args,**kwargs):
 if 'dtype' in kwargs:kwargs['torch_dtype']=kwargs.pop('dtype')
 return original_loader(*args,**kwargs)
native_runner.AutoModel.from_pretrained=staticmethod(compatible_loader)
try:
 model=BGEM3FlagModel(str(Path(asset['files'][0]['path']).parent),use_fp16=True,devices=['cuda:0'],normalize_embeddings=True,batch_size=32,query_max_length=8192,passage_max_length=8192,return_dense=True,return_sparse=False,return_colbert_vecs=False)
finally:native_runner.AutoModel.from_pretrained=original_loader
# Native tokenizer lengths prove that the declared8192 limit never truncates a chunk/query.
assert max(len(model.tokenizer.encode(c['text'])) for c in all_chunks)<=8192
assert max(len(model.tokenizer.encode(q['question'])) for q in queries)<=8192
torch.cuda.synchronize();start=time.perf_counter();passages=model.encode_corpus([c['text'] for c in all_chunks],batch_size=32,max_length=8192)['dense_vecs'];torch.cuda.synchronize();index_seconds=time.perf_counter()-start;start=time.perf_counter();qvec=model.encode_queries([q['question'] for q in queries],batch_size=32,max_length=8192)['dense_vecs'];torch.cuda.synchronize();query_seconds=time.perf_counter()-start
np.save(out/'passage_embeddings.npy',passages);np.save(out/'query_embeddings.npy',qvec);np.save(out/'global_source_tokens.npy',np.asarray(global_ids,dtype=np.int32));write_json(out/'chunks.json',all_chunks,immutable=True);write_json(out/'source_tokens.json',ids_by_source,immutable=True)
indexes={task:OfficialBM25([Chunk(c['chunk_id'],c['start'],c['end'],c['text']) for c in all_chunks if c['dataset']==task],root) for task in set(source_types.values())};id_to_index={c['chunk_id']:i for i,c in enumerate(all_chunks)};ranks=[]
# Calling the official model's similarity method preserves its normalization/temperature conventions.
scores=model.model.compute_dense_score(torch.from_numpy(qvec).float(),torch.from_numpy(passages).float()).cpu().numpy()
for j,q in enumerate(queries):
 local=[i for i,c in enumerate(all_chunks) if c['source_id']==q['source_id']];library=[i for i,c in enumerate(all_chunks) if c['dataset']==q['dataset']]
 ordered=lambda indices:sorted(indices,key=lambda i:(-float(scores[j,i]),all_chunks[i]['chunk_id']))
 ranks.append(q|{'dense_episode':ordered(local),'dense_library':ordered(library),'bm25_library':[id_to_index[c.chunk_id] for c in indexes[q['dataset']].search(q['question'])]})
write_json(out/'rankings.json',ranks,immutable=True);write_json(root/'reports/analysis_round1/dense_index.json',{'status':'ok','model':asset['repo_id'],'revision':asset['revision'],'implementation_revision':json.loads((root/'configs/analysis_code.lock.json').read_text())['flagembedding']['revision'],'hardware':torch.cuda.get_device_name(),'source_count':len(ss),'chunk_count':len(all_chunks),'query_count':len(queries),'index_seconds':index_seconds,'query_encoding_seconds':query_seconds,'embedding_bytes':passages.nbytes,'precision':'native fp16, normalized dense embeddings','similarity':'official compute_dense_score','query_instruction':None,'max_encoder_tokens':8192,'truncation_observed':False,'compatibility_port':'Translate official FlagEmbedding dtype keyword to torch_dtype for pinnedTransformers4.51; weights and neural functions unchanged','weight_lock_sha256':file_hash(root/'configs/dense_retriever_weights.lock.json'),'indexes':'episode-only and separately reported same-dataset64-source distractor library','rankings_sha256':file_hash(out/'rankings.json'),'source_manifest_hash':file_hash(base/'sources.jsonl'),'query_fields':['question_id','source_id','question','dataset']})
print('SEALED',len(ranks),'retrieval rankings',flush=True)
