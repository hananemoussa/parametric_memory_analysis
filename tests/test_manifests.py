from pathlib import Path
import json
from memory_study.core import file_hash
ROOT=Path(__file__).resolve().parents[1]

def test_original_plan_and_upstream_locks():
    lock=json.loads((ROOT/'configs/artifacts.lock.json').read_text())
    assert file_hash(ROOT/'PROJECT_PLAN.txt')==lock['plan_sha256']
    assert len(lock['models'])==6 and len(lock['code'])==4
    assert all(len(s['revision'])==40 for s in lock['models'].values())

def test_entigraph_families_stay_in_one_split():
    sources=[json.loads(l) for l in (ROOT/'manifests/entigraph_sources.jsonl').read_text().splitlines()]
    assert len(sources)==266
    families={}
    for source in sources:
        families.setdefault(source['family_id'],set()).add(source['split'])
    assert len(families)==265
    assert all(len(splits)==1 for splits in families.values())
    ids={s['source_id'] for s in sources}
    questions=[json.loads(l) for l in (ROOT/'manifests/entigraph_evaluation.jsonl').read_text().splitlines()]
    assert len({q['question_id'] for q in questions})==len(questions)
    assert all(q['source_id'] in ids for q in questions)
    assert all(q['gold'] in 'ABCD' for q in questions)
