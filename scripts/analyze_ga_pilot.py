"""Post-inference development tables; preserve missing/failed scheduled cases."""
import argparse,collections,csv,json
from pathlib import Path
from memory_study.core import write_json
from memory_study.evaluation.metrics import structured_score,paired_cluster_interval
p=argparse.ArgumentParser();p.add_argument('--output-root',required=True);p.add_argument('--run-id',required=True);a=p.parse_args();root=Path(a.output_root).resolve();out=root/'results'/a.run_id
manifest=json.loads((out/'run_manifest.json').read_text());scheduled=json.loads((out/'scheduled_reads.json').read_text());annotations={q['question_id']:q for q in map(json.loads,(root/'manifests/synthetic_dev_evaluation.jsonl').read_text().splitlines())}
found={};malformed=[]
for f in sorted((out/'predictions').glob('*.json')):
    try:r=json.loads(f.read_text())
    except json.JSONDecodeError:malformed.append(str(f));continue
    key=(r['question_id'],r['condition'])
    if key in found:raise ValueError('Duplicate condition/question records')
    if r['run_id']!=a.run_id:raise ValueError('Mixed run IDs')
    found[key]=r
scores=[]
for planned in scheduled:
    q=annotations[planned['question_id']];r=found.get((q['question_id'],planned['condition']))
    status=r['resource_status'] if r else 'missing_infrastructure_or_incomplete'
    score=structured_score(r['raw_output'] if r else '',q['gold'],q['answer_type'])
    if status!='ok':score['exact_match']=0
    scores.append({'question_id':q['question_id'],'family_id':q['family_id'],'condition':planned['condition'],'answer_type':q['answer_type'],'resource_status':status,**score})
tables=[]
for condition in ['B','M0','P','W','C','O','R','H']:
    for kind in ['category','value']:
        group=[s for s in scores if s['condition']==condition and s['answer_type']==kind]
        completed=[s for s in group if s['resource_status']=='ok']
        tables.append({'condition':condition,'answer_type':kind,'families':len({s['family_id'] for s in group}),'scheduled_questions':len(group),'resource_completed':len(completed),'correct':sum(s['exact_match'] for s in group),'end_to_end_accuracy':sum(s['exact_match'] for s in group)/len(group),'accuracy_given_resource_completion':sum(s['exact_match'] for s in completed)/len(completed) if completed else None,'invalid_output':sum(s['parsing_status']!='ok' for s in completed),'missing_or_failed':len(group)-len(completed)})
paired=[]
bykey={(s['question_id'],s['condition']):s for s in scores}
complete=all(s['resource_status']=='ok' for s in scores)
for high,low in [('P','M0'),('P','W'),('H','R')]:
    for kind in ['category','value']:
        families=collections.defaultdict(list)
        for qid,q in annotations.items():
            if q['answer_type']!=kind or (qid,high) not in bykey:continue
            left,right=bykey[qid,high],bykey[qid,low]
            families[q['family_id']].append(left['exact_match']-right['exact_match'])
        paired.append({'contrast':high+'-'+low,'answer_type':kind,'scope':'development_descriptive','failure_policy':'missing and failed scheduled reads count as zero in end-to-end score','inference_complete':complete,**paired_cluster_interval(families,resamples=10000)})
report={'run_id':a.run_id,'scope':'GA synthetic development component only','scheduled':len(scheduled),'recorded':len(found),'malformed_records':malformed,'all_reads_resource_complete':complete,'tables':tables,'paired_cluster_intervals':paired,'limitations':['Only four development families; intervals are descriptive and imprecise.','D2L/LIFT and natural-source results are not included.','No method was tuned to improve these scores.','These are not frozen-test results or steady-state latency measurements.']}
write_json(root/'reports/ga_synthetic_analysis.json',report)
with (root/'reports/ga_synthetic_tables.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(tables[0]));w.writeheader();w.writerows(tables)
lines=['# GA synthetic development component', '',f'Run `{a.run_id}`. {len(found)}/{len(scheduled)} scheduled prediction records present. Four development families, 32 questions per answer type.','', 'These are development results, not a matched three-method result or a frozen test release. Invalid answers remain incorrect. Missing/failed runs are retained in end-to-end denominators.','', '| Condition | Category correct / 32 | Full value correct / 32 | Resource completed / 64 |','|---|---:|---:|---:|']
for c in ['B','M0','P','W','C','O','R','H']:
    category=next(x for x in tables if x['condition']==c and x['answer_type']=='category');value=next(x for x in tables if x['condition']==c and x['answer_type']=='value')
    lines.append(f'| {c} | {category["correct"]} | {value["correct"]} | {category["resource_completed"]+value["resource_completed"]} |')
lines+=['','B: plain question-only reader; M0: wrapper without source memory; P: correct memory; W: wrong-source memory; C: full context; O: oracle evidence; R: retrieved evidence; H: memory plus the same retrieved evidence.','','| Paired contrast | Answer type | Change (percentage points) | 95% family-bootstrap interval |','|---|---|---:|---|']
for x in paired:
    lines.append(f'| {x["contrast"]} | {x["answer_type"]} | {100*x["mean"]:.1f} | [{100*x["ci95"][0]:.1f}, {100*x["ci95"][1]:.1f}] |')
lines+=['','Intervals use 10,000 paired resamples of the four source families. The small development sample does not support broad method claims. Timing/profiling and forced-choice/NLL diagnostics remain separate follow-up work.']
(root/'reports/ga_synthetic_results.md').write_text('\n'.join(lines)+'\n');print(json.dumps({k:report[k] for k in ['run_id','scheduled','recorded','all_reads_resource_complete']},indent=2))
