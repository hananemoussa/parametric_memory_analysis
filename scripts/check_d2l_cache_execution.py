"""Separate full-batch numerical diagnostics from exact same-policy cache checks."""
import json,os,traceback
from pathlib import Path
from dataclasses import asdict
import torch
from memory_study.core import *
from memory_study.writers.d2l import load_d2l,D2LWriter,preprocess
from memory_study.writers.d2l_cache_validation import validate_cached_execution
root=Path(__file__).resolve().parents[1];out=root/'reports/analysis_round1/d2l_cache_execution.json';report={'status':'running','job_id':os.environ.get('SLURM_JOB_ID'),'port_sha256':file_hash(root/'src/memory_study/writers/d2l_cache_validation.py'),'writer_sha256':file_hash(root/'src/memory_study/writers/d2l.py'),'fixtures':[]};write_json(out,report)
try:
 model,tok,ctx_tok,audit=load_d2l(root);writer=D2LWriter(model,ctx_tok,root/'work/analysis_round1');lock=json.loads((root/'configs/artifacts.lock.json').read_text())
 recipe=WriteRecipe('d2l',lock['models']['reader']['revision'],lock['models']['d2l']['revision'],lock['code']['d2l']['revision'],json.dumps({'purpose':'development_same_execution_cache_gate'}),report['writer_sha256'],42)
 sources=[SourceEpisode(**json.loads(l)) for l in (root/'manifests/stage1_sources.jsonl').read_text().splitlines()][:3]
 for source in sources:
  assert source.split=='dev';writer.restore_source_free_state();h=writer.write(source,recipe);ids=tok.apply_chat_template([{'role':'user','content':'Summarize the document briefly.'}],add_generation_prompt=True,tokenize=True)
  # Retain native full-batch comparison as an explicitly different execution diagnostic.
  try:full_batch=writer.validate_native(source,h,ids)
  except ValueError as error:
   assert str(error)=='D2L native/cache generation parity failed';full_batch={'native_cache_tokens_equal':False,'diagnostic':str(error)}
  same=validate_cached_execution(writer,source,h,ids)
  report['fixtures'].append({'source_id':source.source_id,'full_batch_diagnostic':full_batch,'same_execution_exact_checks':same,'memory_hash':h.artifact_hash});write_json(out,report)
 report.update(status='ok',hardware=torch.cuda.get_device_name(),interpretation='Exact fresh factors and read tokens required under declared microbatch1/CPUmerge. Full-batch quantized execution is not claimed bit-identical.');write_json(out,report)
except Exception as e:
 report.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(out,report);raise
