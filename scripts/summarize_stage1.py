"""Collect completed matched development runs; measured costs retain missing components."""
import json,collections
from pathlib import Path
from memory_study.core import *
root=Path(__file__).resolve().parents[1];summary={'scope':'eight-source matched development pilot','methods':{},'cost_limitations':['Read jobs keep a plain reader and method model resident together; peak allocation is operational, not isolated deployment residency.','Teacher cold-start overhead is recorded in Slurm/server logs separately from per-source requests.','Retrieved evidence/index preparation and persistent KV-cache deployment costs need separate profiling.','No long-context runtime extrapolation beyond the measured sources is asserted.']};lines=['# Matched Stage 1 development pilot','','Four synthetic 4K, two QASPER, two MultiFieldQA sources; 73 generation questions and 64 structured recognition questions.','']
for method in ['ga','d2l','lift']:
 status=json.loads((root/f'reports/stage1_{method}.json').read_text());assert status['status'] in ['ok','completed_with_failures'];out=root/'results'/status['run_id'];pred=[json.loads(l) for l in (out/'predictions.jsonl').read_text().splitlines()];analysis=json.loads((root/f'reports/stage1_{method}_analysis.json').read_text());memory=[]
 if method=='lift':records=[json.loads(f.read_text()) for f in (root/'artifacts/lift_handles').glob('*.json')]
 else:
  records=[]
  for f in out.glob('write-*.json'):
   data=json.loads(f.read_text())
   if data['status']=='ok':records.append(json.loads((Path(data['handle']['artifact_path']).parent/'record.json').read_text()))
 for r in records:memory.append({'source_id':r['handle']['source_id'],'bytes':r['serialized_bytes'],'inference_write_seconds':r.get('write_inference_seconds'),'training_seconds':r.get('training_seconds_cached_qa'),'teacher_seconds':r.get('teacher_generation_seconds'),'training_steps':r.get('steps'),'memory_hash':r['handle']['artifact_hash']})
 groups=collections.defaultdict(list)
 for r in pred:
  if r['resource_status']=='ok':groups[r['condition'],r['variant']].append(r['seconds'])
 summary['methods'][method]={'run_id':status['run_id'],'status':status['status'],'status_counts':dict(collections.Counter(r['resource_status'] for r in pred)),'memory_records':memory,'read_seconds':[{'condition':k[0],'variant':k[1],'n':len(v),'total':sum(v),'mean':sum(v)/len(v)} for k,v in sorted(groups.items())],'score_table':analysis['table']}
 lines += [f'## {method.upper()}', '',f"Run `{status['run_id']}`: {status['status']}; {status['completed_predictions']}/1092 reads completed.",'',f'Detailed scores: [stage1_{method}_results.md](stage1_{method}_results.md). Paired family contrasts: [stage1_{method}_contrasts.json](stage1_{method}_contrasts.json).','']
summary['remaining_gates']=['LIFT native-backbone trainer smoke must be distinguished from the completed Mistral port checks.','Natural-source released-writer exposure remains unknown; these development results do not establish unseen-document generalization.','EntiGraph paired evaluation awaits access to the specified gated Meta-Llama-3-8B base.']
write_json(root/'reports/stage1_matched_summary.json',summary);(root/'reports/stage1_matched_results.md').write_text('\n'.join(lines)+'\nThese are development results, not held-out test estimates. See the summary JSON for remaining gates and cost limitations.\n')
