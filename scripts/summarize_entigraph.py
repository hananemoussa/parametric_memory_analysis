"""PanelB paired test estimates; failed/missing shards remain explicit."""
import json,collections
from pathlib import Path
from memory_study.core import write_json,file_hash
from memory_study.analysis.round_axes import paired
root=Path(__file__).resolve().parents[1];rows={};progress=[];table=[];contrasts=[]
for role in ['entigraph_base','entigraph']:
 rows[role]=[]
 for shard in range(4):
  path=root/f'reports/entigraph/test-{role}-{shard:02d}.json'
  status=json.loads(path.read_text()) if path.exists() else {'status':'missing'}
  progress.append({'role':role,'shard':shard,'status':status['status']})
  if status['status']!='ok':continue
  data=root/'results/entigraph'/status['run_id']/'predictions.jsonl';assert file_hash(data)==status['predictions_sha256'];rows[role].extend(map(json.loads,data.read_text().splitlines()))
 for variant in ['original','option_rotation']:
  rr=[r for r in rows[role] if r['variant']==variant];n=len(rr);v=sum(r['valid'] for r in rr);c=sum(r['correct'] for r in rr)
  table.append({'role':role,'variant':variant,'questions':n,'expected_questions':3677,'correct':c,'unconditional_accuracy':c/n if n else None,'native_attempted_accuracy':c/v if v else None,'invalid_outputs':n-v,'output_limit_samples':sum(r['output_limit_samples'] for r in rr)})
 if rows[role]:contrasts.append({'contrast':'option_rotation - original','role':role,'estimate':paired([r for r in rows[role] if r['variant']=='option_rotation'],[r for r in rows[role] if r['variant']=='original'],score='correct')})
for variant in ['original','option_rotation']:
 aa=[r for r in rows['entigraph'] if r['variant']==variant];bb=[r for r in rows['entigraph_base'] if r['variant']==variant]
 assert {(r['question_id'],r['prompt_sha256']) for r in aa}&{(r['question_id'],r['prompt_sha256']) for r in bb} or not aa or not bb
 # Check every shared question has exactly the same prompt, not just one intersection.
 base={r['question_id']:r['prompt_sha256'] for r in bb}
 assert all(r['question_id'] not in base or base[r['question_id']]==r['prompt_sha256'] for r in aa)
 contrasts.append({'contrast':'EntiGraph - base','variant':variant,'estimate':paired(aa,bb,score='correct')})
write_json(root/'reports/entigraph/results.json',{'panel':'B','progress':progress,'table':table,'paired_article_family_contrasts':contrasts,'interpretation':'Family-macro paired intervals and question-micro accuracy are distinct. Same released checkpoint; intervals do not measure training-run variation. Partial results are not full-test estimates.'})
print('EntiGraph PanelB report updated; completed shards',sum(p['status']=='ok' for p in progress))
