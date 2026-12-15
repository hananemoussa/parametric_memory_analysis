"""Post-seal source-fact coverage diagnostic; never used to select training data."""
import json,collections
from pathlib import Path
from memory_study.core import file_hash,write_json,digest

def collect_coverage(root):
 root=Path(root);questions={}
 for scope in ['','variants','incremental','composition_dev']:
  p=root/'manifests/analysis_round1'/scope/'evaluation.jsonl'
  if p.exists():
   for q in map(json.loads,p.read_text().splitlines()):
    if q.get('dataset')=='synthetic' and q.get('answer_type')=='value':questions.setdefault(q['source_id'],{})[q['gold']]=q
 rows=[];missing=[]
 for sid,qq in questions.items():
  pointer=root/'artifacts/lift_handles'/f'{sid}.json'
  if not pointer.exists():missing.append(sid);continue
  record=json.loads(pointer.read_text());qa=Path(record['qa_cache'])
  if not qa.exists():missing.append(sid);continue
  assert file_hash(qa)==record['qa_sha256']
  pairs=[pair for line in qa.read_text().splitlines() for pair in json.loads(line)['qa_list']]
  for value,q in qq.items():
   answer_count=sum(value.lower() in pair['answer'].lower() for pair in pairs);question_count=sum(value.lower() in pair['question'].lower() for pair in pairs)
   rows.append({'source_id':sid,'family_id':q['family_id'],'split':q['split'],'question_id':q['question_id'],'paired_question_id':q.get('paired_question_id',q['question_id']),'gold_value':value,'exact_value_in_teacher_answer_count':answer_count,'exact_value_in_teacher_question_count':question_count,'covered_in_answer':answer_count>0,'qa_pairs':len(pairs),'qa_sha256':record['qa_sha256'],'memory_hash':record['handle']['artifact_hash'],'diagnostic_only':True})
 path=root/'reports/analysis_round1/lift_supervision_coverage.jsonl';path.write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
 summary={'completed_source_caches':len({r['source_id'] for r in rows}),'fact_rows':len(rows),'pending_or_unavailable_sources':len(missing),'test_facts':sum(r['split']=='test' for r in rows),'test_facts_covered_in_teacher_answer':sum(r['split']=='test' and r['covered_in_answer'] for r in rows),'coverage_file_sha256':file_hash(path),'definition':'Exact complete value substring in native syntheticQA answers, computed after sealed training. Does not prove learning; no source/QA filtering.','seed_variation':'Optimizer replicates reuse the same source-specific QA cache; teacher-generation variability is not estimated.'};write_json(root/'reports/analysis_round1/lift_supervision_coverage.json',summary);return summary
