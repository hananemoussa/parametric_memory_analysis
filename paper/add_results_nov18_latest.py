"""Rebuild additive 18:57 UTC results from immutable summaries; keep prior report."""
from pathlib import Path
import json,ast
P=Path(__file__).resolve().parent;D=P/'data/update_20261118_1857';G=P/'generated/update_20261118_1857';G.mkdir(exist_ok=True)
N=json.loads((D/'natural.json').read_text());B=json.loads((D/'robust.json').read_text());E=json.loads((D/'edits.json').read_text())
# Reuse formatting functions only; do not execute the earlier report builder.
module=ast.parse((P/'add_results_nov18.py').read_text())
for node in module.body:
 if isinstance(node,ast.FunctionDef) and node.name in ['pick','esc','pct','num','ci','val','tab']:
  exec(compile(ast.Module(body=[node],type_ignores=[]),'table_helpers','exec'))
M={'ga':'GA','d2l':'D2L','lift':'LIFT'};FORM={'official':'Released','memory_title':'Title','concise':'Concise'}
add={i:'' for i in [2,3,6,7]}
def page(axis,title,question,setup,body,comment):
 return '\n\\clearpage\n\\section*{Axis '+str(axis)+' --- '+title+'}\n\\textbf{New --- November 18, 2026, 18:57 UTC results.}\\par\n\\textbf{What we test.} '+question+'\n\\setup '+setup+'\n\\result\n'+body+'\n\\comment '+comment+'\n'
rows=[]
for m in M:
 x=pick(E['initial_accuracy'],method=m,seed=42,condition='P');rows.append([M[m],64,x['questions'],x['correct'],pct(x['correct']/x['questions']),pct(x['mean_f1'])])
body=tab(['Method','Contexts','Questions','Correct','EM (%)','F1'],rows)
rows=[]
for x in E['paired_results']:
 if x['seed']!=42 or x['condition']!='P':continue
 c=x['changed_facts'];assert c['contexts']==64
 rows.append([M[x['method']],x['facts_changed'],c['questions'],c['correct_before'],c['correct_after'],c['retained_correct'],c['old_answer_after']])
body+=tab(['Method','Edits','Changed Q','Before','After','Both','Old after'],rows)
body+='Before and after count correct original answers before editing and correct replacement answers afterward. Both requires both successes. Old after counts answers that still give the original value. All entries are counts, except where marked.\n'
add[2]+=page(2,'Completed factual-edit results','Can a memory created from an edited context answer with the new facts?','All three methods now cover the same 64 released BioCite contexts and 384 questions. There are four versions of each context: original and 1, 2 or 3 changed attributes. Each version receives a freshly trained or generated adapter; this is not an in-place edit of the old adapter. The initial-accuracy table uses all 384 original questions.',body,'LIFT initially answers 327/384 questions correctly (85.2\\% EM). After one, two and three changes, it answers 59/64, 113/128 and 168/192 changed questions correctly. No stale original answers occur in these LIFT rows. This is substantially more informative than the identifier diagnostic. D2L remains at a near-zero starting baseline, so its edit scores cannot establish reliable update behavior. These completed tables supersede the earlier partial LIFT rows.')
rows=[];unch=[]
for x in E['paired_results']:
 if x['condition']!='P':continue
 c=x['changed_facts'];u=x['unchanged_facts'];label=M[x['method']]+' / '+str(x['seed']);iv=c.get('conditional_success_ci95')
 rows.append([label,x['facts_changed'],c['contexts'],c['initially_correct_denominator'],pct(c['new_answer_given_initially_correct']),('--' if iv is None else '[%.1f, %.1f]'%(100*iv[0],100*iv[1]))])
 unch.append([label,x['facts_changed'],u['questions'],u['correct_before'],u['correct_after'],u['lost_correct'],u['gained_correct']])
add[2]+=page(2,'Conditional edit success','When an original answer was correct, does the new memory give the replacement answer?','Condition on questions about changed facts that were answered correctly before editing. The primary seed 42 uses 64 contexts. Earlier BioCite seeds 43 and 44 each use only eight contexts and vary initialization with the default Trainer seed. All of these runs are now complete.',tab(['Method / seed','Edits','Contexts','Initially correct Q','Success (%)','95% interval'],rows),'LIFT succeeds on 49/53, 100/112 and 150/169 initially correct changed questions: 92.5\\%, 89.3\\% and 88.8\\%. The smaller seed controls are not additional 64-context experiments. A dash means an undefined conditional score when no original answer was correct. Intervals are descriptive paired context-bootstrap intervals.')
add[2]+=page(2,'Unchanged facts after editing','Does changing some attributes preserve answers about the other attributes?','Use the same paired context versions and unchanged questions. Lost and gained are counts, so a small net change does not hide answer turnover.',tab(['Method / seed','Edits','Unchanged Q','Before','After','Lost','Gained'],unch),'For LIFT seed 42, unchanged accuracy changes by -2.2, -4.7 and +1.6 percentage points after one, two and three edits. At three edits, the net gain of three answers combines 17 losses and 20 gains. Successful replacement of changed facts therefore does not guarantee preservation of every unchanged answer.')
rows=[]
for label,seed in [('lift',42),('lift-seed43',43),('lift-seed44',44)]:
 for form in FORM:
  vals=[pick(B['absolute'],label=label,prompt=form,condition='P',study='prompt_robustness',probe='fact',metric=k) for k in ['acc','exact_match','answer_f1']]
  assert all(x['contexts']==64 and x['observations']==320 for x in vals)
  rows.append([seed,FORM[form],64,320]+[val(x) for x in vals])
body=tab(['Seed','Prompt','Documents','Questions','MC (%)','EM (%)','F1'],rows)
rows=[]
for x in B['lift_same_source_seed_comparisons']:
 if x['statistic']!='score_difference':continue
 rows.append([x['comparison'].replace('lift-seed','').replace(' minus ',' vs '),FORM[x['prompt']],'MC' if x['readout']=='multiple_choice' else 'Generation F1',ci(x)])
body+=tab(['Seeds','Prompt','Metric','Difference (pp) [95% CI]'],rows,'lllr')
add[2]+=page(2,'Completed LIFT training repeats','How much does training randomness affect recall for the same source?','Seeds 42, 43 and 44 now each cover all 64 FictionalQA documents and 320 questions, using fixed teacher QA and the full training recipe. These repeats change both training and data randomization. Prompts and read conditions remain fixed.',body,'With the released prompt, MC accuracy is 70.0\\%, 71.6\\% and 70.0\\%; generated-answer EM is 21.9\\%, 21.6\\% and 21.3\\%. The recognition--generation gap persists across all three seeds. The comparisons now use the full matched sample; earlier partial seed means should not be used for this comparison. Teacher-sampling variability is not measured.')
rows=[]
for x in B['lift_same_source_seed_comparisons']:
 if x['statistic']=='disagreement':rows.append([x['comparison'].replace('lift-seed','').replace(' minus ',' vs '),FORM[x['prompt']],'MC choice' if x['readout']=='multiple_choice' else 'Generated text',x['observations'],ci(x)])
add[2]+=page(2,'Prediction differences across training seeds','Can similar mean scores conceal different individual answers?','Compare each extra seed with seed 42 on the same 320 questions from 64 documents. A generated-text difference is literal inequality, including changes in wording. MC differences indicate a different chosen option.',tab(['Seeds','Prompt','Answer type','Questions','Different answers (%) [95% CI]'],rows,'lllrr'),'Small changes in average accuracy do not imply identical predictions. Generated-text disagreement can include harmless phrasing differences, whereas changed MC choices are less sensitive to answer wording. The intervals resample documents and are exploratory.')
rows=[]
for m in M:
 for load in [1,4,16]:
  for role in (['target'] if load==1 else ['target','background']):
   x=pick(B['all_stored_document_recall'],method=m,load=load,role=role,condition='P')
   vals=[pick(B['all_stored_document_recall'],method=m,load=load,role=role,condition=c) for c in ['B','P','C','O']]
   rows.append([M[m],load,role,x.get('contexts',0),x.get('observations',0)]+[val(v) for v in vals])
body=tab(['Method','Load','Question source','Contexts','Q evaluations','No memory','Memory','Full text','Doc oracle'],rows,'lr l rrrrrr'.replace(' ',''))
add[3]+=page(3,'Updated recall of all stored documents','Does a memory retain the other documents as well as the fixed target?','There are 64 contexts per load (1, 4 or 16 documents), each about 32K tokens. Ask 5, 20 or 80 questions per context. The complete design has 6,720 repeated question evaluations from 420 unique questions on 84 documents. Accuracy is in percent. The oracle supplies the question-associated document.',body,'D2L now has a complete one-document row and partial four-document rows. GA has complete one- and four-document rows, but only 32/64 contexts at load 16. D2L is close to its no-memory baseline at load one. Partial rows can be biased by completion order; their differences do not establish a capacity trend. LIFT is pending. Reused background questions are not independent observations, and the question population changes across loads.')
rows=[];deltas=[]
for m in M:
 for ds,name in [('gsm8k','GSM8K'),('ifeval','IFEval'),('mmlu_pro','MMLU-Pro')]:
  x=pick(B['preservation_crossed_intervals'],method=m,dataset=ds,contrast='P-B');y=pick(B['preservation_crossed_intervals'],method=m,dataset=ds,contrast='P-M0')
  vals=[pick(N['table'],scope='natural_preservation',method=m,setting=ds,condition=c) for c in ['B','M0','P']]
  assert all(v['contexts']==x['memory_documents'] for v in vals)
  rows.append([M[m],name,x['memory_documents'],x['unique_probes']]+[pct(v['context_macro_mean']) for v in vals])
  deltas.append([M[m],name,ci(x),ci(y)])
body=tab(['Method','Task','Documents','Unique probes','No memory','Disabled','Active'],rows,'llrrrrr')+tab(['Method','Task','Active minus base (pp) [95% CI]','Active minus disabled (pp) [95% CI]'],deltas,'llrr')
add[6]+=page(6,'Updated general-ability preservation','Does activating a document adapter impair unrelated tasks?','The same 96 GSM8K questions, 96 IFEval prompts and 98 MMLU-Pro questions are repeated for every document adapter. This scored snapshot contains 48/64 LIFT documents and all 64 GA/D2L documents. Scores are percentages. Intervals independently resample documents and unique probe IDs, keeping read conditions paired.',body,'The partial LIFT results show declines of 26.5 points on GSM8K, 18.0 on IFEval and 7.8 on MMLU-Pro. The GSM8K scorer requires the final-answer marker \\texttt{\\#\\#\\#\\#}, so a decline can include formatting failures. These are active-adapter behavioral effects, not permanent changes to the base weights. LIFT remains partial and should not yet be ranked against the full GA/D2L sets.')
K=json.loads((D/'boundary_cost.json').read_text())
rows=[]
for setting,label in [('document','Original document'),('length4096','4K context')]:
 def cost(metric):return pick(K['cost_components'],method='lift',setting=setting,metric=metric)
 t=cost('training_seconds_cached_qa');st=cost('serialized_bytes')
 rows.append([label,t['contexts'],num(t['mean']),num(cost('load_and_training_seconds').get('mean')),num(cost('teacher_generation_seconds').get('mean')),num(st['mean']/2**20,1)])
add[7]+=page(7,'Additional LIFT writing measurements','How does the cost of writing change with source length?','These cost records were refreshed at 18:58 UTC. Original-document measurements cover all 64 FictionalQA documents; 4K measurements cover the first 12 completed context memories. The 4K inputs preserve the target document and add surrounding PG-19 text. All times are mean seconds.',tab(['Source','Contexts','Cached-QA training','Load + training','Teacher record','Adapter MiB'],rows),'Cached-QA training averages 38.7 seconds for original documents and 141.0 seconds for the available 4K contexts. The 4K sample is partial and selected by completion order; this is not a paired estimate of the length effect. Teacher record time can include concurrent requests and cache reuse. The timers overlap and must not be added; these are components, not end-to-end writing costs.')
rows=[]
for x in N['coverage']:
 rows.append([{'natural_axes':'Natural contexts','natural_wording':'Alternate wording','natural_preservation':'Preservation'}[x['scope']],M[x['method']],x['scored_rows'],x['expected_scheduled_reads']])
for x in B['coverage']:
 if x['scope'] in ['robust_evals','natural_load_recall']:
  rows.append(['Prompt + MuSiQue' if x['scope']=='robust_evals' else 'All-document recall',x['label'].replace('lift-seed','LIFT seed '),x['scored_rows'],x['expected_reads_in_prepared_shards']])
for x in E['coverage']:rows.append(['BioCite edits',M[x['method']]+' seed '+str(x['seed']),x['scored_rows'],x['expected_rows']])
add[7]+=page(7,'Latest scored coverage','Which results are complete, and which remain partial?','Results were refreshed at 18:57 UTC on November 18. Counts are scored read evaluations across conditions, not unique questions. A job can finish after the score scan; the numeric tables use only the scored sample recorded here.',tab(['Evaluation','Method','Scored reads','Planned reads'],rows,'llrr'),'All BioCite edits and extra FictionalQA training seeds are complete. LIFT context scaling, LIFT preservation, all-document recall and held-out merger comparisons remain incomplete. No completed held-out merger document was available at this snapshot: GA has four documents in progress, D2L test jobs are queued, and LIFT development is queued. Pending values are not zeros. Earlier results remain in the report; these dated additions supersede earlier partial counts.')
for axis,text in add.items():(G/f'axis{axis}.tex').write_text(text)
old=(P/'archive/before_update_20261118_1857/main.tex').read_text();new=old
notice='\\textbf{New update: November 18, 2026 (18:57 UTC results).} Additional dated tables follow Axes 2, 3, 6 and 7. They include completed LIFT edits and training repeats, plus updated partial results. Earlier snapshots are retained; use the latest dated table when counts differ.\n\n'
new=new.replace('\\begin{document}\n','\\begin{document}\n'+notice,1)
for axis in add:
 anchor='\\input{generated/update_20261118_1712/axis'+str(axis)+'.tex}'
 assert new.count(anchor)==1
 new=new.replace(anchor,anchor+'\n\n\\input{generated/update_20261118_1857/axis'+str(axis)+'.tex}')
restored=new.replace(notice,'')
for axis in add:restored=restored.replace('\n\n\\input{generated/update_20261118_1857/axis'+str(axis)+'.tex}','')
assert restored==old
(P/'main.tex').write_text(new)
print('Added sections:',sum(t.count('\\section*') for t in add.values()),'; previous source preserved exactly')
