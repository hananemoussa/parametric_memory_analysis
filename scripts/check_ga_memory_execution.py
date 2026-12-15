"""GPU gate: unchanged native16K factors, then full128K shape execution."""
import json,os,gc,time,traceback
from pathlib import Path
import torch
from memory_study.core import SourceEpisode,file_hash,write_json
from memory_study.readers.loading import load_plain,attach_ga
from memory_study.writers.ga import GAWriter,move,weights_hash
from memory_study.writers.ga_sequential import encode_sequential
from memory_study.writers.ga_memory_execution import install,restore,source_only_output_elision
root=Path(__file__).resolve().parents[1];path=root/'reports/analysis_round1/ga_memory_execution.json';report={'status':'running','job_id':os.environ.get('SLURM_JOB_ID'),'port_sha256':file_hash(root/'src/memory_study/writers/ga_memory_execution.py'),'audit_sha256':file_hash(__file__),'source':'Artificial development shape fixtures; no test questions or scores'}
write_json(path,report)
try:
 base,tok,prep=load_plain(root);model=attach_ga(base,prep);writer=GAWriter(model,tok,root)
 def source(n):
  ids=tok.encode('A neutral sentence describes a quiet room and a wooden desk.\n'*(n//8+100),add_special_tokens=False)[:n];text=tok.decode(ids,skip_special_tokens=False);assert len(tok.encode(text,add_special_tokens=False))==n
  return SourceEpisode('ga-memory-shape-'+str(n),'ga-memory-shape','dev','Memory execution fixture',text)
 writer.restore_source_free_state();native,stats,rng,cov=encode_sequential(model,tok,source(16384));expected=weights_hash(native);del native,stats,rng;writer.restore_source_free_state();gc.collect();torch.cuda.empty_cache()
 changed=install(model,max_bytes=32*1024**2,min_segments=1)
 with source_only_output_elision(model):actual,stats,rng,cov=encode_sequential(model,tok,source(16384))
 report['native16k_factors_bit_equal']=weights_hash(actual)==expected;assert report['native16k_factors_bit_equal'];del actual,stats,rng;restore(changed);writer.restore_source_free_state();gc.collect();torch.cuda.empty_cache();write_json(path,report)
 changed=install(model);torch.cuda.reset_peak_memory_stats();start=time.perf_counter()
 with source_only_output_elision(model):actual,stats,rng,cov=encode_sequential(model,tok,source(128000))
 torch.cuda.synchronize()
 report.update(status='ok',full128k_write_seconds=time.perf_counter()-start,peak_allocated_bytes=torch.cuda.max_memory_allocated(),source_tokens=cov['source_tokens_without_special'],chunks=cov['num_chunks'],factor_hash=weights_hash(actual),hardware=torch.cuda.get_device_name(),all_tokens_covered_once=sum(sum(m) for m in cov['attention_mask'][0])==cov['writer_tokens_including_special']);assert report['all_tokens_covered_once'];write_json(path,report)
except Exception as e:
 report.update(status='failed',exception=str(e),traceback=traceback.format_exc());write_json(path,report);raise
