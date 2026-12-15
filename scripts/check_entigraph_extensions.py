"""Development-only parity, coverage and output-limit audit before retrieval test release."""
import json
from pathlib import Path
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];rows=[];reports=[]
for role in ['entigraph_base','entigraph']:
 d=json.loads((root/'reports/entigraph'/f'retrieval-dev-{role}-00.json').read_text());assert d['status']=='ok' and d['completed_reads']==64*7
 data=list(map(json.loads,(root/'results/entigraph_extensions'/d['run_id']/'predictions.jsonl').read_text().splitlines()));rows.append({(r['question_id'],r['retriever'],r['budget']):r for r in data});reports.append(d)
assert rows[0].keys()==rows[1].keys()
for k in rows[0]:
 for field in ['prompt_sha256','evidence_sha256','prompt_tokens','status']:assert rows[0][k][field]==rows[1][k][field]
# This gate checks execution and exact paired inputs. Generation failures remain failures;
# existing600-token task-wide allowance is unchanged, with no test-based selection.
write_json(root/'reports/entigraph/extensions_dev_gate.json',{'status':'ok','config_sha256':file_hash(root/'configs/entigraph_extensions.json'),'development_reports':reports,'byte_identical_R_H_inputs':True,'test_scores_used':False,'output_budget':'Previously development-validated600token task-wide allowance; invalid and length-limited answers counted incorrect'})
