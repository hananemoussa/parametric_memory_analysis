"""Lossless repair of one valid JSONL cache incompatible with str.splitlines Unicode rules."""
import json,hashlib,zipfile,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1];sid='repoqa-153e1def868b7dd01b21';source=next(r for r in map(json.loads,(root/'manifests/analysis_round1/benchmarks/lift_teacher_sources.jsonl').read_text().splitlines()) if r['source_id']==sid);directory=Path(source['directory']);qa=directory/'qa.jsonl';done=directory/'complete.json';record=json.loads(done.read_text());raw=qa.read_text();old_hash=hashlib.sha256(raw.encode()).hexdigest();assert old_hash==record['qa_sha256'];assert not (root/'artifacts/lift_handles'/f'{sid}.json').exists()
# JSON Lines uses LF, not all Unicode characters recognized by Python splitlines.
rows=[json.loads(line) for line in raw.split('\n') if line];assert len(rows)==record['requests'];assert sum(len(r['qa_list']) for r in rows)==record['qa_pairs']
try:[json.loads(line) for line in raw.splitlines()]
except json.JSONDecodeError:pass
else:raise ValueError('No serialization repair needed')
archive=root/'artifacts/analysis_round1/teacher_archives'/f'{sid}-before-jsonlines-repair.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:z.writestr('qa.jsonl',raw);z.write(done,'complete.json')
fixed=''.join(json.dumps(r,ensure_ascii=True,separators=(',',':'))+'\n' for r in rows);assert [json.loads(l) for l in fixed.splitlines()]==rows
new_hash=hashlib.sha256(fixed.encode()).hexdigest();temp=qa.with_suffix('.repair.tmp');temp.write_text(fixed);temp.replace(qa)
record.update(qa_sha256=new_hash,serialization_repair={'original_qa_sha256':old_hash,'archive':str(archive),'parsed_records_identical':True,'requests_regenerated':0,'reason':'Escape Unicode line-separator characters so str.splitlines preserves physical JSON Lines records'});done.write_text(json.dumps(record,indent=2)+'\n')
report=record|{'source_id':sid,'repaired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};(root/'reports/teacher_jsonlines_repair.json').write_text(json.dumps(report,indent=2)+'\n');print('Verified unchanged teacher QA',len(rows),'records',record['qa_pairs'],'pairs')
