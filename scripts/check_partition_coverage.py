import json
from pathlib import Path
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.writers.partition_shift import shifted_offsets,preprocess_d2l_shifted
from memory_study.writers.ga_sequential import balanced_layout
from memory_study.writers.d2l import BASE
root=Path(__file__).resolve().parents[1];prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);tok.pad_token_id=tok.eos_token_id;tok.chat_template=Path(str(root/'third_party/d2l/chat_templates'/BASE)+'.jinja').read_text().replace('    ','').replace('\n','');rows=[]
for s in map(json.loads,(root/'manifests/analysis_round1/variants/sources.jsonl').read_text().splitlines()):
 if not s['source_id'].endswith('--length16384'):continue
 source=SourceEpisode(**s);fields,coverage=preprocess_d2l_shifted(source,tok);ids=tok.encode(source.text);native=balanced_layout(len(ids));offsets=shifted_offsets(len(ids),native['window_size']);assert [i for start,end in offsets for i in range(start,end)]==list(range(len(ids)));assert all(0<end-start<=native['window_size'] for start,end in offsets)
 rows.append({'source_id':source.source_id,'source_hash':source.source_hash,'d2l_chunks':coverage['n_chunks'],'d2l_all_tokens_covered_once':coverage['all_native_tokens_covered_once'],'ga_chunks':len(offsets),'ga_all_tokens_covered_once':True})
assert len(rows)==64;write_json(root/'reports/analysis_round1/partition_coverage.json',{'status':'ok','families':64,'checks':rows,'intervention_sha256':file_hash(root/'src/memory_study/writers/partition_shift.py')});print('PASS64 paired native-token coverage audits')
