"""Independent native tokenization and byte conservation audit of sealed placements."""
import json,math
from pathlib import Path
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.writers.d2l import preprocess
from memory_study.data.babilong_placement import extract_atoms
root=Path(__file__).resolve().parents[1];folder=root/'manifests/analysis_round1/controlled_babilong';prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);tok.pad_token_id=tok.eos_token_id;tok.chat_template=(root/'third_party/d2l/chat_templates/mistralai/Mistral-7B-Instruct-v0.2.jinja').read_text().replace('    ','').replace('\n','')
sources={s.source_id:s for s in (SourceEpisode(**json.loads(l)) for l in (folder/'sources.jsonl').read_text().splitlines())};rows=[]
assets=json.loads((root/'reports/analysis_assets.json').read_text());originals={};annotations={}
for task in ['qa1','qa2','qa3']:
 asset=next(f for f in assets['babilong']['files'] if '/'+task+'/' in f['file']);originals[task]=json.loads(Path(asset['path']).read_text());annotations[task]=json.loads((root/f'manifests/analysis_round1/babilong_support_test/{task}.json').read_text())['instances']
for row in map(json.loads,(folder/'construction.jsonl').read_text().splitlines()):
 source=sources[row['source_id']];assert source.source_hash==row['source_hash'];fields,coverage=preprocess(source,tok);audit=row['native_writer_coverage']['d2l'];n=len(coverage['native_token_ids']);assert n==audit['source_framed_tokens'];assert math.ceil(n/coverage['n_chunks'])==audit['width'];assert coverage['all_native_tokens_covered_once'];assert len(tok.encode(source.text,add_special_tokens=False))==row['original_tokens']==row['new_tokens']
 # Recover moved atoms using original separator lengths. A final original fact
 # may have no separator; inferring one at its new position consumes distractor bytes.
 task=source.source_id.split('-')[1];index=row['official_index'];original=originals[task][index]['input'];annotation=annotations[task][index]
 assert digest(original)==annotation['source_sha256']
 atoms,hay=extract_atoms(original,annotation['fact_char_spans']);assert digest(hay)==row['distractor_sha256']
 assert len(atoms)==len(row['fact_char_spans']);recovered=[];cursor=0
 for (lo,hi),atom in zip(row['fact_char_spans'],atoms):
  assert source.text[lo:lo+len(atom)]==atom and source.text[lo:hi]==atom.rstrip()
  recovered.append(source.text[cursor:lo]);cursor=lo+len(atom)
 recovered.append(source.text[cursor:]);assert ''.join(recovered)==hay
 rows.append({'source_id':source.source_id,'source_hash':source.source_hash,'native_d2l_framed_tokens':n,'all_tokens_covered_once':True,'distractor_bytes_hash_verified':True})
assert len(rows)==318
write_json(root/'reports/analysis_round1/controlled_babilong_data_audit.json',{'status':'ok','sources':len(rows),'families':159,'checks':rows,'audit_code_sha256':file_hash(__file__),'construction_code_sha256':file_hash(root/'src/memory_study/data/babilong_placement.py')});print('PASS318 controlled-source native coverage and byte conservation audits')
