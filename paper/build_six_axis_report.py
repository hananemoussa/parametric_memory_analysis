"""Question-first report for the user's revised six-axis scope; no transfer analysis."""
import json,re,hashlib,datetime
from pathlib import Path
P=Path(__file__).resolve().parent
old=P/('six_axis_inputs.tex' if (P/'six_axis_inputs.tex').exists() else 'parametric_memory_desiderata_report.tex')
snapshot=json.loads((P/'six_axis_latest_snapshot.json').read_text()) if (P/'six_axis_latest_snapshot.json').exists() else None
text=old.read_text()
blocks={}
for m in re.finditer(r'\\subsection\{([^}]+)\}',text):
    end=re.search(r'\\(?:subsection|section|paragraph)\{|\\newpage|\\end\{document\}',text[m.end():])
    blocks[m[1]]=text[m.end():m.end()+end.start()] if end else text[m.end():]
def oldblock(name):
    s=blocks[name]
    s=re.sub(r'\\Needspace\{[^}]+\}\s*$','',s)
    return s
parts=[text[:text.index('\\hypersetup')],r'''\hypersetup{pdftitle={Parametric memory: six axes and requested experiments}}
\begin{document}
{\LARGE\bfseries Parametric memory: six evaluation axes}\par
\textbf{Requested experiments and available results — November 18, 2026.}

The main benchmarks are QASPER (64 papers, 188 questions), MultiFieldQA
(64 contexts, 64 questions), and FictionalQA (64 documents, 320 questions).
MuSiQue is used for composition. Transfer analysis is excluded.
GA and D2L use released writers; LIFT uses the official source-derived QA and
five-epoch training recipe, with our documented Mistral port. All three read
with Mistral-7B-Instruct-v0.2. No evaluation answers or questions enter writing.

\textbf{Conditions.} No memory: the original reader. Memory: the correct
adapter, without source text in the prompt. Wrong: an adapter from another
document. Full text: the original reader given the document. Retrieval:
retrieved text only. Hybrid: the adapter plus exactly the same retrieved text.

\textbf{Reading the results.} Scores are percentages; F1 is token overlap on
a 0--100 scale. MC selects the answer with greatest candidate log likelihood.
Strict EM requires the whole normalized generated answer to match a reference.
It often rejects correct sentence-form answers in these runs and must not be
read as semantic accuracy. Missing results are labelled explicitly, never zero.
Existing tables retain their actual sample sizes. Newly completed results are
included in the refreshed snapshot; the accompanying provenance records each input.
\textbf{New: submitted} identifies newly queued comparisons, not available results.
Automatically constructed questions and edits are provisional until reviewed.
''']
def axis(title):parts.append(('' if title=='Information retention' else '\\clearpage\n')+'\\section{'+title+'}\n')
def question(title):parts.append('\\Needspace{14\\baselineskip}\n\\subsection{'+title+'}\n')
def missing(s):parts.append('\\par\\textbf{Missing results.} '+s+'\n')
def launched(s):parts.append('\\par\\textbf{New: submitted.} '+s+'\n')
axis('Information retention')
question('Does parametric memory retain the information it was meant to encode?')
s=oldblock('Natural generated-answer QA and short biographies')
s=s[:s.index('\\textbf{BioCite:')]
s=s[s.index('\\result'):]
parts.append('\\setup Encode each benchmark document and answer its associated questions using the frozen adapter. The following QASPER and MultiFieldQA scores use benchmark F1.\n'+s)
parts.append('\\comment These results show document-QA performance, but F1 can also penalize verbosity. Full-text and adapter conditions must be compared on the same available questions.\n')
f=oldblock('FictionalQA: recognition and generation side by side')
parts.append(f[:f.index('\\comment')])
parts.append('\\comment FictionalQA adapters improve recognition over no memory. Its generation scores need the scoring correction described below.\n')
question('Can it encode useful information at different levels of granularity?')
parts.append('\\setup Ask coarse and fine-grained questions about the same information in the same documents, without rewriting their memories. Added questions are a declared local extension of the released benchmarks.\n\\result No controlled natural-language coarse/fine comparison is available yet.\n')
missing('Reviewed, source-supported question pairs and their paired results on all three benchmarks. Benchmark answer-type categories do not substitute for this comparison.')
launched('Two coarse/fine question pairs per document are proposed from the existing text, screened in a separate model pass, and evaluated with the original adapters. Rejected or unsupported annotations are reported separately; no selection uses adapter performance.')
question('Can the model produce the answer or only recognize it among choices?')
parts.append('\\setup Reuse the same documents, adapters, questions, and prompt prefix for generation and candidate scoring. FictionalQA has released choices; choices added to the other benchmarks must be identified as our additions.\n')
s=oldblock('Question-prompt and answer-format transfer')
s=s[s.index('\\result'):s.index('\\comment')]
parts.append(s)
parts.append('\\comment These FictionalQA runs are complete, but strict EM understates some correct generated answers. In a saved-output audit, full-text BioCite had 0.4\\% strict EM although the gold appeared in 92.7\\% of outputs; FictionalQA had 2.8\\% and 60.3\\%, respectively. Answer containment is diagnostic, not correctness. We retain original scores and require validated extraction and semantic review before interpreting this gap as a recall deficit.\n')
missing('Corrected generation assessment, source-support checks, and matched generation/MC evaluations on QASPER and MultiFieldQA. New scores will remain provisional until adjudication is validated.')
launched('The new direct-answer prompt requests a short answer. MC displays the choices and scores their answer text. FictionalQA uses released choices; QASPER/MultiFieldQA choices are locally constructed and screened. Gold-blind extraction and method-blind semantic grading are separate supplementary assessments, with calibration and review requirements.')
question('How much better is the correct adapter than a wrong adapter?')
parts.append(oldblock('Does the answer depend on the right source?'))
parts.append('\\par A manifest audit checked all 64 assignments per benchmark: wrong contexts have different source identities and different text. FictionalQA additionally uses different underlying events.\n')
legacy=json.loads((P/'data/results_snapshot.json').read_text())
parts.append('\\begin{center}\\begin{tabular}{llrrr}\\toprule Benchmark & Method & No memory F1 & Correct F1 & Wrong F1\\\\\\midrule\n')
for ds,label in [('qasper','QASPER'),('multifieldqa','MultiFieldQA')]:
 for method in ['ga','d2l','lift']:
  vals=[]
  for c in ['B','P','W']:
   rows=[r for r in legacy['table'] if all(r.get(k)==v for k,v in dict(scope='primary',method=method,dataset=ds,condition=c,answer_type='natural',probe_variant='generation',retrieval_budget=None).items())]
   vals.append(f"{100*rows[0]['mean_over_families']:.1f}" if rows else '--')
  parts.append(' & '.join([label,method.upper(),*vals])+r'\\'+'\n')
parts.append('\\bottomrule\\end{tabular}\\end{center}\n')
axis('Memory sensitivity')
question('If a fact changes, does the answer change appropriately, while unchanged facts remain correct?')
parts.append('\\setup On the agreed benchmark documents, change 1, 2, or 3 answer-relevant facts, rewrite the adapter, and ask changed- and unchanged-fact questions. Check all mentions for consistency. Report original accuracy, joint before/after success, old-answer persistence, and unaffected-question accuracy.\n\\result Missing for the agreed benchmark mix. Earlier BioCite edits are supplementary and do not fill this cell.\n')
missing('Validated edits and paired results on QASPER, MultiFieldQA, and FictionalQA. Previously rejected automatic FictionalQA edits will not be reused.')
launched('Propose three independent factual replacements per original document, including an edit affecting an existing benchmark question. Screen every actual 1/2/3-edit document for support and contradictions before writing its adapter. Keep unchanged questions and explicit structural exclusions.')
question('Does changing irrelevant text leave answers stable?')
s=oldblock('Irrelevant-text changes and writing randomness')
s=s[:s.index('\\begin{center}',s.index('\\end{center}')+1)] if s.count('\\begin{center}')>1 else s
# Keep the first table only, omitting the old seed experiment.
e=s.find('\\end{longtable}}')
if e>=0:s=s[:e+len('\\end{longtable}}')]+'\n'
parts.append(s.replace(' Separately, train on all 64 original FictionalQA documents with seeds 42/43/44, reusing fixed teacher QA and varying training/data randomness.',''))
missing('Answer-irrelevant changes within the original documents across the agreed mix, with an identical-text control. Surrounding-book-text changes answer only part of this question.')
launched('A separately screened irrelevant factual edit per document, with all tested answers kept fixed. Original-text reads provide the unchanged baseline; fresh same-text cost writes also provide reencoding observations.')
axis('Capacity and context scaling')
question('How does performance change with more irrelevant text?')
parts.append(re.sub(r'\\begin\{center\}\\includegraphics.*?\\end\{center\}','',oldblock('More irrelevant text around the same document'),flags=re.S))
missing('Matched QASPER and MultiFieldQA sweeps, plus incomplete LIFT conditions. All comparisons here use native writing/composition, not alternative merger rules.')
launched('Keep each original document whole and add 4K or 12K tokens of approved PG-19 text. Reuse the original benchmark questions and each method\'s native writing procedure. The superseded longer LIFT continuation was cancelled to prioritize the common benchmark matrix.')
question('How does performance change with more facts to remember and different evidence positions?')
parts.append(oldblock('Evidence position and document load'))
missing('A fact-load comparison that queries the added facts and separates their number from total text length; position comparisons on QASPER and MultiFieldQA. Document count alone is not exact fact count.')
launched('Place the intact document before, amid, or after the same 4K distractor text. Separately, pack 1/2/4 source-supported evidence passages at approximately 16K total tokens and ask a reviewed question about every passage. This varies the number of queried facts; incidental unqueried facts may remain in the passages.')
axis('Compositionality')
question('Which composition rule works best as distractor memories increase?')
parts.append(oldblock('Writing concatenated sources versus merging adapters'))
if snapshot:
 C=json.loads((P/snapshot['directory']/'composition.json').read_text())
 rows=[r for r in C['table'] if r['metric']=='accuracy' and isinstance(r['config'],dict) and r['config']['blocks']==4 and r['config']['rank']==128 and r['config']['rule'] in ['sum','mean','ties']]
 if rows:
  parts.append('\\par\\textbf{New: partial results from the earlier merger grid.} These use the earlier candidate-scoring prompt and four FictionalQA memories. Hyperparameters were selected on development documents. The remainder of that grid was cancelled; the new common-benchmark runs below replace it. These small completed subsets do not establish a reliable ranking.\n\\begin{center}\\begin{tabular}{llrrrrr}\\toprule Method & Rule & Documents & Questions & Strength & Density & MC (\\%)\\\\\\midrule\n')
  for r in rows:
   c=r['config'];parts.append(' & '.join([r['method'].upper(),c['rule'],str(r['contexts']),str(r['observations']),str(c['strength']),str(c['density']) if c['density'] is not None else '--',f"{100*r['mean']:.1f}"])+r'\\'+'\n')
  parts.append('\\bottomrule\\end{tabular}\\end{center}\n')
missing('Complete native, sum, mean, concat, and official TIES comparisons across the agreed mix. Exact factor concatenation and summation can be algebraically equivalent; storage/rank and strength must be reported.')
launched('One target plus 0/1/3 other document memories. GA/D2L use their native fixed-block accumulation; alternatives include exact sum/concat and mean, plus rank-128 sum/mean/TIES for matched-rank comparison. TIES uses the authors\' implementation at fixed density 0.2. LIFT joint-source training is a separate reference; no native post-hoc LIFT merger is invented.')
question('Can the model answer questions requiring facts from different LoRAs?')
parts.append('\\setup Write required MuSiQue evidence pieces independently; evaluate individual-fact recall and joint answers after composition. Compare with each individual memory and with native writing of the combined source.\n\\result No completed cross-LoRA MuSiQue result is available. The older combined-source MuSiQue experiment does not answer this question.\n')
missing('Independent-piece writing, verified evidence separation, and native, sum, mean, concat, and TIES joint-answer results.')
launched('Use the same 64 released MuSiQue questions, with required supporting paragraphs written separately. Evaluate the main and constituent questions with individual memories, composed memories, and native writing of the combined evidence. Required pieces follow the released support/decomposition annotations.')
axis('Capability preservation')
question('Does attaching a document adapter degrade other capabilities?')
parts.append(oldblock('Unrelated tasks with FictionalQA adapters active'))
missing('The same unrelated probes with QASPER and MultiFieldQA adapters. Keep the document adapter active and compare identical probe questions with the plain reader.')
launched('All 64 QASPER and 64 MultiFieldQA adapters are assigned the same existing 290 preservation probes. The completed FictionalQA comparison above is retained.')
axis('Retrieval complementarity and efficiency')
question('Does parametric memory improve over retrieval with identical evidence?')
s=oldblock('Does memory add value given the same retrieved evidence?')
# Keep Panel A text/table, excluding the separate fixed EntiGraph corpus panel.
s=re.split(r'\\paragraph\{Separate|\\begin\{center\}\\includegraphics',s)[0]
parts.append(s)
missing('FictionalQA retrieval/hybrid results and a common prompt/scoring protocol across the agreed mix.')
launched('All three benchmarks use the same no-memory, memory, full-text, retrieval, and hybrid conditions. Retrieval uses pinned rank\_bm25 within the document and a 1,024-token evidence budget. Retrieval and hybrid prompts contain identical retrieved text.')
question('How do quality, writing cost, storage, and repeated-query cost compare?')
for name in ['Writing time and memory storage','LIFT and amortization: what the timers do and do not show','Read-time components']:
 s=oldblock(name)
 s=re.sub(r'\\clearpage\s*$','',s.split('\\section*')[0])
 parts.append(s)
missing('Comparable complete writing and serving costs, including LIFT teacher generation/training and retrieval indexing. Existing component timers do not establish end-to-end break-even query counts.')
launched('Fresh native writes of all 192 original documents, including new full-recipe LIFT teacher/training runs; index construction and retrieval timers; and equal-output serving measurements on one fixed question per document, with five warmups and 30 repeats. Storage, model loading, and adapter activation are recorded separately. Quality and amortized-cost conclusions await these measurements.')
ledger=P.parent/'reports/six_axis/pipeline.json'
if ledger.exists():
 d=json.loads(ledger.read_text())
 parts.append('\\par\\textit{Launch record: '+str(len(d.get('jobs',{})))+' submitted job groups on preemptible partitions. Preparation and validation dependencies are explicit. Full job IDs and exclusions are recorded in the project\'s six-axis pipeline ledger.}\n')
parts.append('\\end{document}\n')
# Update each question in place; retain earlier numerical tables beneath the new result.
from render_six_axis_update import blocks as update_blocks, S as update_snapshot
from zoneinfo import ZoneInfo
local_snapshot=datetime.datetime.strptime(update_snapshot['created_utc'], '%Y%m%dT%H%M%SZ').replace(tzinfo=datetime.timezone.utc).astimezone(ZoneInfo('America/New_York')).strftime('%B %d, %Y, %H:%M EST')
updates=update_blocks()
pending={
 'Can it encode useful information at different levels of granularity?':'Human validation of the automatically constructed coarse/fine pairs; original-adapter evaluations are complete.',
 'Can the model produce the answer or only recognize it among choices?':'Human validation of the added choices and supplementary answer judgments; the matched original-adapter comparisons are complete.',
 'If a fact changes, does the answer change appropriately, while unchanged facts remain correct?':'Broader valid edit coverage, remaining method results, and semantic before/after correctness and old-answer persistence.',
 'Does changing irrelevant text leave answers stable?':'LIFT edited-context and same-text reencoding results, plus human review of the edits; GA/D2L controls are complete.',
 'How does performance change with more irrelevant text?':'The new LIFT adapters and evaluations; GA and D2L sweeps are complete.',
 'How does performance change with more facts to remember and different evidence positions?':'LIFT results and human review of the constructed questions; GA and D2L runs are complete.',
 'Which composition rule works best as distractor memories increase?':'The new complete merger comparison; earlier small-grid results below remain supplementary.',
 'Can the model answer questions requiring facts from different LoRAs?':'The remaining MuSiQue examples and D2L/LIFT composition comparisons; the first GA examples and controls are shown above.',
 'Does attaching a document adapter degrade other capabilities?':'The remaining QASPER/MultiFieldQA document adapters and final paired uncertainty estimates.',
 'Does parametric memory improve over retrieval with identical evidence?':'Human validation of the automatic generation judgments; the initial lexical and FictionalQA MC comparisons are complete.',
 'How do quality, writing cost, storage, and repeated-query cost compare?':'Full writing and LIFT teacher/training costs, and end-to-end break-even query counts; serving measurements are complete for available adapters.'}
for title,note in pending.items():updates[title]+='\\par\\textbf{Still missing.} '+note+'\n'

assembled=''.join(parts)
assembled=assembled.replace('November 18, 2026.', 'November 19, 2026.')
assembled=assembled.replace('\\textbf{New: submitted} identifies newly queued comparisons, not available results.', '\\textbf{New} labels the added results; \\textbf{Still missing} identifies unfinished comparisons.')
assembled=assembled.replace('Automatically constructed questions and edits are provisional until reviewed.', 'Automatically constructed questions and edits are provisional until reviewed. New tables use a fixed snapshot from '+local_snapshot+', average over questions, and retain failed writes as zero. Partial comparisons use only the same completed questions in every displayed condition; unavailable context lengths are excluded explicitly. No new confidence intervals or significance claims are reported.')
headings=list(re.finditer(r'\\subsection\{([^}]+)\}',assembled))
for hit in reversed(headings):
 title=hit[1]
 if title not in updates:continue
 start=hit.end();rest=assembled[start:]
 boundary=re.search(r'\\(?:subsection|section)\{|\\end\{document\}',rest)
 end=start+boundary.start() if boundary else len(assembled)
 oldbody=assembled[start:end]
 # Obsolete pending statements are superseded by the current result/status.
 oldbody=re.sub(r'\\par\\textbf\{(?:Missing results\.|New: submitted\.)\}[^\n]*\n','',oldbody)
 trailing=''
 if '\\clearpage' in oldbody[-50:]:oldbody=oldbody.rsplit('\\clearpage',1)[0];trailing='\\clearpage\n'
 if '\\begin{tabular}' in oldbody or '\\begin{longtable}' in oldbody:
  oldbody='\\Needspace{12\\baselineskip}\n\\par\\textbf{Earlier results (November 18; previous protocols).} These tables are retained for reference and are not pooled with the new results.\n'+oldbody
 else:oldbody=''
 assembled=assembled[:start]+'\n'+updates[title]+oldbody+trailing+assembled[end:]
dest=P/'parametric_memory_six_axis_report.tex';dest.write_text(assembled)

(P/'six_axis_report_provenance.json').write_text(json.dumps({'built_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'User-approved QASPER/MultiFieldQA/FictionalQA; MuSiQue composition only; no transfer analysis','sources':{str(p.relative_to(P.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [old,P/'data/results_snapshot.json',Path(__file__)]},'result_snapshot':snapshot['created_utc'] if snapshot else '2026-11-18 18:57–18:58 UTC','snapshot_manifest':snapshot,'new_result_snapshot':update_snapshot,'new_result_builder_sha256':hashlib.sha256((P/'render_six_axis_update.py').read_bytes()).hexdigest(),'pipeline_sha256':hashlib.sha256(ledger.read_bytes()).hexdigest() if ledger.exists() else None},indent=2)+'\n')
print(dest)
