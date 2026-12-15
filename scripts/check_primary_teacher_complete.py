"""Barrier verifies every source is sealed or explicitly failed, never fills missing data."""
import json
from pathlib import Path
from memory_study.core import file_hash,write_json
from memory_study.writers.teacher_failure import failure_for
root=Path(__file__).resolve().parents[1];rows=[]
for source in map(json.loads,(root/'manifests/analysis_round1/lift_teacher_sources.jsonl').read_text().splitlines()):
 failure=failure_for(root,source['source_id'],source['source_hash'])
 if failure:rows.append(failure);continue
 directory=Path(source['directory']);record=json.loads((directory/'complete.json').read_text())
 assert record['source_hash']==source['source_hash'] and record['qa_sha256']==file_hash(directory/'qa.jsonl')
 rows.append(record)
assert len(rows)==192
write_json(root/'reports/analysis_round1/primary_teacher_completion.json',{'status':'complete','sources':len(rows),'successful':sum(r['status']=='ok' for r in rows),'writer_failures':[r['source_id'] for r in rows if r['status']=='writer_error']})
