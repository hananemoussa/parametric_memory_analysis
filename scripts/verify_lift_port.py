import argparse,json
from pathlib import Path
from transformers import AutoTokenizer
from memory_study.core import write_json
from memory_study.writers.lift_port import verify_assistant_mask
p=argparse.ArgumentParser();p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve();prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
result=verify_assistant_mask(tok);write_json(root/'reports/lift_tokenizer_port.json',result);print(json.dumps(result,indent=2))
