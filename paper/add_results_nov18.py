"""Add frozen results after each existing axis; preserve the earlier report verbatim."""
import json,collections,re,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'paper';D=P/'data/update_20261118_1712';S=json.loads((D/'snapshot.json').read_text());R=S['reports'];N=R['natural'];B=R['robust'];E=R['edits'];F=R['released'];K=R['boundary_cost'];G=P/'generated/update_20261118_1712';G.mkdir(parents=True,exist_ok=True)
METHODS=['ga','d2l','lift'];M={'ga':'GA','d2l':'D2L','lift':'LIFT','lift-seed43':'LIFT seed43','lift-seed44':'LIFT seed44'};FORM={'official':'Released','memory_title':'Title','concise':'Concise','longbench':'LongBench','sufficiency':'Sufficiency'};CONDS=['B','M0','P','W','C'];CNAME={'B':'No memory','M0':'Disabled','P':'Matching','W':'Wrong','C':'Full text','O':'Support oracle'}
used=collections.Counter()
def pick(rows,**kw):
 v=[x for x in rows if all(x.get(k)==v for k,v in kw.items())];assert len(v)<=1,(kw,len(v));return v[0] if v else {}
def esc(x):
 s=str(x);return s.replace('\\',r'\textbackslash{}').replace('&',r'\&').replace('%',r'\%').replace('_',r'\_').replace('#',r'\#')
def pct(v):return '--' if v is None else f'{100*v:.1f}'
def num(v,places=2):return '--' if v is None else f'{v:,.{places}f}'
def ci(x,key='mean'):
 if x.get(key) is None:return '--'
 z=pct(x[key]);v=x.get('ci95');return z+(f' [{100*v[0]:.1f}, {100*v[1]:.1f}]' if v else '')
def val(x,key='mean'):return pct(x.get(key))
def tab(headers,rows,align=None):
 assert all(len(row)==len(headers) for row in rows),(headers,rows)
 align=align or 'l'+'r'*(len(headers)-1)
 def header(text):
  words=str(text).split();lines=[];line=''
  for word in words:
   if line and len(line)+1+len(word)>16:lines.append(line);line=word
   else:line=(line+' '+word).strip()
  if line:lines.append(line)
  return r'\shortstack{'+r'\\{}'.join(esc(x) for x in lines)+'}'
 head=' & '.join(header(x) for x in headers)+r'\\'
 return '\n{\\small\\renewcommand{\\arraystretch}{1.0}\\setlength{\\tabcolsep}{5pt}\n\\begin{longtable}{'+align+'}\n\\toprule\n'+head+'\n\\midrule\\endfirsthead\n\\toprule\n'+head+'\n\\midrule\\endhead\n\\bottomrule\\endfoot\n'+'\n'.join(' & '.join(map(esc,row))+r'\\' for row in rows)+'\n\\end{longtable}}\n'
def page(axis,title,setup,body,comment):
 used[axis]+=1
 return '\n\\clearpage\n\\section*{Axis '+str(axis)+' --- '+title+'}\n\\textbf{New} --- \\textit{Results added November 18, 2026. Earlier material is retained.}\n\\setup '+setup+'\n\\result\n'+body+'\n\\comment '+comment+'\n'
def natural(m,setting,c):return pick(N['table'],scope='natural_axes',method=m,setting=setting,condition=c,metric='acc')
def absval(m,form,c,metric,task='prompt_robustness',probe='fact',readout=None):
 kw=dict(label=m,prompt=form,condition=c,metric=metric,study=task,probe=probe)
 if readout:kw['readout']=readout
 return pick(B['absolute'],**kw)
add={i:'' for i in range(1,8)}
# AXIS 1: all released results, then matched-prompt controls.
body='All three methods have completed both released benchmarks. Scores are percentages; F1 is multiplied by100. Columns distinguish the plain reader, disabled adapter, matching adapter, wrong-document adapter, and full source text.\n'
for dataset,title in [('fictionalqa','FictionalQA:64 documents /320 questions'),('biocite','BioCite:64 contexts /259 questions')]:
 rows=[]
 for m in METHODS:
  metrics=['acc','acc_norm','exact_match','answer_f1'] if dataset=='fictionalqa' else ['exact_match','answer_f1']
  for metric in metrics:
   vals=[pick(F['table'],method=m,dataset=dataset,condition=c,metric=metric,subset='all') for c in CONDS]
   rows.append([M[m],{'acc':'MC','acc_norm':'MC normalized','exact_match':'Exact match','answer_f1':'F1'}[metric]]+[pct(x.get('question_weighted_mean')) for x in vals])
 body+='\n\\textbf{'+title.replace(':',': ')+'}\n'+tab(['Method','Metric','No memory','Disabled','Matching','Wrong','Full text'],rows,'llrrrrr')
subset_rows=[]
for m in METHODS:
 x=pick(F['table'],method=m,dataset='fictionalqa',condition='P',metric='acc',subset='blind_sub_thresh_ex_dedup')
 subset_rows.append([M[m],x['contexts'],x['questions']]+[pct(pick(F['table'],method=m,dataset='fictionalqa',condition=c,metric='acc',subset='blind_sub_thresh_ex_dedup').get('question_weighted_mean')) for c in ['B','P','C']])
body+='\n'+tab(['Method','Documents','Questions','No-memory MC','Memory MC','Full-text MC'],subset_rows,'lrrrrr')
body+='\nThe final table is the authors\' released blind-score subset (170 questions on63 documents), shown only as a secondary result. The primary analysis above retains all320 questions.\n'
add[1]+=page(1,'Complete released-benchmark retention','BioCite uses the unchanged authors\' release, with259 questions across64 short contexts (17--98 tokens); this is distinct from the384-question edit experiment. FictionalQA uses all320 questions. These are question-weighted scores. ``MC normalized'' is the authors\' secondary answer-length-normalized likelihood metric; unnormalized MC remains primary.',body,'The completed LIFT result joins the earlier GA/D2L findings. Recognition accuracy can be high while generated-answer exact match is low. The short BioCite full-text EM scores also show why an exact-match floor cannot by itself establish a memory failure. No method-correct subset was selected.')
rows=[]
for m in METHODS:
 for form in ['official','memory_title','concise']:
  rows.append([M[m],FORM[form],val(absval(m,form,'P','acc')),val(absval(m,form,'P','exact_match')),val(absval(m,form,'P','answer_f1')),val(absval(m,form,'C','exact_match')),val(absval(m,form,'C','answer_f1'))])
body=tab(['Method','Prompt','Memory MC','Memory EM','Memory F1','Text EM','Text F1'],rows,'llrrrrr')
body+='\nThe same input tokens are used for both generation and candidate scoring within each prompt/condition. All64 documents and320 questions are included for every row. EM means exact match.\n'
rows=[]
for m in METHODS:
 for form in ['official','memory_title','concise']:
  rows.append([M[m],FORM[form]]+[val(absval(m,form,c,'acc')) for c in CONDS])
body+=tab(['Method','Prompt','No memory','Disabled','Matching','Wrong','Full text'],rows,'llrrrrr')
add[1]+=page(1,'Prompt and answer-format controls','Three fixed prompts are crossed with generation and multiple-choice scoring. The released prompt, the document-title prompt used by the common reader, and a short-answer instruction are reported separately; none is selected after looking at results. Values below are percentages.',body,'The recognition--generation difference persists after matching prompts. For example, D2L scores67.2\% MC accuracy but2.5\% generated-answer EM with the released prompt. This excludes prompt mismatch as the sole explanation. Candidate scoring supplies possible answers, and exact match penalizes wording and verbosity, so the difference is not a direct measure of how many facts are stored.')
rows=[]
for x in B['prompt_memory_gain_changes']:
 if x['label'] in METHODS:rows.append([M[x['label']],FORM[x['prompt']], 'MC' if x['readout']=='multiple_choice' else 'Generation F1',x['contexts'],ci(x)])
body=tab(['Method','Prompt vs released','Score','Documents','Change in memory benefit (pp)'],rows,'lllrr')
body+='\nMemory benefit is matching-adapter score minus no-memory score on the same question. Each row subtracts that benefit under the released prompt. Intervals are paired document-bootstrap95\% intervals, not simultaneous significance tests.\n'
rows=[]
for m in METHODS:
 for form in ['official','memory_title','concise']:
  rows.append([M[m],FORM[form],val(pick(S['prompt_acc_norm'],method=m,prompt=form,condition='P')),val(pick(S['read_timers'],method=m,prompt=form,metric='output_limit_hit'))])
body+=tab(['Method','Prompt','Memory MC normalized (%)','Generation reached limit (%)'],rows,'llrr')
add[1]+=page(1,'Paired prompt differences and scoring checks','Keep the same64 documents and320 questions paired across prompts. Positive changes mean a larger memory benefit than with the released prompt. Generation uses a64-token output allowance.',body,'Report the full prompt spread instead of choosing a favorable prompt. Output-limit rates and normalized MC scores provide diagnostics; they do not replace the primary MC and generation metrics. All estimates here are exploratory.')
# AXIS 2: factual edits and noise controls.
rows=[]
for x in E['initial_accuracy']:
 if x['seed']==42:rows.append([M[x['method']],CNAME[x['condition']],x['questions'],x['correct'],pct(x['correct']/x['questions']) if x['questions'] else '--',pct(x['mean_f1'])])
add[2]+=page(2,'Initial accuracy before factual edits','The edit experiment uses64 released BioCite contexts, six questions each:384 questions before any edit. This differs from the259-question released retention selection. Table values use available scored original contexts; all three primary-seed original evaluations are complete.',tab(['Method','Read condition','Questions','Correct','EM (%)','F1'],rows,'llrrrr'),'This baseline must accompany edit success. D2L has almost no initially correct generated answers, limiting what its edit scores can establish. The no-memory, wrong-memory and full-text controls remain visible rather than selecting only a favorable read condition.')
rows=[];unchanged=[];conditional=[]
for x in E['paired_results']:
 if x['condition']!='P':continue
 c=x['changed_facts'];u=x['unchanged_facts'];n=c['questions'];label=M[x['method']]+' /'+str(x['seed'])
 rows.append([label,x['facts_changed'],c['contexts'],n,c['correct_before'] if n else '--',c['correct_after'] if n else '--',c['retained_correct'] if n else '--',c['old_answer_after'] if n else '--'])
 unchanged.append([label,x['facts_changed'],u['contexts'],u['questions'],u['correct_before'] if u['questions'] else '--',u['correct_after'] if u['questions'] else '--',u['lost_correct'] if u['questions'] else '--',u['gained_correct'] if u['questions'] else '--'])
 v=c['new_answer_given_initially_correct'];iv=c.get('conditional_success_ci95');conditional.append([label,x['facts_changed'],c['initially_correct_denominator'],pct(v),('--' if not iv else f'[{100*iv[0]:.1f}, {100*iv[1]:.1f}]')])
body=tab(['Method / seed','Edits','Contexts','Changed Q','Before','After','Both','Old after'],rows,'lrrrrrrr')
body+='\nBefore/after are counts of correct old answers before editing and correct new answers afterward. Both requires both successes. Old after counts stale original answers after editing. The full denominator is64 contexts for seed42 and8 for the earlier BioCite seed43/44 controls. Smaller counts are partial; zero available contexts means pending, not zero accuracy.\n'
body+=tab(['Method / seed','Edits','Initially correct Q','New-answer success (%)','95% interval'],conditional,'lrrrr')
add[2]+=page(2,'Changed facts: all available paired results','Read the same384 questions after1,2 or3 cumulative attribute changes. Each context version receives a fresh adapter. Primary comparisons use seed42; the earlier eight-context initialization repeats are reported separately. No missing output is assigned a zero.',body,'The conditional success denominator is the number of changed questions answered correctly before editing. It is undefined when that count is zero. Partial LIFT results use only questions with both versions scored and cannot yet be compared with the full GA/D2L sets as if the samples were identical.')
body=tab(['Method / seed','Edits','Contexts','Unchanged Q','Before','After','Lost','Gained'],unchanged,'lrrrrrrr')
rows=[]
for x in E['paired_results']:
 if x['seed']!=42 or x['condition']!='C':continue
 c=x['changed_facts'];u=x['unchanged_facts'];n=c['questions'];rows.append([M[x['method']],x['facts_changed'],c['contexts'],n,pct(c['correct_before']/n) if n else '--',pct(c['correct_after']/n) if n else '--',pct(u['correct_after']/u['questions']) if u['questions'] else '--'])
body+='\n\\textbf{Full-text read control (exact match, \%).}\n'+tab(['Method','Edits','Contexts','Changed Q','Before','After','Unchanged after'],rows,'lrrrrrr')
add[2]+=page(2,'Unchanged facts and the full-text edit control','Separate losses and gains on questions whose source facts did not change. Use the same paired contexts as the changed-fact table. The lower table supplies the edited text directly to the plain reader; it uses no adapter.',body,'Net accuracy change can hide answer turnover. The existing GA three-edit result remains20/192 unchanged answers correct, but contains five losses and five gains. Low full-text EM also cautions against attributing every wrong exact match to writing rather than reading or answer formatting.')
rows=[]
for m in METHODS:
 for setting,label in [('length4096','Original4K'),('identical','Identical reencoding'),('irrelevant','Changed surrounding text')]:
  x=natural(m,setting,'P');rows.append([M[m],label,x.get('contexts',0),x.get('questions_or_repeated_probes',0),val(x,'context_macro_mean'),val(natural(m,setting,'B'),'context_macro_mean'),val(natural(m,setting,'C'),'context_macro_mean')])
body=tab(['Method','Source condition','Contexts','Questions','Memory MC','No memory','Full text'],rows,'llrrrrr')
rows=[]
for label in ['lift','lift-seed43','lift-seed44']:
 for form in ['official','memory_title','concise']:
  x=absval(label,form,'P','acc');rows.append([M[label],FORM[form],x.get('contexts',0),x.get('observations',0),val(x),val(absval(label,form,'P','exact_match')),val(absval(label,form,'P','answer_f1'))])
body+='\n\\textbf{LIFT training repeats on unchanged documents (\%).}\n'+tab(['Seed','Prompt','Documents','Questions','MC','EM','F1'],rows,'llrrrrr')
add[2]+=page(2,'Irrelevant text and writing variability','Keep the target FictionalQA document intact while changing surrounding PG-19 text, or encode the exact same4K-token source again. Separately train LIFT on the same64 original documents with seeds42/43/44 and fixed teacher QA. The main LIFT repeat changes training and data randomization; the earlier BioCite repeats above vary initialization with the default Trainer seed.',body,'Identical-source results check reproducibility; changing irrelevant text can still alter an adapter. LIFT seed rows with fewer than64 documents are partial. Compare seeds using matched documents in the next table rather than subtracting partial and full-sample means.')
rows=[]
for x in B['lift_same_source_seed_comparisons']:
 rows.append([x['comparison'].replace('lift-seed','').replace(' minus ',' vs '),FORM[x['prompt']],('MC' if x['readout']=='multiple_choice' else 'F1') if x['statistic']=='score_difference' else ('MC answer differs' if x['readout']=='multiple_choice' else 'Generated text differs'),x['contexts'],x['observations'],ci(x)])
add[2]+=page(2,'Paired LIFT seed comparisons','Each comparison uses only documents scored for both the extra seed and seed42. Score differences are percentage points; disagreement is a percentage of predictions. Generated-text disagreement is literal text inequality and can include harmless wording differences.',tab(['Seeds','Prompt','Measure','Documents','Questions','Difference / rate [95% CI]'],rows,'lllrrr'),'These results estimate optimization variation conditional on the same teacher-generated QA. They do not estimate teacher-sampling variation. Prediction disagreement excludes operational failures; accuracy differences include any failed evaluated predictions. The remaining seed documents are still running.')
# AXIS 3: context scaling, fixed target, all questions.
lengths=[('document','Original document'),('length4096','4K'),('length16384','16K'),('length32000','32K'),('length64000','64K'),('length128000','128K')]
rows=[]
for m in METHODS:
 for setting,label in lengths:
  x=natural(m,setting,'P');rows.append([M[m],label,x.get('contexts',0),x.get('questions_or_repeated_probes',0),val(natural(m,setting,'B'),'context_macro_mean'),val(x,'context_macro_mean'),val(natural(m,setting,'C'),'context_macro_mean')])
body=tab(['Method','Context length','Documents','Questions','No memory','Memory MC','Full text'],rows,'llrrrrr')
body+='\n\\begin{center}\\includegraphics[width=0.92\\textwidth]{natural_scaling_nov18.pdf}\\end{center}\n'
add[3]+=page(3,'Completed natural-text length sweep','At every length, retain the same64 target documents and320 target questions. Add PG-19 text around the document, keeping it near the middle. MC accuracies are percentages. Original documents contain706--1,379 tokens. Full-text64K/128K reads exceed the reader limit and are unavailable, not zero.',body,'Both GA and D2L lose accuracy as surrounding text grows. D2L drops sharply already at4K. The flat low scores at longer lengths are not evidence of successful invariance. LIFT longer-context rows are pending. Error bars in the figure are pointwise95\% document-bootstrap intervals.')
body=''
for title,settings in [('Position in a16K context',[('position10','10%'),('length16384','50%'),('position90','90%')]),('Stored documents in a32K context',[('load1','1 document'),('load4','4 documents'),('load16','16 documents')])]:
 rows=[]
 for m in METHODS:
  for setting,label in settings:
   x=natural(m,setting,'P');rows.append([M[m],label,x.get('contexts',0),val(natural(m,setting,'B'),'context_macro_mean'),val(x,'context_macro_mean'),val(natural(m,setting,'C'),'context_macro_mean')])
 body+='\n\\textbf{'+title+'}\n'+tab(['Method','Setting','Contexts','No memory','Memory MC','Full text'],rows,'llrrrr')
add[3]+=page(3,'Position and fixed-target document load','Each complete row uses the same320 target questions across64 contexts. Position varies at approximately16K tokens. Document load varies1/4/16 documents at approximately32K tokens, with the target position fixed. Additional documents are from a reserved, reused background collection.',body,'These curves estimate retention of the fixed target, not retention of every stored document. The small load differences occur after substantial loss from the original short-document baseline; they should not be read as unlimited capacity. Document count is not an exact fact-count manipulation.')
rows=[]
for m in METHODS:
 for load in [1,4,16]:
  for role in (['target'] if load==1 else ['target','background']):
   x=pick(B['all_stored_document_recall'],method=m,load=load,role=role,condition='P')
   rows.append([M[m],load,role,x.get('contexts',0),x.get('observations',0)]+[val(pick(B['all_stored_document_recall'],method=m,load=load,role=role,condition=c)) for c in ['B','P','C','O']])
body=tab(['Method','Load','Questions about','Contexts','Q evaluations','No mem.','Memory','Full text','Doc oracle'],rows,'lr l rrrrrr'.replace(' ',''))
rows=[]
for x in B['all_stored_document_recall']:
 if 'contrast' in x:rows.append([M[x['method']],x['load'],x['role'],x['contrast'].replace('P','Memory').replace('B','No memory').replace('C','Full text').replace('O','Doc oracle'),x['contexts'],ci(x)])
body+='\n\\textbf{Paired accuracy differences (percentage points).}\n'+tab(['Method','Load','Questions about','Comparison','Contexts','Difference [95% CI]'],rows,'lrllrr')
add[3]+=page(3,'Recall of every stored document','The full design has192 contexts:64 each at1/4/16 documents. Ask5/20/80 questions per context, producing6,720 repeated question evaluations from420 unique questions on84 documents. The document oracle supplies only the released document associated with the question. Counts below include scored contexts only.',body,'Partial rows are descriptive and may be biased by completion order. Background questions recur across contexts; the counts are not independent-question counts. Only target questions are fixed across loads. The all-question total changes its question population, so it is not a paired fixed-question capacity estimate.')
# AXIS 4: all composition/boundary/maintenance/multi-hop outputs.
rows=[]
for m in METHODS:
 for setting,label in [('document','1 document'),('combined2','2 concatenated'),('combined4','4 concatenated'),('replaced4','4, one replaced')]:
  x=natural(m,setting,'P');rows.append([M[m],label,x.get('contexts',0),val(natural(m,setting,'B'),'context_macro_mean'),val(x,'context_macro_mean'),val(natural(m,setting,'C'),'context_macro_mean')])
body=tab(['Method','Source documents','Contexts','No memory','Memory MC','Full text'],rows,'llrrrr')
rows=[]
for m in ['ga','d2l']:
 for t in ['append1','append2','append4','replace4']:
  a=pick(S['maintenance']['quality'],method=m,transition=t,mode='offline');b=pick(S['maintenance']['quality'],method=m,transition=t,mode='online');cmp=pick(S['maintenance']['comparison'],method=m,transition=t)
  rows.append([M[m],t.replace('append','Append ').replace('replace','Replace in '),val(a),val(b),ci(cmp['accuracy_change']),pct(cmp['prediction_disagreement']['mean'])])
body+='\n\\textbf{Native fixed-block updates:64 contexts /320 target questions per row.}\n'+tab(['Method','Operation','Offline MC','Online MC','Online minus offline [CI]','Answers differ (%)'],rows,'llrrrr')
add[4]+=page(4,'Concatenation, native append and replacement','Compare a writer applied to concatenated source documents with a separate native fixed-block procedure. Offline rebuilds the memory from cached component statistics/factors; online appends or replaces a background component. Both read the same five target questions. These are distinct from effective-operator sum/mean/SVD/TIES merging.',body,'D2L offline/online predictions match on these cases. GA has small prediction differences at four blocks, so numerical identity is not assumed even when mean accuracy is unchanged. Replacing a background document does not edit the target facts. This is not a test of forgetting the removed document because its questions are not scored here.')
rows=[]
for m in ['ga','d2l']:
 rows.append([M[m],64,320,val(pick(K['boundary'],method=m,metric='native_accuracy')),val(pick(K['boundary'],method=m,metric='shifted_accuracy')),ci(pick(K['boundary'],method=m,metric='shifted_minus_native'))])
body=tab(['Method','Contexts','Questions','Native MC','Shifted MC','Change (pp) [95% CI]'],rows,'lrrrrr')
rows=[]
for m,d in S['merger_selection'].items():
 for rule,x in d['selected'].items():rows.append([M[m],rule,8,128,num(x['strength']),num(x['density']),pct(x['family_mean'])])
body+='\n\\textbf{Development-only merger selection; not held-out test results.}\n'+tab(['Method','Rule','Dev documents','Rank','Strength','TIES density','Dev MC (%)'],rows,'llrrrrr')
body+='\nGA/D2L held-out merger tests have0/64 scored target documents at this snapshot. LIFT development/test results are pending. The native-to-singleton deployment audit has no held-out rows yet; there is no new test-set merger ranking.\n'
add[4]+=page(4,'Boundary sensitivity and merger-selection status','Shift the native writing boundaries by half a window while keeping exactly the same16K-token source text and320 question prompts. LIFT has no equivalent externally supplied block-boundary condition. Merger hyperparameters are chosen on eight reserved development events with a separate background collection.',body,'The measured boundary changes are small relative to their intervals, but D2L is already close to its no-memory baseline here. This is not evidence of universally robust chunking. Development accuracy is shown for transparency only; it cannot establish the best merger on the64 held-out documents. Equal rank is not equal byte budget.')
rows=[]
for m in METHODS:
 for form in ['longbench','memory_title']:
  for metric in ['answer_f1','exact_match']:
   rows.append([M[m],FORM[form],'F1' if metric=='answer_f1' else 'EM']+[val(absval(m,form,c,metric,task='musique',probe='main')) for c in ['B','M0','P','W','C','O']])
body=tab(['Method','Prompt','Score','No mem.','Disabled','Matching','Wrong','Full text','Support'],rows,'lllrrrrrr')
body+='\n\\textbf{Constituent questions:176 questions from the same64 answerable contexts.}\n'
rows=[]
for m in METHODS:
 for form in ['longbench','memory_title']:
  rows.append([M[m],FORM[form]]+[val(absval(m,form,c,'answer_f1',task='musique',probe='atomic')) for c in ['B','P','C','O']]+[val(absval(m,form,'P','exact_match',task='musique',probe='atomic'))])
body+=tab(['Method','Prompt','Base F1','Memory F1','Full-text F1','Support F1','Memory EM'],rows,'llrrrrr')
add[4]+=page(4,'MuSiQue main and constituent questions','Use64 author-released main questions:32 two-hop,16 three-hop and16 four-hop. Each source preserves all20 paragraphs. The176 constituent questions use the released decomposition, with previous gold answers substituted at read time only. Main-answer and constituent scores below are on answerable contexts; no unanswerable row is scored as ordinary answer quality. Constituent scores average within each context and then across64 contexts.',body,'GA and LIFT improve main-answer F1 over the roughly5-point no-memory baseline; D2L shows little gain with the LongBench prompt. Full-context and support-oracle results remain well below perfect, so reader limitations are substantial. The two prompts are reported separately, not selected by their test scores.')
rows=[]
for x in B['musique_compositionality_gap']:
 rows.append([M[x['label']],FORM[x['prompt']],CNAME[x['condition']],x['total_question_groups'],x['denominator'],x['numerator'],pct(x['gap']),('--' if x['ci95'] is None else f"[{100*x['ci95'][0]:.1f}, {100*x['ci95'][1]:.1f}]")])
body=tab(['Method','Prompt','Condition','Groups','All constituents correct','Main wrong','Gap (%)','95% interval'],rows,'lllrrrrr')
add[4]+=page(4,'Reasoning conditional on successful recall','For each main question, first require every constituent answer to be exactly correct. The gap is the fraction of those eligible cases with an incorrect main answer. All scores use the full64-question selection before this separately labelled diagnostic. An empty denominator is undefined.',body,'With the LongBench prompt, GA/D2L have no adapter-only cases with every constituent answer correct; LIFT has five, with one main-answer failure. These tiny, method-specific subsets do not support a reliable cross-method reasoning ranking. Strict constituent EM can reject equivalent answer forms. Bootstrap ratios recompute the denominator on each draw; intervals with few eligible cases are unstable.')
# AXIS 5: wording and sufficiency, including failed conditions.
rows=[]
for m in METHODS:
 for c in ['B','M0','P','C']:
  pair=pick(N['wording_paired_differences'],method=m,condition=c);alt=pick(N['table'],scope='natural_wording',method=m,condition=c,setting='alternate');original=alt['context_macro_mean']-pair['context_macro_mean'];rows.append([M[m],CNAME[c],61,182,pct(original),pct(alt['context_macro_mean']),ci(pair,'context_macro_mean')])
body=tab(['Method','Condition','Documents','Question pairs','Original MC','Alternate MC','Change (pp) [95% CI]'],rows,'llrrrrr')
add[5]+=page(5,'Complete alternate-wording results','All three methods are now complete on182 released alternate questions paired with their originals, across61 documents. Pairing uses the authors\' duplicate-fact annotation and identical released answer; the original choices stay fixed. Means weight each document equally. Original scores here use only the182 matched originals, not all320 original questions.',body,'The completed LIFT result is added alongside GA/D2L. Small mean differences do not establish that every question is answered consistently; they summarize correctness on the paired set. The alternate wording is released benchmark text, not paraphrases generated by this study.')
rows=[]
for m in METHODS:
 for c in CONDS:
  counts=pick(S['sufficiency_counts'],method=m,condition=c);suff=pick(B['musique_official_joint'],label=m,prompt='longbench',condition=c,metric='suff');a=counts.get('answerable_yes',0);u=counts.get('unanswerable_no',0)
  rows.append([M[m],CNAME[c],f'{a}/64',f'{u}/64',pct((a+u)/128),val(suff),val(pick(B['musique_official_joint'],label=m,prompt='longbench',condition=c,metric='f1')),val(pick(B['musique_official_joint'],label=m,prompt='longbench',condition=c,metric='em'))])
body=tab(['Method','Condition','Answerable: yes','Unanswerable: no','Binary acc.','Both correct','Joint F1','Joint EM'],rows,'llrrrrrr')
body+='\nAll percentages use the64 matched question groups (binary accuracy uses128 decisions). Always answering yes or always answering no gives50\% binary accuracy but0\% both-correct and joint scores. Joint F1/EM give credit to the answerable-context answer only when both sufficiency decisions in the pair are correct.\n'
rows=[]
for m in METHODS:
 for c in CONDS:
  rows.append([M[m],CNAME[c]]+[val(pick(B['musique_official_joint'],label=m,prompt='memory_title',condition=c,metric=k)) for k in ['suff','f1','em']])
body+='\n\\textbf{Document-title main-answer prompt: same sufficiency decisions.}\n'+tab(['Method','Condition','Both sufficient/insufficient correct (%)','Joint F1','Joint EM'],rows,'llrrr')
add[5]+=page(5,'MuSiQue missing-evidence pairs','Use the released answerable and unanswerable context for each of64 questions, giving128 contexts. A separate likelihood-based yes/no query asks whether the source contains enough information. We use the authors\' paired answer/sufficiency metric. No writer sees the sufficiency label or evaluation question.',body,'Near-zero joint scores are explained by poor discrimination between the two contexts, not by missing evaluations. The yes/no counts expose this directly. Even full text has limited joint accuracy, so these results do not isolate a memory-only deficit. This separate sufficiency probe is not a measurement of spontaneous free-generation abstention.')
# AXIS 6: absolute and crossed intervals.
rows=[]
for m in METHODS:
 for dataset,label in [('gsm8k','GSM8K'),('ifeval','IFEval'),('mmlu_pro','MMLU-Pro')]:
  x=pick(B['preservation_crossed_intervals'],method=m,dataset=dataset,contrast='P-B');y=pick(B['preservation_crossed_intervals'],method=m,dataset=dataset,contrast='P-M0')
  base=pick(N['table'],scope='natural_preservation',method=m,setting=dataset,condition='B');active=pick(N['table'],scope='natural_preservation',method=m,setting=dataset,condition='P');off=pick(N['table'],scope='natural_preservation',method=m,setting=dataset,condition='M0')
  assert active.get('contexts')==x.get('memory_documents')
  rows.append([M[m]+(' (partial)' if x.get('partial') else ''),label,x.get('memory_documents',0),x.get('unique_probes',0),val(base,'context_macro_mean'),val(off,'context_macro_mean'),val(active,'context_macro_mean'),ci(x),ci(y)])
body=tab(['Method','Task','Docs','Unique Q','No memory','Disabled','Active'],[x[:7] for x in rows],'llrrrrr')
body+='\n'+tab(['Method','Task','Docs','Active minus base (pp) [95% CI]','Active minus disabled (pp) [95% CI]'],[[x[0],x[1],x[2],x[7],x[8]] for x in rows],'llrrr')
body+='\nIntervals cross-resample memory documents and unique probe IDs within each task, keeping conditions paired. They do not treat the repeated probes as independent questions. All64 GA/D2L document adapters are complete. LIFT uses only the completed document adapters shown.\n'
add[6]+=page(6,'Natural-document capability preservation','Use exactly the same96 GSM8K questions,96 IFEval prompts and98 MMLU-Pro questions for every document adapter. Score final-answer EM, strict prompt-level instruction following, and the declared constrained-letter MMLU-Pro protocol. Values are percentages; brackets are95\% crossed-bootstrap intervals.',body,'The official GSM8K scorer requires the final-answer marker \\texttt{\\#\\#\\#\\#}; its failures can include answer-format errors, not just arithmetic errors. The completed GA/D2L runs show substantial declines under the stated scoring protocols, including roughly30 percentage points on GSM8K. This is behavior under an active adapter, not permanent damage to the pretrained model. LIFT is partial. The earlier context-only intervals are superseded for these uncertainty statements by the crossed intervals shown here.')
# AXIS 7: timings/storage and native update costs, preserving retrieval table above.
settings=[('document','Original')]+[(s,l) for s,l in lengths[1:]]+[('position10','Position10%'),('position90','Position90%'),('load1','Load1'),('load4','Load4'),('load16','Load16'),('identical','Identical'),('irrelevant','Irrelevant'),('combined2','Concat2'),('combined4','Concat4'),('replaced4','Replace4')]
body=''
for m in ['ga','d2l']:
 rows=[]
 for setting,label in settings:
  def cost(metric):return pick(K['cost_components'],method=m,setting=setting,metric=metric)
  t=cost('write_inference_seconds');st=cost('serialized_bytes');aux=cost('statistics_bytes');peak=cost('peak_allocated_bytes')
  if not t:continue
  rows.append([label,t['contexts'],num(t['mean']),num(st['mean']/2**20,1),num(aux['mean']/2**20,1) if aux else '--',num(peak['mean']/2**30,2) if peak else '--'])
 body+='\n\\textbf{'+M[m]+': mean measured components.}\n'+tab(['Setting','Contexts','Writer inference (s)','Adapter file (MiB)','Cached stats (MiB)','Peak allocated (GiB)'],rows,'lrrrrr')
add[7]+=page(7,'Natural-source writing and storage measurements','Report means over available target-context memories; development/background-only documents are excluded. GA timing covers writer inference and D2L timing covers its native iterative writer. Adapter serialization, cached statistics, resident writer checkpoints and the base model are different storage categories. Peaks are recorded process allocations, not isolated adapter workspace.',body,'These are writing/storage components, not a matched end-to-end cost comparison. Longer source text increases the work of writing even when final adapter size is fixed. Different methods adapt different modules and have different rank/byte budgets. Missing entries are unavailable measurements, not zero cost.')
rows=[]
for setting,label in settings:
 def cost(metric):return pick(K['cost_components'],method='lift',setting=setting,metric=metric)
 t=cost('training_seconds_cached_qa')
 if not t:continue
 rows.append([label,t['contexts'],num(t['mean']),num(cost('load_and_training_seconds').get('mean')),num(cost('teacher_generation_seconds').get('mean')),num(cost('serialized_bytes')['mean']/2**20,1)])
body=tab(['LIFT source','Contexts','Training, cached QA (s)','Load + training (s)','Teacher record (s)','Adapter (MiB)'],rows,'lrrrrr')
body+='\nTeacher record time is the source-level elapsed value stored by the pipeline, not exclusive GPU allocation; source requests can run concurrently and reuse cached sentence responses. Do not sum it across sources as total GPU time. The timers overlap and must not be added.\n'
rows=[]
for m in ['ga','d2l']:
 for t in ['append1','append2','append4','replace4']:
  def cost(mode,metric):return pick(S['maintenance']['costs'],method=m,transition=t,mode=mode,metric=metric)
  rows.append([M[m],t.replace('append','Append ').replace('replace','Replace '),num(cost('offline','seconds')['mean']*1000,1),num(cost('online','seconds')['mean']*1000,1),num(cost('online','maintenance_new_write_seconds')['mean']),num(cost('online','memory_bytes')['mean']/2**20,1)])
body+='\n\\textbf{Fixed-block native update costs:64 contexts per row.}\n'+tab(['Method','Operation','Offline rebuild (ms)','Online update (ms)','New component write (s)','Memory (MiB)'],rows,'llrrrr')
add[7]+=page(7,'LIFT training and native update components','LIFT follows the full official source-specific QA and five-epoch recipe, ported to Mistral. Native append/replacement timing reuses independently encoded fixed components and excludes restoration of the previous cached state. New-component writing is shown separately from update arithmetic.',body,'Cached-QA training time is not the cost of creating a LIFT memory from scratch. Likewise, fast native update arithmetic does not make writing the new component free. Reading, model loading, retrieval indexing, retry allocation and amortization are not fully reconciled here; no end-to-end break-even query count is claimed.')
rows=[]
for m in METHODS:
 for form in ['official','memory_title','concise']:
  def rt(metric):return pick(S['read_timers'],method=m,prompt=form,metric=metric)
  rows.append([M[m],FORM[form],320,num(rt('generation_seconds')['mean'],3),num(rt('diagnostic_likelihood_seconds')['mean'],3),num(rt('generated_tokens')['mean'],1)])
add[7]+=page(7,'Separated read-time measurements','Use the completed matching-adapter generation reads on64 original FictionalQA documents and320 questions. Timers synchronize the GPU and separate answer generation from the additional gold-answer likelihood diagnostic. Means weight documents equally.',tab(['Method','Prompt','Questions','Generation (s)','Diagnostic likelihood (s)','Generated tokens'],rows,'llrrrr'),'These measurements exclude writing, loading and adapter activation. Output lengths differ across methods/prompts, and jobs run on allocated cluster hardware. They are descriptive read components, not an equal-output throughput benchmark or total service latency.')
# Frozen coverage table in the final addition, all earlier material remains untouched.
rows=[]
for x in N['coverage']:
 rows.append([{'natural_axes':'Natural contexts','natural_wording':'Alternate wording','natural_preservation':'Preservation'}[x['scope']],M[x['method']],x['states'].get('ok',0),sum(x['states'].values()),x['scored_rows'],x['expected_scheduled_reads']])
for x in B['coverage']:
 if x['scope'] not in ['robust_evals','natural_load_recall']:continue
 rows.append(['Prompt + MuSiQue' if x['scope']=='robust_evals' else 'All-document recall',M[x['label']],x['states'].get('ok',0),sum(x['states'].values()),x['scored_rows'],x['expected_reads_in_prepared_shards']])
for x in E['coverage']:rows.append(['BioCite edits',M[x['method']]+' seed'+str(x['seed']),x['states'].get('ok',0),x['expected_shards'],x['scored_rows'],x['expected_rows']])
add[7]+=page(7,'Snapshot coverage and interpretation','This addition freezes summaries refreshed at17:11--17:12 UTC on November18,2026. A completed batch means its outputs have been scored, not that an entire evaluation axis is scientifically complete. Counts below are processing batches and repeated read evaluations, not independent documents/questions.',tab(['Evaluation','Method','Scored batches','Planned batches','Scored reads','Planned reads'],rows,'llrrrr'),'No failed read rows appear in the completed main robustness, natural context, native maintenance or boundary sets used here. Pending data are not zeros. Full machine-readable summaries, confidence intervals and source hashes are included in the source package. Remaining scientific gaps include validated full-document fact edits, exact fact-count scaling, byte-matched cross-method capacity, and complete end-to-end cost. The separate EntiGraph results following this addition are unchanged.')
# Figure: the same source data used in the length table.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(6.5,2.45))
for m,color in [('ga','#3b82f6'),('d2l','#14b8a6')]:
 vals=[natural(m,s,'P') for s,l in lengths];y=np.array([v['context_macro_mean']*100 for v in vals]);lo=np.array([v['ci95'][0]*100 for v in vals]);hi=np.array([v['ci95'][1]*100 for v in vals]);ax.errorbar(range(6),y,yerr=np.stack([y-lo,hi-y]),color=color,marker='o',capsize=3,label=M[m],lw=1.5)
ax.set_xticks(range(6),['Original','4K','16K','32K','64K','128K']);ax.set_xlabel('Source length (target document near the middle)');ax.set_ylabel('Adapter-only MC accuracy (%)');ax.set_ylim(15,85);ax.axhline(25,color='#aaaaaa',ls=':',lw=1,label='Chance (25%)');ax.legend(frameon=False,ncol=3,loc='upper right');fig.tight_layout();fig.savefig(P/'figures/natural_scaling_nov18.pdf');plt.close(fig)
# Normalise spacing in newly generated prose only; never alter retained text.
for axis,text in add.items():
 text=re.sub(r'\b(all|same|every|original|with|across|over|uses|use|on|of|at|from|than|only|and|roughly|about|before|after|the|for|mean|format|prompt|seed|seeds|source|same|gives|but|score|scores|documents|contexts|questions|already|document|available|includes|condition|approximately|seed|November|Ask|contain|has|producing|text|varies|giving|is|or|remains|full|have|are|pointwise|bootstrap|Load|Concat|Position|Replace)(?=\d)',r'\1 ',text,flags=re.I)
 text=re.sub(r'(?<=\d)(?=questions|contexts|documents|unique|two-hop|three-hop|four-hop)', ' ',text)
 text=text.replace('by100','by 100').replace('a64','a 64').replace('a16K','a 16K').replace('a32K','a 32K').replace('than64','than 64').replace('November18,2026','November 18, 2026').replace('seed42','seed 42').replace('seed43','seed 43').replace('seed44','seed 44')
 (G/f'axis{axis}.tex').write_text(text)
archive=Path('/tmp/pma_additive_archive.txt').read_text().strip();original=(Path(archive)/'main.tex').read_text();main=original.replace('\\usepackage[hidelinks]{hyperref}', '\\usepackage{longtable}\n\\usepackage[hidelinks]{hyperref}')
notice='\n\\textbf{New results added November 18, 2026 (17:12 UTC snapshot).} All earlier text, tables and figures are retained. Dated additions immediately follow each axis and supersede earlier pending-status statements. Partial results show their actual counts.\n'
main=main.replace('\\begin{document}','\\begin{document}'+notice,1)
for axis in range(1,8):
 marker='\\newpage\n\\axis{Axis '+str(axis+1) if axis<7 else '\\newpage\n\\axis{Separate EntiGraph'
 assert main.count(marker)==1,marker
 main=main.replace(marker,'\\input{generated/update_20261118_1712/axis'+str(axis)+'.tex}\n\n'+marker)
(P/'main.tex').write_text(main)
# Removing only our exact insertions must recover the previous source byte for byte.
restored=main.replace('\\usepackage{longtable}\n','').replace(notice,'')
for axis in range(1,8):restored=restored.replace('\\input{generated/update_20261118_1712/axis'+str(axis)+'.tex}\n\n','')
assert restored==original,'Existing material changed'
validation={'status':'ok','earlier_source_recovered_exactly_after_removing_additions':True,'earlier_main_sha256':hashlib.sha256(original.encode()).hexdigest(),'archive':archive,'added_sections_by_axis':dict(used),'all_existing_tables_preserved':all(x in main for x in re.findall(r'\\begin\{tabular\}.*?\\end\{tabular\}',original,re.S)),'all_existing_figure_references_preserved':all(x in main for x in re.findall(r'\\includegraphics[^\n]+',original)),'snapshot_sha256':hashlib.sha256((D/'snapshot.json').read_bytes()).hexdigest()}
(P/'additive_validation.json').write_text(json.dumps(validation,indent=2)+'\n');print(json.dumps(validation,indent=2))
