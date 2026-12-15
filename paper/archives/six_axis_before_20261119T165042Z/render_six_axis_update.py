"""Question-level tables from a fixed, provenance-tracked snapshot."""
import json,collections,statistics,re
from pathlib import Path
P=Path(__file__).resolve().parent
S=json.loads((P/'six_axis_update_snapshot.json').read_text());D=P/S['directory']
R=[json.loads(x) for x in (D/'scores.jsonl').read_text().splitlines()];META=json.loads((D/'metadata.json').read_text())
DS=['qasper','multifieldqa','fictionalqa'];METHODS=['ga','d2l','lift'];LABEL={'qasper':'QASPER','multifieldqa':'MultiFieldQA','fictionalqa':'FictionalQA','ga':'GA','d2l':'D2L','lift':'LIFT','base':'Reader','gsm8k':'GSM8K','ifeval':'IFEval','mmlu_pro':'MMLU-Pro'}
AUDIT={}
def esc(x):return str(x).replace('&',r'\&').replace('_',r'\_').replace('%',r'\%')
def pct(v):return '--' if not v else f'{100*statistics.mean(v):.1f}'
def metric(r,k):
 if r['resource_status']=='unsupported':return None
 if k=='semantic' and r['resource_status']!='ok':return 0.
 return r.get(k)
def table(headers,rows):
 if not rows:return r'\par No completed paired comparison is available in this snapshot.'+'\n'
 return ('{\\small\\setlength{\\tabcolsep}{4pt}\\begin{longtable}{'+'l'*2+'r'*(len(headers)-2)+'}\\toprule\n'+' & '.join(headers)+r'\\\midrule'+'\n\\endhead\n'+'\n'.join(' & '.join(map(esc,row))+r'\\' for row in rows)+'\n\\bottomrule\\end{longtable}}\n')
def new(s):return '\\par\\textbf{New: November 19 results.} '+s+'\n'
def comment(s):return '\\comment '+s+'\n'
def available(scope,**filters):return [r for r in R if r['scope']==scope and all(r.get(k)==v for k,v in filters.items())]
def paired(rr,conditions,metric_key='answer_f1',key=lambda r:(r['family_id'],r['question_id'])):
 groups=collections.defaultdict(dict)
 for r in rr:
  if r['condition'] in conditions and metric(r,metric_key) is not None:groups[key(r)][r['condition']]=r
 return [g for g in groups.values() if set(conditions)<=g.keys()]
def core_table(conditions,metric_key,variant='generation'):
 out=[]
 for ds in DS:
  for m in METHODS:
   pairs=paired(available('core',dataset=ds,method=m,variant=variant),conditions,metric_key)
   if not pairs:continue
   out.append([LABEL[ds],LABEL[m],len({p[conditions[0]]['family_id'] for p in pairs}),len(pairs),*[pct([metric(p[c],metric_key) for p in pairs]) for c in conditions]])
 return out
def block_retention():
 t=core_table(['B','P','C'],'answer_f1');AUDIT['retention_f1']=t
 return new('All initial QA runs are finished. These are generated-answer F1 scores with the new short-answer prompt. Each row compares exactly the same questions across the three conditions. Failed memory writes count as zero; an over-limit full-text question is omitted from all three cells in its row.')+table(['Benchmark','Method','Docs','Questions','No memory','Memory','Full text'],t)+comment('FictionalQA memories retain useful information. On scientific documents, GA and LIFT improve over the plain reader, while D2L performs poorly in this direct-answer setting. F1 is word overlap, so this table alone does not establish answer correctness. LIFT has failed writes for two source documents (four QASPER questions and one MultiFieldQA question); these remain in the denominator.')
def block_readout():
 out=[]
 for ds in DS:
  for m in METHODS:
   scope='core' if ds=='fictionalqa' else 'derived';rr=available(scope,dataset=ds,method=m,condition='P')
   if scope=='derived':rr=[r for r in rr if r.get('study_task')=='matched_readout' and r.get('version')=='original']
   pairs=collections.defaultdict(dict)
   for r in rr:
    if r['resource_status']!='unsupported':pairs[r['family_id'],r['question_id']][r['variant']]=r
   pairs=[p for p in pairs.values() if 'generation' in p and 'multiple_choice' in p]
   if pairs:out.append([LABEL[ds],LABEL[m],len({p['generation']['family_id'] for p in pairs}),len(pairs),pct([p['generation']['exact_match'] for p in pairs]),pct([p['generation']['answer_f1'] for p in pairs]),pct([p['multiple_choice']['acc'] for p in pairs])])
 semantic=core_table(['B','P','C'],'semantic');AUDIT['readout']=out;AUDIT['semantic']=semantic
 return new('Generation and visible-choice questions are now evaluated on the same documents and questions. The table uses the correct memory. FictionalQA choices are released benchmark data; QASPER/MultiFieldQA choices were generated and automatically screened by us. Their partial sample sizes reflect screening and completed jobs; human review is pending.')+table(['Benchmark','Method','Docs','Questions','Gen. EM','Gen. F1','MC accuracy'],out)+new('Supplementary automatic correctness judgments for the original generated-answer questions are shown below. The judge accepts paraphrases and sentence-form answers. It passed 46/48 calibration cases in each worker, but has not been validated against human ratings. The displayed question count is the matched set with judgments for all three conditions; 11 scoring requests failed and are not silently counted as correct or incorrect.')+table(['Benchmark','Method','Docs','Questions','No memory','Memory','Full text'],semantic)+comment('The automatic judgments give much higher full-text accuracy than strict EM. On FictionalQA, D2L/LIFT generation is closer to MC accuracy than strict EM suggested. GA still has a larger generation/recognition gap. These are provisional judgments, not a replacement for official scores or proof that the gap is purely a memory failure.')
def block_wrong():
 a=core_table(['B','P','W'],'answer_f1');b=core_table(['B','P','W'],'acc','multiple_choice');AUDIT['wrong_f1']=a;AUDIT['wrong_mc']=b
 return new('The new direct-answer experiment is complete. F1 below is paired on identical questions. Each wrong adapter comes from a different document, and FictionalQA wrong documents also describe different events.')+table(['Benchmark','Method','Docs','Questions','No memory','Correct','Wrong'],a)+new('FictionalQA visible-choice accuracy on the same 320 questions:')+table(['Benchmark','Method','Docs','Questions','No memory','Correct','Wrong'],b)+comment('The correct-versus-wrong comparison tests whether the answer depends on the encoded document. A low score in both conditions is not evidence of insensitivity when initial recall is already poor.')
def block_granularity():
 out=[]
 for ds in DS:
  for m in METHODS:
   groups=collections.defaultdict(dict)
   for r in available('derived',dataset=ds,method=m,study_task='granularity',variant='generation',version='original'):
    if r['condition'] in ['P','C'] and metric(r,'answer_f1') is not None:groups[r['pair_id']][r['probe'],r['condition']]=r
   keys=[('coarse','P'),('fine','P'),('coarse','C'),('fine','C')];g=[x for x in groups.values() if all(k in x for k in keys)]
   if g:out.append([LABEL[ds],LABEL[m],len({x[keys[0]]['family_id'] for x in g}),len(g),*[pct([x[k]['answer_f1'] for x in g]) for k in keys]])
 AUDIT['granularity']=out
 return new('Coarse and fine questions refer to the same source statement and use the same original adapter. Each pair contributes two questions. Scores are F1; only complete coarse/fine pairs with both memory and full-text results are compared. Questions are automatically constructed and screened, with human review pending.')+table(['Benchmark','Method','Docs','Pairs','Mem. coarse','Mem. fine','Text coarse','Text fine'],out)+comment('GA shows somewhat lower F1 on fine questions in QASPER and MultiFieldQA, but this is not a consistent pattern across methods. The full-text controls also vary with question type. Reviewing whether pairs genuinely differ in required precision remains necessary, and methods currently have different completed subsets.')
def sensitivity(irrelevant=False):
 out=[]
 for ds in DS:
  for m in METHODS:
   rr=available('derived',dataset=ds,method=m,condition='P',variant='generation');original={r['question_id']:r for r in rr if r.get('version')=='original' and metric(r,'answer_f1') is not None}
   for ver in (['irrelevant'] if irrelevant else ['edit1','edit2','edit3']):
    pairs=[(original[r['paired_question_id']],r) for r in rr if r.get('version')==ver and r.get('paired_question_id') in original and metric(r,'answer_f1') is not None]
    if not pairs:continue
    if irrelevant:out.append([LABEL[ds],LABEL[m],len({a['family_id'] for a,b in pairs}),len(pairs),pct([a['answer_f1'] for a,b in pairs]),pct([b['answer_f1'] for a,b in pairs]),f"{100*statistics.mean(b['answer_f1']-a['answer_f1'] for a,b in pairs):+.1f}"])
    else:
     changed=[(a,b) for a,b in pairs if b.get('changed')];unchanged=[(a,b) for a,b in pairs if not b.get('changed')]
     out.append([LABEL[ds],LABEL[m],ver[-1],len({a['family_id'] for a,b in pairs}),len(changed),pct([a['answer_f1'] for a,b in changed]),pct([b['answer_f1'] for a,b in changed]),len(unchanged),pct([a['answer_f1'] for a,b in unchanged]),f"{100*statistics.mean(b['answer_f1']-a['answer_f1'] for a,b in unchanged):+.1f}" if unchanged else '--'])
 AUDIT['irrelevant' if irrelevant else 'sensitivity']=out
 if irrelevant:return new('Paired generated-answer F1 before and after an automatically screened irrelevant factual edit. The edit is intended to leave every tested answer unchanged. Each row uses the same questions and documents before and after.')+table(['Benchmark','Method','Docs','Questions','Before','After','Change (pp)'],out)+comment('Any difference measures sensitivity to rewriting an intended irrelevant fact. Review of edit validity and comparison with same-text reencoding are still needed before attributing a small change to the edit itself.')
 return new('Only 8 of the 192 documents passed the current three-edit construction and screening: 2 QASPER, 3 MultiFieldQA, and 3 FictionalQA. This is a substantial coverage gap. The table reports paired memory F1 on the completed subset; changed questions use the original reference before editing and the new reference afterward. For unchanged questions, Unch. F1 is the original score and Change is the after-minus-before difference in percentage points. A zero change does not mean zero initial performance. These automatic edits still need human review.')+table(['Benchmark','Method','Edits','Docs','Changed Q','Before','After','Unch. Q','Unch. F1','Change (pp)'],out)+comment('These small edited-document subsets do not support a broad sensitivity claim. Correct-before-and-after accuracy and persistence of the old answer require the pending semantic assessment; strict EM would recreate the scoring problem identified earlier.')
def scaling(position=False):
 out=[]
 for ds in DS:
  for m in METHODS:
   g=collections.defaultdict(dict)
   if not position:
    for r in available('core',dataset=ds,method=m,condition='P',variant='generation'):
     if metric(r,'answer_f1') is not None:g[r['family_id'],r['question']][0]=r
   for r in available('scaling',dataset=ds,method=m,condition='P',variant='generation'):
    if metric(r,'answer_f1') is None:continue
    if position and r['added_distractor_tokens']==4096:g[r['family_id'],r['question']][r['evidence_position']]=r
    if not position and r['evidence_position']==.5:g[r['family_id'],r['question']][r['added_distractor_tokens']]=r
   ks=[0.,.5,1.] if position else [0,4096,12288];pairs=[x for x in g.values() if all(k in x for k in ks)]
   if pairs:out.append([LABEL[ds],LABEL[m],len({x[ks[0]]['family_id'] for x in pairs}),len(pairs),*[pct([x[k]['answer_f1'] for x in pairs]) for k in ks]])
 AUDIT['position' if position else 'scaling']=out
 return new(('The complete source document is placed before, amid, or after the same 4K distractor tokens.' if position else 'The original document is kept intact, with 0, 4K, or 12K added distractor tokens; in the latter two conditions it sits midway through the distractors.')+' Only questions completed in every displayed condition enter a row. Scores are generated-answer F1; all writing uses the method\'s native procedure. These runs are partial.')+table(['Benchmark','Method','Docs','Questions',*(['Beginning','Middle','End'] if position else ['Original','+4K','+12K'])],out)
def factload():
 out=[]
 for ds in DS:
  for m in METHODS:
   g=collections.defaultdict(lambda:collections.defaultdict(list))
   for r in available('factload',dataset=ds,method=m,condition='P',variant='generation'):
    if metric(r,'answer_f1') is not None:g[r['family_id']][r['queried_fact_count']].append(r)
   paired=[x for x in g.values() if all(k in x and len(x[k])==k for k in [1,2,4])]
   if paired:
    vals=[]
    for k in [1,2,4]:vals.append(pct([r['answer_f1'] for x in paired for r in x[k]]))
    out.append([LABEL[ds],LABEL[m],len(paired),*vals])
 AUDIT['factload']=out
 return new('At approximately 16K total tokens, include 1, 2, or 4 evidence passages and ask one automatically constructed question per passage. Each row uses the same completed groups of contexts at all three loads. With N groups there are N, 2N, and 4N question answers. This changes the number of queried facts; it does not count every incidental fact in the passages.')+table(['Benchmark','Method','Context groups','1 fact','2 facts','4 facts'],out)+comment('GA does not show a consistent decrease as more facts are queried in this small range; several D2L rows are already at zero. The question mix changes with load, so changes cannot be attributed solely to capacity. Source-only answerability and question quality remain subject to review.')
def preservation():
 out=[]
 for source_ds in DS[:2]:
  for m in METHODS:
   rr=[r for r in available('preservation',method=m) if r['source_id'].startswith(source_ds+'-')]
   for task in ['gsm8k','ifeval','mmlu_pro']:
    pairs=paired([r for r in rr if r['dataset']==task],['B','P'],'score')
    if pairs:out.append([LABEL[source_ds],LABEL[m]+' / '+LABEL[task],len({p['B']['source_id'] for p in pairs}),len(pairs),pct([p['B']['score'] for p in pairs]),pct([p['P']['score'] for p in pairs]),f"{100*statistics.mean(p['P']['score']-p['B']['score'] for p in pairs):+.1f}"])
 AUDIT['preservation']=out
 return new('The document adapter remains attached while the reader answers unrelated tasks. Each row pairs the same probes with and without the adapter. These are partial runs. The Answers column counts document-by-probe evaluations, not independent questions: the same 290 probes (96 GSM8K, 96 IFEval, 98 MMLU-Pro) are repeated across adapters.')+table(['Memory data','Method / task','Docs','Answers','No memory','Memory','Change (pp)'],out)+comment('The completed subsets for all three methods show large drops on GSM8K with document memory attached, alongside smaller or task-dependent changes elsewhere. These rows cover different document subsets. Shared probes are not independent samples; final uncertainty estimates must account for both documents and questions. GSM8K uses its official final-answer extraction, IFEval uses strict prompt compliance, and MMLU-Pro uses candidate accuracy. Answer formatting may contribute to the GSM8K drop and still needs an output audit.')
def retrieval():
 a=core_table(['R','H'],'answer_f1');b=core_table(['R','H'],'semantic');c=core_table(['R','H'],'acc','multiple_choice');AUDIT['retrieval_f1']=a;AUDIT['retrieval_semantic']=b;AUDIT['retrieval_mc']=c
 return new('Retrieval and hybrid use identical retrieved text and question tokens, with a 1,024-token evidence budget. Generated-answer F1:')+table(['Benchmark','Method','Docs','Questions','Retrieval','Hybrid'],a)+new('Provisional automatic correctness judgments on paired available answers:')+table(['Benchmark','Method','Docs','Questions','Retrieval','Hybrid'],b)+new('FictionalQA visible-choice accuracy:')+table(['Benchmark','Method','Docs','Questions','Retrieval','Hybrid'],c)+comment('The answer depends on the readout and metric. FictionalQA MC benefits from GA/LIFT memory, but automatic generation judgments do not show the same gain. D2L hybrid is particularly weak on QASPER and MultiFieldQA. F1 gains alone should not be interpreted as gains in semantic correctness.')
def cost():
 data=json.loads((D/'cost.json').read_text());g=collections.defaultdict(list)
 for r in data:
  if r.get('prefix_cache') or r.get('batch_size')!=1:continue
  sid=r['source_id'];ds='qasper' if sid.startswith('qasper-') else 'multifieldqa' if sid.startswith('multifieldqa-') else 'fictionalqa'
  g[ds,r['method'],r['condition']].append(r)
 out=[];conditions={'B':'No memory','C':'Full text','R':'Retrieval','P':'Memory','H':'Hybrid'}
 for (ds,m,c),rr in sorted(g.items()):out.append([LABEL[ds],LABEL.get(m,m)+' / '+conditions.get(c,c),len({r['source_id'] for r in rr}),f"{statistics.median(r['median_seconds'] for r in rr):.3f}",f"{statistics.median(r['median_prefill_seconds'] for r in rr):.3f}",f"{statistics.median(r['median_decode_seconds'] for r in rr):.3f}"])
 AUDIT['cost']=out
 return new('Partial serving measurements on A100 80GB GPUs: one fixed question per document, five warmups, 30 repeats, batch size one, and 64 forced output steps. Values are medians across document-level medians, in seconds. Prefix caching is off in this table. Document counts differ, so this is not yet a matched performance ranking.')+table(['Benchmark','Method / condition','Docs','Total s','Prefill s','Decode s'],out)+comment('These are GPU serving components. They exclude writing, teacher generation, training, retrieval/index construction, adapter activation, and model loading. Equal output length makes the timing workload comparable, but it is not a natural-response latency estimate. End-to-end amortization remains incomplete.')
def blocks():
 b={
 'Does parametric memory retain the information it was meant to encode?':block_retention(),
 'Can it encode useful information at different levels of granularity?':block_granularity(),
 'Can the model produce the answer or only recognize it among choices?':block_readout(),
 'How much better is the correct adapter than a wrong adapter?':block_wrong(),
 'If a fact changes, does the answer change appropriately, while unchanged facts remain correct?':sensitivity(),
 'Does changing irrelevant text leave answers stable?':sensitivity(True),
 'How does performance change with more irrelevant text?':scaling()+comment('GA changes modestly with added distractors on QASPER and MultiFieldQA. D2L is near zero in several longer-context conditions, so those rows give limited evidence about gradual capacity loss. LIFT scaling is still waiting on new adapters. These partial subsets do not establish a reliable scaling law.'),
 'How does performance change with more facts to remember and different evidence positions?':scaling(True)+factload(),
 'Which composition rule works best as distractor memories increase?':new('No result from the new native/sum/mean/concat/TIES comparison is available yet. Independent memories are still being written; completed combined-source reads are not a substitute for this experiment.'),
 'Can the model answer questions requiring facts from different LoRAs?':new('No completed cross-LoRA MuSiQue comparison is available yet. The evidence-writing jobs are in progress.'),
 'Does attaching a document adapter degrade other capabilities?':preservation(),
 'Does parametric memory improve over retrieval with identical evidence?':retrieval(),
 'How do quality, writing cost, storage, and repeated-query cost compare?':cost()}
 (D/'report_tables.json').write_text(json.dumps(AUDIT,indent=2))
 return b
