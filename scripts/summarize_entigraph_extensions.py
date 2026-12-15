"""Separate Panel B paired retrieval and preservation contrasts, with explicit denominators."""
import json,collections,datetime
from pathlib import Path
from memory_study.core import write_json
from memory_study.evaluation.metrics import paired_cluster_interval
root=Path(__file__).resolve().parents[1];reports=root/'reports/entigraph';table=[];pairs=[];progress=[];grouped={}
for role in ['entigraph_base','entigraph']:
 rows=[]
 for f in sorted(reports.glob(f'retrieval-test-{role}-*.json')):
  d=json.loads(f.read_text());progress.append({'scope':'retrieval','role':role,'shard':d['shard'],'status':d['status']})
  if d['status']=='ok':rows+=list(map(json.loads,(root/'results/entigraph_extensions'/d['run_id']/'predictions.jsonl').read_text().splitlines()))
 for key in sorted({(r['retriever'],r['budget']) for r in rows},key=str):
  selected=[r for r in rows if (r['retriever'],r['budget'])==key];valid=[r for r in selected if r['status']=='ok'];grouped[role,key]={r['question_id']:r for r in valid};table.append({'role':role,'retriever':key[0],'budget':key[1],'eligible_completed':len(valid),'reported':len(selected),'expected_questions':3677,'unsupported':len(selected)-len(valid),'invalid':sum(not r['valid'] for r in valid),'output_limit_samples':sum(r.get('output_limit_samples',0) for r in valid),'invalid_length_limited':sum(not r['valid'] and r.get('output_limit_samples',0)>0 for r in valid),'invalid_other':sum(not r['valid'] and not r.get('output_limit_samples',0) for r in valid),'accuracy':sum(r['correct'] for r in valid)/len(valid) if valid else None})
for (role,key),current in list(grouped.items()):
 if role!='entigraph':continue
 reference=grouped.get(('entigraph_base',key),{});family=collections.defaultdict(list)
 for q,r in current.items():
  if q in reference:
   assert r['prompt_sha256']==reference[q]['prompt_sha256'] and r['evidence_sha256']==reference[q]['evidence_sha256'];family[r['family_id']].append(float(r['correct'])-float(reference[q]['correct']))
 if family:pairs.append({'contrast':'H-R' if key[0]!='full_source' else 'C_adapted-C_base','retriever':key[0],'budget':key[1],'estimate':paired_cluster_interval(family)})
# Closed-book contrast records use the exact same question identifiers.
closed={}
for role in ['entigraph_base','entigraph']:
 rows=[]
 for f in reports.glob(f'test-{role}-*.json'):
  d=json.loads(f.read_text())
  if d['status']=='ok':rows+=list(map(json.loads,(root/'results/entigraph'/d['run_id']/'predictions.jsonl').read_text().splitlines()))
 closed[role]={r['question_id']:r for r in rows if r['variant']=='original'}
for (role,key),current in grouped.items():
 family=collections.defaultdict(list)
 for q,r in current.items():
  if q in closed[role]:family[r['family_id']].append(float(r['correct'])-float(closed[role][q]['correct']))
 if family:pairs.append({'contrast':('H-P' if role=='entigraph' else 'R-B') if key[0]!='full_source' else 'full_context-closed_book','role':role,'retriever':key[0],'budget':key[1],'estimate':paired_cluster_interval(family)})
preservation={};pres_table=[];pres_pairs=[]
for role in ['entigraph_base','entigraph']:
 f=reports/f'preservation-{role}.json'
 if not f.exists():continue
 d=json.loads(f.read_text());progress.append({'scope':'preservation','role':role,'status':d['status']})
 if d['status']!='ok':continue
 rows=list(map(json.loads,(root/'results/entigraph_extensions'/d['run_id']/'predictions.jsonl').read_text().splitlines()));preservation[role]={r['probe_id']:r for r in rows}
 for task in sorted({r['dataset'] for r in rows}):
  rr=[r for r in rows if r['dataset']==task];pres_table.append({'role':role,'dataset':task,'questions':len(rr),'accuracy':sum(r['score'] for r in rr)/len(rr),'output_limit':sum(r['output_limit'] for r in rr)})
if len(preservation)==2:
 for task in ['mmlu_pro','gsm8k','ifeval']:
  samples={}
  for q,r in preservation['entigraph'].items():
   if r['dataset']==task:
    b=preservation['entigraph_base'][q];assert r['prompt_token_sha256']==b['prompt_token_sha256'];samples[q]=[r['score']-b['score']]
  estimate=paired_cluster_interval(samples);pres_pairs.append({'dataset':task,'contrast':'adapted-base','estimate':estimate,'excludes_more_than_3pp_harm':estimate['ci95'][0]>-.03})
write_json(reports/'extensions_results.json',{'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'panel':'B','progress':progress,'retrieval_table':table,'retrieval_paired_contrasts':pairs,'preservation_table':pres_table,'preservation_paired_contrasts':pres_pairs,'cost_reports':[str(p.relative_to(root)) for p in reports.glob('cost-*.json')],'cost_validation':json.loads((reports/'cost_validation.json').read_text()) if (reports/'cost_validation.json').exists() else None,'limits':'Retrieval uncertainty resamples source text families; preservation resamples paired questions for one fixed checkpoint pair, not training seeds. Partial cells are not complete evaluations. Near-floor base-model instruction following limits sensitivity.'})
print('Summarized Panel B extensions',len(table),'retrieval cells',len(pres_table),'preservation cells')
