import json,re
from pathlib import Path
import pytest
from memory_study.core import SourceEpisode,digest,file_hash
from memory_study.data.fixtures import derangement
ROOT=Path(__file__).resolve().parents[1]
def read(name):return [json.loads(l) for l in (ROOT/'manifests'/name).read_text().splitlines()]
@pytest.fixture(scope='module')
def tokenizer():
    from transformers import AutoTokenizer
    prep=json.loads((ROOT/'reports/artifact_preparation.json').read_text())
    return AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)

def test_actual_token_counts_complete_records_and_no_writer_annotations(tokenizer):
    sources=read('synthetic_dev_sources.jsonl');assert len(sources)==8
    all_keys=[]
    for row in sources:
        s=SourceEpisode(**row);assert s.split=='dev'
        assert len(tokenizer.encode(s.text,add_special_tokens=False))==4096
        assert len(tokenizer.encode(s.text))==4097
        records=re.findall(r'The registry entry for ([A-Z0-9]{12}) has the assigned value ([a-z]+)-([0-9]{6})\.',s.text)
        assert len(records)==32 and len({r[0] for r in records})==32 and len({r[2] for r in records})==32
        all_keys.extend(r[0] for r in records)
    assert len(set(all_keys))==256

def test_question_mapping_and_family_book_separation():
    sources={s['source_id']:s for s in read('synthetic_dev_sources.jsonl')}
    evaluation=read('synthetic_dev_evaluation.jsonl');assert len(evaluation)==128
    assert len({q['question_id'] for q in evaluation})==128
    for q in evaluation:
        assert q['evidence'] in sources[q['source_id']]['text']
        assert q['gold'] in q['evidence']
        assert q['family_id']==q['source_id'] and q['split']=='dev'
    ledger=read('synthetic_dev_construction.jsonl')
    assert len({r['book_file'] for r in ledger})==8
    assert all(len(r['record_positions'])==32 for r in ledger)
    selected=json.loads((ROOT/'manifests/stage1_synthetic_selection.json').read_text())['source_ids']
    mapping=derangement(selected)
    assert len(mapping)==4 and set(mapping)==set(mapping.values()) and all(k!=v for k,v in mapping.items())
    manifest=json.loads((ROOT/'reports/synthetic_dev_preparation.json').read_text())
    for name,expected in manifest['manifest_hashes'].items():assert file_hash(ROOT/'manifests'/name)==expected
