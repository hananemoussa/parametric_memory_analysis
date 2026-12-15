"""Read sealed source-specific LIFT adapters without training on reader inputs."""
import json
from pathlib import Path
from memory_study.core import *
from memory_study.writers.teacher_failure import failure_for
class LIFTReader:
 def __init__(self,model,adapters):self.model=model;self.adapters=adapters
 def activate(self,handle):
  if handle is None:
   if self.adapters:self.model.base_model.disable_adapter_layers()
   return
  handle.verify();self.model.set_adapter(self.adapters[handle.cache_key]);self.model.base_model.enable_adapter_layers();self.model.eval();self.model.requires_grad_(False)
 def generation_model(self):return self.model
 def restore_source_free_state(self):self.activate(None)
def load_lift_reader(root,sources,handle_directory=None):
 from memory_study.readers.loading import load_plain
 from peft import PeftModel
 handles={};records={};names={};failures={}
 for i,(sid,source) in enumerate(sources.items()):
  pointer=(Path(handle_directory) if handle_directory is not None else root/'artifacts/lift_handles')/f'{sid}.json'
  failure=failure_for(root,sid,source.source_hash)
  if failure:
   assert not pointer.exists(), 'Source cannot have both sealed memory and sealed teacher failure'
   failures[sid]=failure['exception'];continue
  record=json.loads(pointer.read_text());h=MemoryHandle(**record['handle']);h.verify()
  assert h.source_hash==source.source_hash and record['export_reload_logits_equal']
  assert file_hash(Path(h.artifact_path).parent/'adapter_config.json')==record['adapter_config_sha256']
  handles[sid]=h;records[sid]=record;names[h.cache_key]=f'source_{i}'
 base,tok,_=load_plain(root);model=base
 if handles:
  first=next(iter(handles.values()));model=PeftModel.from_pretrained(base,Path(first.artifact_path).parent,adapter_name=names[first.cache_key],is_trainable=False)
 for h in list(handles.values())[1:]:model.load_adapter(Path(h.artifact_path).parent,adapter_name=names[h.cache_key],is_trainable=False)
 model.eval();model.requires_grad_(False);writer=LIFTReader(model,names);writer.activate(None)
 return model,tok,writer,handles,{'sealed_sources':len(handles),'writer_failures':failures,'export_reload_checks':all(r['export_reload_logits_equal'] for r in records.values()),'port':'official general-QA LIFT-LoRA on Mistral; cached-QA native training; literal system folding'}
