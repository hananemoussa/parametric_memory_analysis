"""Development-only fixed budget validation; retain nonterminating outputs as wrong."""
import json
from pathlib import Path
from memory_study.core import write_json,file_hash
root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'configs/entigraph_eval.json').read_text());reports=[];diagnostics=[]
for role in ['entigraph_base','entigraph']:
 r=json.loads((root/f'reports/entigraph/dev-{role}-00.json').read_text());assert r['status']=='ok' and r['questions']==932 and r['completed_reads']==932
 assert r['config_sha256']==file_hash(root/'configs/entigraph_eval.json');reports.append(r)
 if cfg['max_new_tokens']==600:
  oldrun=cfg['budget_calibration']['previous_development_runs'][role]
  old={q['question_id']:q for q in map(json.loads,(root/'results/entigraph'/oldrun/'predictions.jsonl').read_text().splitlines())}
  new=list(map(json.loads,(root/'results/entigraph'/r['run_id']/'predictions.jsonl').read_text().splitlines()))
  assert len(new)==len(old)==932 and all(old[q['question_id']]['prompt_sha256']==q['prompt_sha256'] for q in new)
  diagnostics.append({'role':role,'initial_output_limit_questions':sum(q['output_limit_samples']>0 for q in old.values()),'previously_truncated_now_valid':sum(old[q['question_id']]['output_limit_samples']>0 and q['valid'] for q in new),'remaining_length_limited':sum(q['output_limit_samples']>0 for q in new),'all_invalid_counted_in_denominator':all(s['questions']==932 and s['valid']<=932 for s in r['summaries'])})
productive=any(d['previously_truncated_now_valid']>0 for d in diagnostics)
limited=any(s['output_limit_rate']>0 for r in reports for s in r['summaries'])
ok=not limited if cfg['max_new_tokens']==300 else productive
status={'status':'ok' if ok else 'budget_review_required','config_sha256':file_hash(root/'configs/entigraph_eval.json'),'max_new_tokens':cfg['max_new_tokens'],'development_runs':[r['run_id'] for r in reports],'test_scores_accessed':False,'completion_diagnostics':diagnostics,'reason':'600token task-wide budget justified by valid completions truncated at300; remaining failures counted incorrect' if productive else 'No length-limited responses' if not limited else 'Extended budget has not demonstrated valid additional completion'}
write_json(root/'reports/entigraph/dev_gate.json',status);assert ok,status
