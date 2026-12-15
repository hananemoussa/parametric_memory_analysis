"""Download selected existing PG-19 validation assets; build eight dev families only."""
import argparse,json,urllib.request
from dataclasses import asdict
from pathlib import Path
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.data.synthetic import assemble_records
p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve();cfg=json.loads(Path(a.config).read_text());prep=json.loads((root/'reports/artifact_preparation.json').read_text());spec=prep['datasets']['pg19']
listing=Path(hf_hub_download(spec['repo_id'],revision=spec['revision'],repo_type='dataset',filename='data/validation_files.txt'))
ordered=sorted(listing.read_text().splitlines(),key=lambda name:digest({'seed':cfg['split_seed'],'book':name}))
tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
cache=root/'.cache/study_data/pg19';cache.mkdir(parents=True,exist_ok=True)
sources=[];evaluation=[];ledger=[];excluded=[]
for filename in ordered:
    # Read only an existing URL enumerated by the pinned PG-19 validation file.
    if filename.startswith('/') or '..' in Path(filename).parts:raise ValueError('Unexpected PG-19 asset name')
    url='https://storage.googleapis.com/deepmind-gutenberg/'+filename
    local=cache/Path(filename).name
    if not local.exists():
        with urllib.request.urlopen(url,timeout=120) as response:
            data=response.read(20*1024*1024+1)
        if len(data)>20*1024*1024:raise ValueError('Book exceeds preparation download cap')
        temp=local.with_suffix('.tmp');temp.write_bytes(data);temp.replace(local)
    book=local.read_text(encoding='utf-8');tokens=len(tok.encode(book,add_special_tokens=False))
    if tokens<cfg['minimum_book_tokens']:
        excluded.append({'filename':filename,'reason':'source-only eligibility: insufficient length for reserved later variants','tokens':tokens,'sha256':file_hash(local)});continue
    index=len(sources);sid=f'synthetic-dev-{index:02d}'
    source,questions,entry=assemble_records(tok,book,cfg['split_seed']+1000+index,sid,cfg['source_tokens'])
    sources.append(asdict(source));evaluation.extend(questions)
    ledger.append(entry|{'dataset_repo':spec['repo_id'],'dataset_revision':spec['revision'],'dataset_split':'validation','book_file':filename,'book_url':url,'book_sha256':file_hash(local),'book_tokens':tokens,'reserved_for':'development only; future test books must be disjoint','source_id':sid,'family_id':sid,'split':'dev'})
    if len(sources)==cfg['families']:break
if len(sources)!=cfg['families']:raise ValueError('Not enough eligible validation books')
for name,rows in [('synthetic_dev_sources.jsonl',sources),('synthetic_dev_evaluation.jsonl',evaluation),('synthetic_dev_construction.jsonl',ledger)]:
    path=root/'manifests'/name;content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
    if path.exists() and path.read_text()!=content:raise ValueError('Frozen development manifest conflict: '+name)
    path.write_text(content)
from memory_study.data.fixtures import derangement
write_json(root/'manifests/synthetic_dev_wrong_sources.json',derangement([s['source_id'] for s in sources]),immutable=True)
write_json(root/'manifests/stage1_synthetic_selection.json',{'source_ids':[s['source_id'] for s in sources[:4]],'selection':'first four preregistered development family indices; no model-performance selection','remaining_dev_sources':'reserved development validation','natural_sources':'pending'},immutable=True)
report={'status':'ok','scope':'development_data_only_no_model_results','source_families':len(sources),'source_tokens_each':cfg['source_tokens'],'records_per_source':32,'questions':len(evaluation),'stage1_synthetic_sources':4,'pg19_revision':spec['revision'],'validation_list_sha256':file_hash(listing),'distinct_books':len({r['book_file'] for r in ledger}),'excluded_by_length':excluded,'config_hash':digest(cfg),'manifest_hashes':{name:file_hash(root/'manifests'/name) for name in ['synthetic_dev_sources.jsonl','synthetic_dev_evaluation.jsonl','synthetic_dev_construction.jsonl']},'pending':['forced-choice evaluation objects','joint natural-source selection/exposure checks','five-band anchor counterbalancing for the frozen test construction','paired length/load variants']}
write_json(root/'reports/synthetic_dev_preparation.json',report);print(json.dumps(report,indent=2))
