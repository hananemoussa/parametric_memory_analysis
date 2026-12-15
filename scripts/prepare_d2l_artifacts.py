"""Download only the pinned Mistral D2L checkpoint and verify runtime imports."""
import argparse,importlib.metadata,json,os,traceback
from pathlib import Path
from huggingface_hub import hf_hub_download
from memory_study.core import file_hash,write_json
p=argparse.ArgumentParser();p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve();lock=json.loads((root/'configs/artifacts.lock.json').read_text());report={'status':'preparing','model':lock['models']['d2l'],'files':[],'slurm_job_id':os.environ.get('SLURM_JOB_ID')}
try:
    for filename in ['mistral_7b_d2l/args.yaml','mistral_7b_d2l/checkpoint-20000/pytorch_model.bin']:
        path=hf_hub_download(**lock['models']['d2l'],filename=filename)
        report['files'].append({'file':filename,'path':path,'sha256':file_hash(path),'bytes':Path(path).stat().st_size})
        write_json(root/'reports/d2l_preparation.json',report)
    from ctx_to_lora.modeling.hypernet import ModulatedPretrainedModel
    from ctx_to_lora.modeling.lora_merger import combine_lora
    from ctx_to_lora.data.collator import generation_collator
    report.update(status='environment_and_checkpoint_ready',versions={x:importlib.metadata.version(x) for x in ['torch','transformers','peft','accelerate','vllm','tokenizers','flash-attn','bitsandbytes']},native_lock_sha256=file_hash(root/'third_party/d2l/uv.lock'),checkpoint_loaded_on_gpu=False,remaining='Implement pinned Mistral preprocessing/batched writer and native parity checks.')
except Exception as e:
    report.update(status='writer_error',exception=str(e),traceback=traceback.format_exc());write_json(root/'reports/d2l_preparation.json',report);raise
write_json(root/'reports/d2l_preparation.json',report);print(json.dumps(report,indent=2))
