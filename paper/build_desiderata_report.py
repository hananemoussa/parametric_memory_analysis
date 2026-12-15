"""Consolidated, desideratum-led companion report from frozen measured results."""
from pathlib import Path
import json,ast,hashlib,datetime
P=Path(__file__).resolve().parent;D=P/'data/update_20261118_1857';OLD=P/'data/update_20261118_1712'
S=json.loads((OLD/'snapshot.json').read_text());N=json.loads((D/'natural.json').read_text());B=json.loads((D/'robust.json').read_text());E=json.loads((D/'edits.json').read_text());K=json.loads((D/'boundary_cost.json').read_text());F=S['reports']['released']
for node in ast.parse((P/'add_results_nov18.py').read_text()).body:
 if isinstance(node,ast.FunctionDef) and node.name in ['pick','esc','pct','num','ci','val','tab']:exec(compile(ast.Module(body=[node],type_ignores=[]),'helpers','exec'))
old_tab=tab
def tab(headers,rows,align=None):
 text=old_tab(headers,rows,align)
 if len(rows)<=12:
  text='\\Needspace{'+str(2.5+len(rows)*0.85)+'\\baselineskip}\n'+text
 return text
M={'ga':'GA','d2l':'D2L','lift':'LIFT'};FORM={'official':'Released','memory_title':'Title','concise':'Concise'};parts=[]
def put(t):parts.append(t)
def section(i,title,desideratum):
 put('\\clearpage\n\\section{'+title+'}\\label{axis'+str(i)+'}\n\\textbf{Desired memory property.} '+desideratum+'\n')
def block(title,setup,body,comment):
 if title in ['Are unchanged facts preserved?','Natural generated-answer QA and short biographies','Evidence position and document load','Source domains and established reasoning/code tasks','Writing time and memory storage']:
  put('\\newpage\n')
 if title in ['Evidence position and document load','Writing time and memory storage']:
  put('')
 if title=='Unrelated tasks with FictionalQA adapters active':
  put('')
 put('\\Needspace{10\\baselineskip}\n\\subsection{'+title+'}\n\\setup '+setup+'\n\\result\n'+body+'\n\\comment '+comment+'\n')
def status(s):
 text='\\paragraph{What remains unresolved.} '+s+'\n'
 if s.startswith('The plan calls for complete cold'):
  idx=next(i for i,t in enumerate(parts) if '\\label{axis7}' in t)
  parts.insert(idx+1,text)
 else:put(text)

def nat(m,s,c):return pick(N['table'],scope='natural_axes',method=m,setting=s,condition=c,metric='acc')
def av(m,p,c,metric,study='prompt_robustness',probe='fact'):return pick(B['absolute'],label=m,prompt=p,condition=c,metric=metric,study=study,probe=probe)
def released(m,ds,c,metric):return pick(F['table'],method=m,dataset=ds,condition=c,metric=metric,subset='all')
def percent_nat(m,s,c):return pct(nat(m,s,c).get('context_macro_mean'))
put(r'''\documentclass[10pt]{article}
\usepackage[a4paper,margin=0.8in]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{times,microtype,graphicx,booktabs,amsmath,xcolor,longtable,tabularx}
\usepackage[hidelinks]{hyperref}
\setlength{\parindent}{0pt}\setlength{\parskip}{3pt}\setlength{\LTpre}{3pt}\setlength{\LTpost}{4pt}
\setlength{\tabcolsep}{6pt}\renewcommand{\arraystretch}{1.1}
\graphicspath{{figures/}}
\newcommand{\Needspace}[1]{\par\begingroup\dimen0=\pagegoal\advance\dimen0 by -\pagetotal\ifdim\dimen0<#1\newpage\fi\endgroup}
\newcommand{\setup}{\par\textbf{Setup.} }
\newcommand{\result}{\par\textbf{Result.}\par}
\newcommand{\comment}{\par\textbf{Interpretation.} }
\hypersetup{pdftitle={Parametric memory: seven desiderata and the evidence so far}}
\begin{document}
{\LARGE\bfseries Parametric memory:\\seven desiderata and the evidence so far}\par
\textbf{Consolidated results, November 18, 2026.}

When a model encodes a document into its parameters before seeing the questions, what useful memory properties does it acquire, and at what cost? This document follows the seven axes in the original project plan. Each result is grouped with the property it tests. It replaces the chronological presentation, not the experiments.

\begin{tabularx}{\textwidth}{@{}lX@{}}\toprule
Desideratum & Question\\\midrule
\hyperref[axis1]{1. Information retention} & What information remains accessible, including precise details?\\
\hyperref[axis2]{2. Sensitivity and specificity} & Does memory track factual changes and preserve unrelated facts?\\
\hyperref[axis3]{3. Capacity and scaling} & What happens with more text, more documents, or different evidence positions?\\
\hyperref[axis4]{4. Compositionality} & Can memories coexist, and can their information be used together?\\
\hyperref[axis5]{5. Transfer} & Can the same memory support different questions, formats, and domains?\\
\hyperref[axis6]{6. Capability preservation} & Does the active memory preserve unrelated abilities?\\
\hyperref[axis7]{7. Retrieval and efficiency} & When are weights, retrieval, or both useful at a given cost?\\\bottomrule
\end{tabularx}

\textbf{How to read the results.} GA and D2L use released writers. LIFT uses the official source-derived QA and five-epoch LoRA recipe, ported to Mistral; we train its document adapters ourselves. All three use Mistral-7B-Instruct-v0.2. Writers receive source text, never downstream questions, choices, or answers. The released EntiGraph/Llama comparison is reported separately wherever relevant; it is not ranked against the Mistral methods.

\textbf{Conditions.} ``Memory'' means the correct document adapter with no document text in the question prompt. ``No memory'' means the plain reader. ``Wrong'' uses an unrelated document adapter. ``Full text'' supplies the document to the plain reader. An ``oracle'' supplies the known relevant document or supporting paragraphs; it is a diagnostic, not deployable retrieval.

\textbf{Scores.} EM is generated-answer exact match. F1 measures answer-token overlap and is displayed on a 0--100 scale. MC accuracy chooses the candidate answer with the highest summed log likelihood; it does not generate an option letter. MC normalized is a secondary length-normalized score. These measures are not interchangeable. Full-text performance is a reading control, not a guaranteed ceiling.

\textbf{Snapshot and uncertainty.} This reorganizes the results already in the companion report: summaries at 18:57 UTC and cost records at 18:58 UTC on November 18. It is not a new live job check. Partial rows state actual contexts/questions; a dash means unavailable or undefined, not zero. Intervals are descriptive 95\% intervals. Document-bootstrap intervals are used for paired comparisons; preservation resamples both document adapters and probe questions. Multiple exploratory contrasts are not simultaneous significance tests. The companion report retains the full tables and earlier snapshots.
''')
section(1,'Information retention','Remember useful information from a source, including precise details, and make it accessible when queried.')
block('Which answers are generated, and which are selected?',
'Each document is encoded once, and its frozen memory answers all associated questions. All three methods use the same benchmark selections.',
tab(['Benchmark','Sources','Questions','Answer format','Main score'],[['QASPER','64 papers',188,'Generation','F1'],['MultiFieldQA','64 passages',64,'Generation','F1'],['FictionalQA','64 documents',320,'Generation + MC','EM / F1 / accuracy'],['BioCite','64 contexts',259,'Generation','EM / F1'],['Identifier diagnostic','64 contexts',512,'Generation','EM']],'lll ll'.replace(' ','')),
'Generation asks the model to produce an answer. MC evaluates candidate answers supplied by the benchmark. A gap between them does not by itself establish whether the writer failed to encode the fact or the reader failed to produce it.')
rows=[]
for m in M:
 rows.append([M[m],val(av(m,'official','B','acc')),val(av(m,'official','P','acc')),val(av(m,'official','P','exact_match')),val(av(m,'official','P','answer_f1')),val(av(m,'official','C','acc')),val(av(m,'official','C','exact_match'))])
block('FictionalQA: recognition and generation side by side',
'Use 64 released fictional-event documents and all 320 questions. Each question has four released answer choices. The table uses the released question prompt for both readouts, with identical input tokens before generation or candidate scoring. Chance MC accuracy is 25\%.',
tab(['Method','No-memory MC','Memory MC','Memory EM','Memory F1','Full-text MC','Full-text EM'],rows),
'All three adapters substantially improve MC accuracy over the roughly 30\% no-memory baseline. Generated-answer EM is much lower, especially for D2L. Even full-text generation has low EM under this prompt, so low EM alone cannot diagnose missing memory. Wording, verbosity, and access to candidate answers matter. The prompt-variation control is grouped under Axis 5; it confirms that prompt mismatch alone does not explain the gap.')
rows=[]
for m in M:rows.append([M[m]]+[pct(released(m,'biocite',c,k).get('question_weighted_mean')) for c,k in [('B','exact_match'),('P','exact_match'),('P','answer_f1'),('C','exact_match'),('C','answer_f1')]])
legacy=json.loads((P/'data/results_snapshot.json').read_text())
natural_rows=[]
for dataset,title in [('qasper','QASPER'),('multifieldqa','MultiFieldQA')]:
 for m in M:
  values=[pick(legacy['table'],scope='primary',method=m,dataset=dataset,condition=c,answer_type='natural',probe_variant='generation',retrieval_budget=None) for c in ['B','P','C']]
  assert all(values)
  natural_rows.append([title,M[m]]+[pct(v['mean_over_families']) for v in values])
body=tab(['Dataset','Method','No-memory F1','Memory F1','Full-text F1'],natural_rows,'llrrr')
body+='Scores average within each source and then equally across sources. QASPER no-memory/memory scores cover 64 papers and 188 questions; full text is available for 63 papers and 187 questions. One full-text question is unavailable, not scored as zero. MultiFieldQA uses all 64 passages/questions. LIFT memory scores retain four failed QASPER reads and one failed MultiFieldQA read in their denominators. Controls are shown as measured in each method run rather than collapsed across runs.\n'

body+='\n\n\\textbf{BioCite: generated answers.}\n'+tab(['Method','No-memory EM','Memory EM','Memory F1','Full-text EM','Full-text F1'],rows)
block('Natural generated-answer QA and short biographies',
'QASPER has 64 papers and 188 questions; MultiFieldQA has 64 passages and 64 questions. BioCite retention uses 64 released contexts and 259 questions. This BioCite selection differs from the 384-question factual-edit experiment in Axis 2. QASPER and MultiFieldQA use their benchmark answer scoring.',body,
'GA and LIFT improve over no-memory F1 on both natural QA selections, while D2L falls below it. QASPER full-text and memory averages use slightly different samples and are not a strictly paired comparison. LIFT also recalls short BioCite facts well. D2L\'s BioCite F1 is much higher than its EM, and full-text BioCite EM is near zero despite substantial F1. These differences make answer formatting a material limitation of an EM-only interpretation. Scores across these benchmarks should not be averaged into a single memory score.')
block('One retained exact-identifier diagnostic',
'The original locally constructed test has 64 contexts and 512 questions asking for arbitrary exact values. It is retained once to document this particular memorization difficulty.',
tab(['Method','Memory exact match (%)'],[['GA','0.0'],['D2L','0.0'],['LIFT','12.5']])+ 'Providing the text in the prompt yields approximately 92\% exact match.\n',
'This exposes weak exact-value recall in this setting. The near-zero adapter baseline makes it unsuitable for the main sensitivity, scaling, and composition comparisons; those now use natural-language benchmarks.')
put('\\paragraph{Separate EntiGraph result.} On 3,677 QuALITY questions from 212 distinct articles, no-context MC accuracy is 39.3\\% for Llama-3-8B and 55.7\\% for its released EntiGraph checkpoint. The article-weighted gain is 16.3 percentage points [14.4, 18.3]. These articles were available during adaptation. This is one fixed corpus memory, not newly written per-document adapters.\n')
status('The tests establish task-dependent accessibility, not lossless storage or an inherent representational limit of LoRA. The original controlled coarse-versus-fine precision objective is not fully replaced by comparing different natural benchmarks.')
section(2,'Sensitivity, specificity, and invariance','Reflect factual changes, use the particular source, preserve unchanged facts, and ignore changes that should not matter.')
rows=[]
for m in M:rows.append([M[m]]+[val(av(m,'official',c,'acc')) for c in ['B','P','W','C']])
block('Does the answer depend on the right source?',
'FictionalQA uses the same 64 documents and 320 questions as Axis 1. The wrong-adapter control uses a different document. All values below are MC accuracy with the released prompt.',
tab(['Method','No memory','Correct adapter','Wrong adapter','Full text'],rows),
'The benefit is specific to the matching document: wrong adapters remain close to the no-memory baseline. This is stronger evidence of source-specific access than comparing only an adapter with the plain model.')
rows=[];unch=[]
for x in E['paired_results']:
 if x['condition']!='P' or x['seed']!=42:continue
 c=x['changed_facts'];u=x['unchanged_facts']
 rows.append([M[x['method']],x['facts_changed'],c['questions'],c['correct_before'],c['correct_after'],c['retained_correct'],c['old_answer_after']])
 unch.append([M[x['method']],x['facts_changed'],u['questions'],u['correct_before'],u['correct_after'],u['lost_correct'],u['gained_correct']])
block('Do factual edits change the answer?',
'Use 64 released BioCite contexts, each with six questions: 384 questions. Replace 1, 2 or 3 attributes with other released values of the same attribute, producing 256 source versions including originals. This is a locally constructed intervention on a released dataset. Every version receives a fresh adapter; this does not edit the old adapter in place. All primary runs are complete.',
tab(['Method','Edits','Changed Q','Before','After','Both correct','Old after'],rows)+'Before/after count correct original/replacement answers. Both requires both successes; old after counts stale original answers.\n',
'LIFT starts with 327/384 original answers correct. Its edited-fact EM is 92.2\%, 88.3\%, and 87.5\% after 1, 2, and 3 changes. Among initially correct changed answers, replacement succeeds in 49/53, 100/112, and 150/169 cases. GA is substantially lower, while D2L\'s near-zero initial EM makes conditional update success undefined. No stale old answers appear in the main LIFT rows.')
block('Are unchanged facts preserved?',
'Use the same paired context versions and score only questions about attributes that did not change. Values are counts.',
tab(['Method','Edits','Unchanged Q','Before','After','Lost','Gained'],unch),
'For LIFT, unchanged accuracy changes by -2.2, -4.7, and +1.6 percentage points after 1, 2, and 3 edits. The last net gain combines 17 losses and 20 gains. A small net change therefore does not mean every untouched fact was preserved. GA likewise has five losses and five gains at three edits despite no net accuracy change.')
rows=[]
for m in M:
 for setting,label in [('length4096','Original 4K'),('identical','Same text again'),('irrelevant','Changed distractor')]:
  x=nat(m,setting,'P');rows.append([M[m],label,x.get('contexts',0),x.get('questions_or_repeated_probes',0),pct(x.get('context_macro_mean'))])
block('Irrelevant-text changes and writing randomness',
'Keep a FictionalQA document intact within a 4K context. Reencode identical text or change surrounding PG-19 book text. Separately, train on all 64 original FictionalQA documents with seeds 42/43/44, reusing fixed teacher QA and varying training/data randomness.',
tab(['Method','Source version','Contexts','Questions','Memory MC (%)'],rows)+tab(['LIFT seed','Documents','Questions','Released-prompt MC','Released-prompt EM'],[[seed,64,320,val(av(label,'official','P','acc')),val(av(label,'official','P','exact_match'))] for seed,label in [(42,'lift'),(43,'lift-seed43'),(44,'lift-seed44')]]),
'The completed seed runs show that the generation--MC gap persists across training seeds. This measures optimizer variability with a fixed teacher cache, not variability in teacher generation. Missing 4K comparison rows remain pending. The earlier BioCite seed controls cover only eight contexts each and vary initialization with the default Trainer seed; they are not equivalent to these full training repeats.')
status('Automatic full-document FictionalQA span edits were rejected before GPU evaluation because they introduced contradictions or left old values elsewhere. The completed edit conclusion therefore concerns short BioCite contexts. Incremental append/replacement is a different property and is grouped with composition in Axis 4.')
section(3,'Capacity and context scaling','Retain accessible information as source text and information load increase, without depending excessively on evidence position.')
rows=[]
for m in M:
 for setting,label in [('document','Original'),('length4096','4K'),('length16384','16K'),('length32000','32K'),('length64000','64K'),('length128000','128K')]:
  x=nat(m,setting,'P');rows.append([M[m],label,x.get('contexts',0),x.get('questions_or_repeated_probes',0),percent_nat(m,setting,'B'),percent_nat(m,setting,'P'),percent_nat(m,setting,'C')])
block('More irrelevant text around the same document',
'Keep the same 64 target documents and 320 questions. Add disjoint official PG-19 book text, placing the target near the middle. Original documents have 706--1,379 tokens. Scores are MC accuracy. Full-text reads at 64K/128K exceed the reader limit and are unavailable.',
tab(['Method','Source length','Contexts','Questions','No memory','Memory','Full text'],rows),
'Both GA and D2L lose accuracy as surrounding text grows; D2L drops sharply at 4K. Flat scores near the no-memory baseline at long lengths are not evidence of robust memory. LIFT\'s long-source sweep is still incomplete. PG-19 supplies irrelevant background text, not the target facts or questions.')
put('\\begin{center}\\includegraphics[width=.84\\textwidth]{natural_scaling_nov18.pdf}\\end{center}\n')
rows=[]
for m in M:
 for setting,label in [('position10','Position 10%'),('length16384','Position 50%'),('position90','Position 90%'),('load1','1 document'),('load4','4 documents'),('load16','16 documents')]:
  x=nat(m,setting,'P');rows.append([M[m],label,x.get('contexts',0),percent_nat(m,setting,'B'),percent_nat(m,setting,'P'),percent_nat(m,setting,'C')])
block('Evidence position and document load',
'Position varies within a roughly 16K context. Document load varies at roughly 32K tokens by adding 0, 3 or 15 other released documents. Every complete row asks the same five target questions in each of 64 contexts; background documents are reused from a reserved collection.',
tab(['Method','Setting','Contexts','No memory','Memory MC','Full text'],rows),
'Position and load are separate interventions. The load comparison measures retention of the fixed target after adding documents; it is not an exact fact-count experiment. Small differences at a low baseline cannot establish high capacity.')
rows=[]
for m in M:
 for load in [1,4,16]:
  for role in (['target'] if load==1 else ['target','background']):
   x=pick(B['all_stored_document_recall'],method=m,load=load,role=role,condition='P')
   rows.append([M[m],load,role,x.get('contexts',0),x.get('observations',0)]+[val(pick(B['all_stored_document_recall'],method=m,load=load,role=role,condition=c)) for c in ['B','P','O']])
block('Recall across every stored document',
'Ask all five questions for every included document: 5/20/80 questions per context at loads 1/4/16. The planned 192 contexts produce 6,720 repeated question evaluations from 420 unique questions on 84 documents. The oracle provides the released document associated with the question.',
tab(['Method','Load','Questions about','Contexts','Q evaluations','No memory','Memory','Doc oracle'],rows,'lr l rrrrr'.replace(' ','')),
'GA is complete at loads 1 and 4 and partial at 16. D2L is complete at load 1 and partial at 4; LIFT is pending. Partial subsets can be biased by completion order. Background questions recur, and the all-question population changes across loads, so these rows cannot be read as a paired estimate on an identical set of facts.')
status('The original plan separates text length from the number of independent facts. Document-load experiments do not fully cover the latter. A byte-matched capacity comparison across methods also remains unavailable: equal LoRA rank does not mean equal storage.')
section(4,'Compositionality','Combine memories without losing their contents, and use facts from different pieces together.')
rows=[]
for m in M:
 for setting,label in [('document','One document'),('combined2','Two concatenated'),('combined4','Four concatenated'),('replaced4','Four, one replaced')]:
  x=nat(m,setting,'P');rows.append([M[m],label,x.get('contexts',0),x.get('questions_or_repeated_probes',0),percent_nat(m,setting,'P')])
block('Writing concatenated sources versus merging adapters',
'Native source writing encodes the concatenated documents. A separate merger experiment combines independently written adapters by sum, mean, SVD-compressed sum, or the official TIES implementation. The merger study uses 8 development documents and 64 test targets, 1/2/4 component adapters, and native or rank-8/32/128 deployment. Strength and TIES density are fixed using development results only.',
tab(['Method','Native source','Contexts','Target questions','Memory MC (%)'],rows)+'\\textbf{Held-out merger results: pending.} No complete test-document score is available in this snapshot. Four GA test documents are in progress; D2L tests and LIFT development are queued.\n',
'The table measures writing a combined source, not post-hoc adapter merging. No test ranking of TIES, mean, sum or SVD is yet supported. Native LIFT trains on the full source; independently training and merging LIFT adapters is our extension. Equal rank does not equal equal byte capacity across methods.')
rows=[]
for m in ['ga','d2l']:
 for t in ['append1','append2','append4','replace4']:
  a=pick(S['maintenance']['quality'],method=m,transition=t,mode='offline');b=pick(S['maintenance']['quality'],method=m,transition=t,mode='online');c=pick(S['maintenance']['comparison'],method=m,transition=t)
  rows.append([M[m],t.replace('append','Append ').replace('replace','Replace in '),val(a),val(b),ci(c['accuracy_change']),pct(c['prediction_disagreement']['mean'])])
block('Incremental maintenance and writing boundaries',
'GA/D2L native fixed-block updates reuse cached component statistics or factors. Compare offline rebuilding with online append/replacement on 64 contexts and 320 target questions per operation. Separately shift native writing boundaries by half a window on the same 64 16K contexts and 320 questions.',
tab(['Method','Operation','Offline MC','Online MC','Change (pp) [95% CI]','Answers differ (%)'],rows,'llrrrr')+tab(['Method','Boundary accuracy change (pp) [95% CI]'],[[M[m],ci(pick(K['boundary'],method=m,metric='shifted_minus_native'))] for m in ['ga','d2l']]),
'D2L online/offline predictions match here. GA has small answer differences at four blocks, even when net accuracy is unchanged. Replacing a background document is not a test of forgetting it: only target questions are read. Boundary effects are small, but D2L is already near its no-memory baseline. This does not establish universal partition invariance.')
rows=[]
for m in M:
 for form,label in [('longbench','LongBench'),('memory_title','Title')]:
  rows.append([M[m],label]+[val(av(m,form,c,'answer_f1','musique','main')) for c in ['B','P','C','O']]+[val(av(m,form,'P','answer_f1','musique','atomic'))])
body=tab(['Method','Prompt','Base main F1','Memory main F1','Full-text main F1','Oracle main F1','Memory constituent F1'],rows,'llrrrrr')
rows=[]
for m in M:
 x=pick(B['musique_compositionality_gap'],label=m,prompt='longbench',condition='P');rows.append([M[m],64,x['denominator'],x['numerator'],pct(x['gap'])])
body+=tab(['Method','Main questions','All constituents correct','Main wrong among these','Conditional error (%)'],rows)
block('Can the reader combine recalled facts?',
'MuSiQue uses 64 released main questions: 32 two-hop, 16 three-hop and 16 four-hop. Each answerable source contains all 20 released paragraphs. We also ask 176 constituent questions. Earlier gold subanswers resolve references only at read time; writers never see these annotations. Report both fixed prompts. The final diagnostic requires every constituent answer to be exactly correct.',body,
'GA and LIFT improve main-question F1 over the base, but full-text and oracle scores show substantial reading difficulty too. There are zero eligible conditional cases for GA/D2L and only five for LIFT, one of which has a wrong main answer. This is too small to rank integration ability independently of recall. MuSiQue evaluates reasoning over an encoded source; it does not yet establish reasoning across post-hoc merged adapters.')
put('\\paragraph{Retained BABILong boundary result.} Controlled qa1 has 31 valid shared contexts/questions, with structural exclusions; qa2/qa3 have 64 each. Separating qa2 support reduces LIFT accuracy by 32.8 percentage points [-45.3, -21.9], but no LIFT context has all constituent answers correct. This result also fails to isolate reasoning from prerequisite recall.\n')
status('Held-out merger comparisons and reliable conditional integration estimates remain incomplete. Coexistence of facts, reasoning across them, online maintenance and forgetting are distinct claims.')
section(5,'Transfer','Reuse the same frozen memory for different question wordings, answer formats, and tasks; assess the pipeline across source domains.')
rows=[]
for m in M:
 x=pick(N['wording_paired_differences'],method=m,condition='P');rows.append([M[m],x['contexts'],x['paired_questions'],ci(x,'context_macro_mean')])
block('Alternate wording of the same fact',
'Use 182 released alternate questions paired with their originals across 61 FictionalQA documents. Pairing requires the authors\' duplicate-fact annotation and the identical released answer; original choices stay fixed. No paraphrases are generated. Each pair reads exactly the same memory.',
tab(['Method','Documents','Question pairs','Alternate minus original MC (pp) [95% CI]'],rows,'lrrr'),
'Average accuracy changes are small for all methods. These intervals do not establish answer-by-answer consistency or robustness to arbitrary paraphrases. The comparison uses only the 182 paired originals, not the full 320-question set.')
rows=[]
for m in M:
 for form in FORM:rows.append([M[m],FORM[form]]+[val(av(m,form,'P',metric)) for metric in ['acc','exact_match','answer_f1']]+[val(av(m,form,'C','exact_match'))])
block('Question-prompt and answer-format transfer',
'Keep all 64 FictionalQA document memories and 320 questions fixed. Cross three fixed question prompts (released, document title, concise answer) with generation and MC scoring. Within each prompt/condition, both use the same input tokens. No prompt is selected using test performance.',
tab(['Method','Prompt','Memory MC','Memory EM','Memory F1','Full-text EM'],rows,'llrrrr'),
'The generation--MC gap persists under all three prompts, so it is not explained solely by the original prompt mismatch. Candidate scoring still supplies possible answers, while EM penalizes different wording. This is a transfer/readout test on the same memories, not additional evidence that the underlying information was stored losslessly.')
block('Source domains and established reasoning/code tasks',
'The same general memory recipes are used across the natural benchmarks in Axis 1. Retain BABILong with 64 contexts/questions per task and RepoQA with 96 code contexts/requests: 16 per language from eight repositories per language. RepoQA requires function reconstruction.',
tab(['BABILong task','GA EM (%)','D2L EM (%)','LIFT EM (%)'],[['qa1','10.9','0.0','42.2'],['qa2','3.1','0.0','3.1'],['qa3','23.4','0.0','17.2']])+'RepoQA scores are zero except GA on Java (6.25\%).\n',
'These are benchmark-specific failures, not proof of a general inability to reason or transfer. BABILong qa2 full-text accuracy is only 4.7\%, so that task has a reader/prompt floor. Cross-domain differences also change length, structure and question difficulty; they are descriptive rather than a controlled domain effect.')
rows=[]
for m in M:
 x=pick(S['sufficiency_counts'],method=m,condition='P');j=pick(B['musique_official_joint'],label=m,prompt='longbench',condition='P',metric='suff');f=pick(B['musique_official_joint'],label=m,prompt='longbench',condition='P',metric='f1')
 rows.append([M[m],str(x.get('answerable_yes',0))+'/64',str(x.get('unanswerable_no',0))+'/64',val(j),val(f)])
block('Extension: recognizing absent information',
'For each of 64 MuSiQue questions, use its released answerable and unanswerable context, giving 128 contexts. A separate yes/no likelihood query asks whether the source contains enough evidence. Joint answer F1 gives credit only when both sufficiency decisions are correct.',
tab(['Method','Answerable: yes','Unanswerable: no','Both correct (%)','Joint F1'],rows,'lrrrr'),
'GA always says yes with its matching memory, so its joint score is zero. D2L and LIFT also poorly distinguish missing evidence. Even full text gets both decisions correct in only 13/64 pairs. This tests a separate sufficiency probe, not spontaneous abstention or calibrated confidence. The earlier 10 QASPER unanswerable questions on eight papers yielded zero strict phrase-abstentions for every method and the full-text control; that small check is not a broad abstention result.')
put('\\paragraph{Separate EntiGraph format control.} Reordering QuALITY choices gives 39.9\\% MC accuracy for Llama base and 55.7\\% for EntiGraph, versus 39.3\\% and 55.7\\% in the original order. This is format robustness on existing knowledge, not transfer to newly encoded documents.\n')
status('The current evidence does not establish broad task transfer, calibrated answerability, or a domain-invariant memory recipe. Identical-memory comparisons are more controlled than comparisons across benchmarks.')
section(6,'Capability preservation','Keep unrelated abilities intact while a useful document memory is active.')
rows=[];delta=[]
for m in M:
 for ds,name in [('gsm8k','GSM8K'),('ifeval','IFEval'),('mmlu_pro','MMLU-Pro')]:
  x=pick(B['preservation_crossed_intervals'],method=m,dataset=ds,contrast='P-B');v=[pick(N['table'],scope='natural_preservation',method=m,setting=ds,condition=c) for c in ['B','P']];assert all(t['contexts']==x['memory_documents'] for t in v)
  rows.append([M[m],name,x['memory_documents'],x['unique_probes']]+[pct(t['context_macro_mean']) for t in v]);delta.append([M[m],name,ci(x)])
block('Unrelated tasks with FictionalQA adapters active',
'Repeat the same 96 GSM8K questions, 96 IFEval prompts and 98 MMLU-Pro questions for each of 64 document adapters. GA/D2L have all 64 adapters scored; LIFT has 48/64 in this frozen snapshot. No source evidence or title is provided. Conditions remain paired. Intervals independently resample document adapters and probe IDs.',
tab(['Method','Task','Documents','Unique probes','No memory','Active'],rows,'llrrrr')+tab(['Method','Task','Active minus base (pp) [95% CI]'],delta,'llr'),
'All methods show substantial declines under these protocols. GSM8K uses official final-answer extraction requiring \\texttt{\\#\\#\\#\\#}; formatting errors can contribute to its decline. IFEval uses strict prompt-level scoring; MMLU-Pro uses a declared five-shot constrained-letter protocol rather than the CoT leaderboard protocol. The effects occur while the adapter is active and do not imply permanent base-model damage. LIFT remains partial. None of these results supports the plan\'s practical no-harm margin of at most a 3-point decline.')
block('Separate EntiGraph preservation comparison',
'Use the same 96/96/98 unique probes once per released Llama checkpoint, not across document adapters.',
tab(['Task','Questions','Llama base correct','EntiGraph correct'],[['GSM8K',96,47,38],['IFEval',96,7,3],['MMLU-Pro',98,35,33]]),
'Scores decrease here too, although the base models\' low instruction-following performance limits sensitivity. This estimates behavior of the released continued-pretraining package, not the isolated effect of its augmentation algorithm.')
status('Complete LIFT coverage and error analyses separating formatting from task-solving failures are needed for a stronger preservation conclusion. The document adapter and probe counts must not be treated as thousands of independent questions.')
section(7,'Retrieval complementarity and efficiency','Provide useful quality at a practical cost, either instead of retrieval or alongside it.')
block('Does memory add value given the same retrieved evidence?',
'Use within-document BM25 retrieval on 64 QASPER papers/188 questions and 64 MultiFieldQA passages/64 questions. Retrieval and retrieval-plus-adapter receive identical retrieved text at a 1,024-token budget. Values are answer F1.',
tab(['Method','QASPER retrieval','QASPER + memory','MultiField retrieval','MultiField + memory'],[['GA','17.1','27.0','31.6','46.7'],['D2L','17.0','0.9','31.0','6.1'],['LIFT','17.0','27.1','31.0','43.7']]),
'GA and LIFT improve over retrieval with the same evidence; D2L degrades it. This supports method-specific complementarity under this retrieval setup. It does not establish that parametric memory generally outperforms strong retrieval, or that the writing cost is justified. Hybrid beating memory alone would not suffice: the relevant comparison here is hybrid versus retrieval.')
put('\\paragraph{Separate EntiGraph retrieval result.} Retrieval searches the 265 encoded QuALITY articles using BM25 or dense retrieval. It helps Llama base but reduces EntiGraph accuracy and increases invalid answers in this setup. Full articles fit for only 2,247 questions: base accuracy is 59.3\\% and EntiGraph 44.7\\%, with 94 and 667 invalid answers. These subset scores cannot be compared directly with all 3,677 no-context questions.\n\\begin{center}\\includegraphics[width=.95\\textwidth]{entigraph.pdf}\\end{center}\n')
rows=[]
for m in ['ga','d2l']:
 for setting,label in [('document','Original'),('length4096','4K'),('length16384','16K'),('length32000','32K'),('length64000','64K'),('length128000','128K')]:
  t=pick(K['cost_components'],method=m,setting=setting,metric='write_inference_seconds');a=pick(K['cost_components'],method=m,setting=setting,metric='serialized_bytes');st=pick(K['cost_components'],method=m,setting=setting,metric='statistics_bytes')
  if t:rows.append([M[m],label,t['contexts'],num(t['mean']),num(a['mean']/2**20,1),num(st['mean']/2**20,1) if st else '--'])
block('Writing time and memory storage',
'Use natural FictionalQA sources from the length sweep. Record native writer inference, serialized adapter bytes and cached statistics separately. These are mean measured components on the available context memories, not total service costs.',
tab(['Method','Source','Contexts','Writer inference (s)','Adapter MiB','Cached stats MiB'],rows,'llrrrr'),
'GA\'s adapter size stays fixed while D2L\'s stored update grows with source length. Longer sources still require more writing work. Equal ranks would not equal storage because the methods adapt different matrices. Shared writer checkpoints and the base model are additional residency costs.')
rows=[]
for setting,label in [('document','Original'),('length4096','4K')]:
 def cost(metric):return pick(K['cost_components'],method='lift',setting=setting,metric=metric)
 t=cost('training_seconds_cached_qa');a=cost('serialized_bytes');rows.append([label,t['contexts'],num(t['mean']),num(cost('load_and_training_seconds').get('mean')),num(cost('teacher_generation_seconds').get('mean')),num(a['mean']/2**20,1)])
block('LIFT and amortization: what the timers do and do not show',
'LIFT has complete cost records for 64 original documents and partial records for 12 4K contexts. Separate training on cached QA, load plus training, teacher source records, and adapter storage.',
tab(['Source','Contexts','Cached-QA training (s)','Load + training (s)','Teacher record (s)','Adapter MiB'],rows)+r'\[\text{total cost}(q)=\text{one-time writing or indexing cost}+q\times\text{mean read cost}.\]',
'The available 4K memories take more cached-QA training time than original documents, but the partial sample is not a paired length comparison. Teacher record times may include cache reuse and concurrent requests; they are not exclusive GPU allocations. These timers overlap and must not be summed. The study has not yet measured a complete comparable cold pipeline, so no reliable break-even query count is available.')
rows=[]
for m in M:
 def rt(metric):return pick(S['read_timers'],method=m,prompt='official',metric=metric)
 rows.append([M[m],320,num(rt('generation_seconds')['mean'],3),num(rt('diagnostic_likelihood_seconds')['mean'],3),num(rt('generated_tokens')['mean'],1)])
block('Read-time components',
'The released prompt is used for matching-memory generation on the same 64 original documents and 320 questions. Generation and extra gold-answer likelihood diagnostics are timed separately.',
tab(['Method','Questions','Generation (s)','Diagnostic likelihood (s)','Generated tokens'],rows),
'These means exclude writing, loading, activation, and retrieval. Output lengths differ, so they are not equal-output throughput comparisons. Native append/replacement also has cheap arithmetic relative to writing a new component; cached update arithmetic alone is not its full cost.')
status('The plan calls for complete cold writing/indexing costs, comparable read workloads, throughput and tail latency, storage accounting, and quality--total-cost curves across query counts. Current component timings do not fulfill that entire desideratum. EntiGraph historical training costs are not measurements made on this cluster.')
put(r'''\clearpage\section*{Scope and result sources}\sloppy
This is a reorganized companion to \path{parametric_memory_analysis_report.pdf}. Each scientific comparison has one main location: retention in Axis 1; edits and writing variability in Axis 2; length/load/position in Axis 3; coexistence, integration and incremental maintenance in Axis 4; read-format/domain transfer and answerability in Axis 5; unrelated-task preservation in Axis 6; retrieval and cost in Axis 7.

The original plan remains unchanged in \texttt{PROJECT\_PLAN.txt}. Deletion/unlearning and temporal versioning were future desiderata, not requirements of its first paper version. Exact fact-count scaling, byte-matched capacity, validated full-document fact edits, and complete end-to-end costs remain scientific gaps. Completed job counts alone do not establish coverage of those questions.

The detailed companion retains all previous tables, full prompt/control comparisons, smaller seed controls, and historical snapshots. This document uses the latest available table for each comparison instead of repeating those snapshots. Benchmark changes and local interventions are stated beside their results. No new experiment was launched or respecified to make this document.

Frozen machine-readable sources: \path{data/update_20261118_1712/} and \path{data/update_20261118_1857/}. The first contains completed released-retention, wording, MuSiQue, maintenance and timing results; the second contains the later complete edits/seeds and partial recall/preservation/cost results. The small legacy QASPER/MultiFieldQA, BABILong, RepoQA and EntiGraph panels are carried over from the existing report. Exact provenance is recorded in the accompanying manifest. Figures retain their original result snapshot.
\end{document}
''')
text='\n'.join(parts);(P/'parametric_memory_desiderata_report.tex').write_text(text)
inputs=[P/'data/results_snapshot.json',D/'natural.json',D/'robust.json',D/'edits.json',D/'boundary_cost.json',OLD/'snapshot.json',P/'main.tex',P.parent/'PROJECT_PLAN.txt',P/'figures/natural_scaling_nov18.pdf',P/'figures/entigraph.pdf']
manifest={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Reorganized companion; prior report unchanged; frozen existing results only','inputs':{str(f.relative_to(P.parent)):hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs},'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'sections':7,'primary_result_snapshot_utc':'2026-11-18T18:57:27Z'}
(P/'desiderata_report_provenance.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Created consolidated source',len(text),'characters')
