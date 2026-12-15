"""Paired counts retain baseline failures and separate loss from gain."""
from collections import defaultdict
import numpy as np

def paired_summary(before,after):
 b={r['paired_question_id']:r for r in before};pairs=[(b[r['paired_question_id']],r) for r in after if r['paired_question_id'] in b]
 changed=[p for p in pairs if p[1]['changed']];unchanged=[p for p in pairs if not p[1]['changed']]
 def counts(rows):
  return dict(questions=len(rows),contexts=len({a['family_id'] for _,a in rows}),correct_before=sum(int(b['exact_match']) for b,a in rows),correct_after=sum(int(a['exact_match']) for b,a in rows),retained_correct=sum(int(b['exact_match']==a['exact_match']==1) for b,a in rows),lost_correct=sum(int(b['exact_match']==1 and a['exact_match']==0) for b,a in rows),gained_correct=sum(int(b['exact_match']==0 and a['exact_match']==1) for b,a in rows),failed_before=sum(b['resource_status']!='ok' for b,a in rows),failed_after=sum(a['resource_status']!='ok' for b,a in rows))
 c=counts(changed);u=counts(unchanged)
 c['old_answer_after']=sum(int(a['old_answer_match']) for b,a in changed)
 eligible=[(b,a) for b,a in changed if b['resource_status']=='ok' and b['exact_match']==1]
 c['initially_correct_denominator']=len(eligible);c['new_answer_given_initially_correct']=sum(a['exact_match'] for b,a in eligible)/len(eligible) if eligible else None
 c['old_answer_given_initially_correct']=sum(a['old_answer_match'] for b,a in eligible)/len(eligible) if eligible else None
 c['both_correct_rate']=c['retained_correct']/len(changed) if changed else None
 c['new_answer_rate']=c['correct_after']/len(changed) if changed else None
 c['old_answer_rate']=c['old_answer_after']/len(changed) if changed else None
 # Resample entire contexts; conditional denominators are recalculated per sample.
 by=defaultdict(list)
 for b,a in changed:by[a['family_id']].append((b,a))
 if by:
  arr=np.array([[len(v),sum(a['exact_match'] for b,a in v),sum(b['exact_match'] for b,a in v),sum(b['exact_match']*a['exact_match'] for b,a in v)] for v in by.values()])
  rng=np.random.default_rng(20261118);boot=arr[rng.integers(len(arr),size=(2000,len(arr)))].sum(1)
  c['new_answer_rate_ci95']=np.quantile(boot[:,1]/boot[:,0],[.025,.975]).tolist()
  valid=boot[:,2]>0;c['conditional_success_ci95']=np.quantile(boot[valid,3]/boot[valid,2],[.025,.975]).tolist() if valid.any() else None
 u['accuracy_delta_pp']=100*(u['correct_after']-u['correct_before'])/len(unchanged) if unchanged else None
 return {'changed_facts':c,'unchanged_facts':u,'matched_questions':len(pairs)}
