"""Question-level tables from a fixed, provenance-tracked snapshot."""
import json,collections,statistics,re
from pathlib import Path
P=Path(__file__).resolve().parent
S=json.loads((P/'six_axis_update_snapshot.json').read_text());D=P/S['directory']
R=[json.loads(x) for x in (D/'scores.jsonl').read_text().splitlines()];META=json.loads((D/'metadata.json').read_text())
DS=['qasper','multifieldqa','fictionalqa'];METHODS=['ga','d2l','lift'];LABEL={'qasper':'QASPER','multifieldqa':'MultiFieldQA','fictionalqa':'FictionalQA','ga':'GA','d2l':'D2L','lift':'LIFT','base':'Reader','gsm8k':'GSM8K','ifeval':'IFEval','mmlu_pro':'MMLU-Pro'}
AUDIT={}
INDEX=collections.defaultdict(list)
for r in R:
 for method in [None,r['method']]:
  for dataset in [None,r['dataset']]:INDEX[r['scope'],method,dataset].append(r)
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
def available(scope,**filters):return [r for r in INDEX[scope,filters.get('method'),filters.get('dataset')] if all(r.get(k)==v for k,v in filters.items())]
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
 return new('Generation and visible-choice questions are now evaluated on the same documents and questions. The table uses the correct memory. FictionalQA choices are released benchmark data; QASPER/MultiFieldQA choices were generated and automatically screened by us. Their sample sizes reflect automatic screening; these original-adapter readout runs are complete, and human review is pending.')+table(['Benchmark','Method','Docs','Questions','Gen. EM','Gen. F1','MC accuracy'],out)+new('Supplementary automatic correctness judgments for the original generated-answer questions are shown below. The judge accepts paraphrases and sentence-form answers. It passed 46/48 calibration cases in each worker, but has not been validated against human ratings. The displayed question count is the matched set with judgments for all three conditions; 11 scoring requests failed and are not silently counted as correct or incorrect.')+table(['Benchmark','Method','Docs','Questions','No memory','Memory','Full text'],semantic)+comment('The automatic judgments give much higher full-text accuracy than strict EM. On FictionalQA, D2L/LIFT generation is closer to MC accuracy than strict EM suggested. GA still has a larger generation/recognition gap. These are provisional judgments, not a replacement for official scores or proof that the gap is purely a memory failure.')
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
 return new('Coarse and fine questions refer to the same source statement and use the same original adapter. Each pair contributes two questions. Scores are F1; only complete coarse/fine pairs with both memory and full-text results are compared. Questions are automatically constructed and screened, with human review pending.')+table(['Benchmark','Method','Docs','Pairs','Mem. coarse','Mem. fine','Text coarse','Text fine'],out)+comment('GA shows somewhat lower F1 on fine questions in QASPER and MultiFieldQA, but this is not a consistent pattern across methods. The full-text controls also vary with question type. Reviewing whether pairs genuinely differ in required precision remains necessary, and all original-adapter question runs are now complete.')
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
 if irrelevant:return new('Paired generated-answer F1 before and after an automatically screened irrelevant factual edit. The edit is intended to leave every tested answer unchanged. Each row uses the same questions and documents before and after.')+table(['Benchmark','Method','Docs','Questions','Before','After','Change (pp)'],out)+comment('Any difference measures sensitivity to rewriting an intended irrelevant fact. The completed same-text control below has unchanged aggregate F1. Human review of edit validity remains necessary before attributing small changes to irrelevant content.')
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
 return new(('The complete source document is placed before, amid, or after the same 4K distractor tokens.' if position else 'The original document is kept intact, with 0, 4K, or 12K added distractor tokens; in the latter two conditions it sits midway through the distractors.')+' Only questions completed in every displayed condition enter a row. Scores are generated-answer F1; all writing uses the method\'s native procedure. GA and D2L are complete; LIFT results are pending.')+table(['Benchmark','Method','Docs','Questions',*(['Beginning','Middle','End'] if position else ['Original','+4K','+12K'])],out)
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
 # Match all displayed conditions and methods to a common set of source documents.
 required=[('base','B'),('base','C'),('base','R'),('ga','P'),('ga','H'),('d2l','P'),('d2l','H'),('lift','P'),('lift','H')]
 common={ds:set.intersection(*[{r['source_id'] for r in g[ds,m,c]} for m,c in required]) for ds in DS}
 for (ds,m,c) in g:g[ds,m,c]=[r for r in g[ds,m,c] if r['source_id'] in common[ds]]
 AUDIT['cost_common_sources']={ds:sorted(v) for ds,v in common.items()}
 out=[];conditions={'B':'No memory','C':'Full text','R':'Retrieval','P':'Memory','H':'Hybrid'}
 for (ds,m,c),rr in sorted(g.items()):out.append([LABEL[ds],LABEL.get(m,m)+' / '+conditions.get(c,c),len({r['source_id'] for r in rr}),f"{statistics.median(r['median_seconds'] for r in rr):.3f}",f"{statistics.median(r['median_prefill_seconds'] for r in rr):.3f}",f"{statistics.median(r['median_decode_seconds'] for r in rr):.3f}"])
 AUDIT['cost']=out
 return new('All serving jobs have finished: 766 successful method/document runs and two unavailable LIFT adapters. Paired measurements on A100 80GB GPUs: one fixed question per document, five warmups, 30 repeats, batch size one, and 64 forced output steps. Values are medians across document-level medians, in seconds. Prefix caching is off in this table. Within each benchmark, every method and condition uses the same documents with all measurements available. The intersection excludes the two unavailable LIFT adapters and a full-text input exceeding the context limit.')+table(['Benchmark','Method / condition','Docs','Total s','Prefill s','Decode s'],out)+comment('GA memory reads are faster than full-text reads on QASPER and MultiFieldQA in this fixed-output workload, while LIFT memory reads are slower. Short FictionalQA full-text reads are already cheap. These are GPU serving components. They exclude writing, teacher generation, training, retrieval/index construction, adapter activation, and model loading. Equal output length makes the timing workload comparable, but it is not a natural-response latency estimate. End-to-end amortization remains incomplete.')
def composition_tables():
 rules=['native_fixed_blocks','sum_concat','mean','sum_rank128','mean_rank128','ties_rank128']
 names={'native_fixed_blocks':'Native','sum_concat':'Sum / concat','mean':'Mean','sum_rank128':'Sum, rank 128','mean_rank128':'Mean, rank 128','ties_rank128':'TIES, rank 128'}
 output=[];control=[];mc=[];audit_keys=[]
 for ds in DS:
  for m in METHODS:
   for variant,key in [('generation','answer_f1'),('multiple_choice','acc')]:
    g=collections.defaultdict(dict)
    for r in available('composition',dataset=ds,method=m,kind='distractors',variant=variant):
     if r['resource_status']=='ok':g[r['group'],r['question_id']][r['rule'],r['blocks']]=r
    needed=[(rule,n) for rule in rules for n in [1,2,4]]+[('singleton',1)]
    pairs=[v for v in g.values() if all(k in v and metric(v[k],key) is not None for k in needed)]
    if not pairs:continue
    docs=len({v[needed[0]]['family_id'] for v in pairs})
    audit_keys.append(dict(dataset=ds,method=m,variant=variant,questions=[v[needed[0]]['question_id'] for v in pairs]))
    if variant=='generation':control.append([LABEL[ds],LABEL[m],docs,len(pairs),pct([v['native_fixed_blocks',1][key] for v in pairs]),pct([v['singleton',1][key] for v in pairs])])
    for rule in rules:
     row=[LABEL[ds],LABEL[m]+' / '+names[rule],docs,len(pairs),*[pct([v[rule,n][key] for v in pairs]) for n in [1,2,4]]]
     (output if variant=='generation' else mc).append(row)
 AUDIT['composition_generation']=output;AUDIT['composition_mc']=mc;AUDIT['composition_singleton']=control;AUDIT['composition_paired_questions']=audit_keys
 body=new('Write one target document and up to three unrelated documents independently, then combine their memories. The target questions stay fixed. Within each benchmark/method, every row uses the same completed questions for every rule and all three memory counts. Native uses the official GA statistics accumulation or D2L factor concatenation. Sum/concat and mean are uncompressed; the other three alternatives use rank 128. TIES calls the authors\' implementation at density 0.2. All strengths are fixed at 1. The first table reports generated-answer F1. These are partial comparisons.')
 body+=table(['Benchmark','Method / rule','Docs','Questions','1 memory','2 memories','4 memories'],output)
 if mc:body+=new('FictionalQA multiple-choice accuracy, paired across the same rules and memory counts:')+table(['Benchmark','Method / rule','Docs','Questions','1 memory','2 memories','4 memories'],mc)
 body+='\\Needspace{12\\baselineskip}\n'+new('Implementation control: generated-answer F1 using a single native memory versus the same effective update exported to PEFT, on the same questions as the table above. This checks whether changing the execution path changes performance even before merging.')+table(['Benchmark','Method','Docs','Questions','Native single','PEFT single'],control)
 body+=comment('On these completed subsets, unnormalized sum gives zero generated-answer F1 with two or four memories, whereas native composition, mean, and TIES retain some GA performance. Sum does not normalize for the number of memories; its larger update scale is a possible explanation that needs testing. Rankings are preliminary because the subsets are small. Native-versus-PEFT differences in the one-memory control must be considered before attributing differences entirely to a composition rule. The rank-128 rows support a like-rank comparison; uncompressed and native rows can have different ranks. The earlier GA generation-call failures were repaired and rerun; their failed outputs are excluded from these tables.')
 return body

def musique_composition():
 rules=['singleton','native_fixed_blocks','sum_concat','mean','sum_rank128','mean_rank128','ties_rank128']
 labels={'singleton':'First piece, PEFT','native_fixed_blocks':'Native composition','sum_concat':'Sum / concat','mean':'Mean','sum_rank128':'Sum, rank 128','mean_rank128':'Mean, rank 128','ties_rank128':'TIES, rank 128'}
 out=[];members=[]
 for m in METHODS:
  byq=collections.defaultdict(dict)
  for r in available('composition',dataset='musique',method=m,variant='generation'):
   if r['resource_status']=='ok':byq[r['group'],r['question_id']][r['rule']]=r
  complete={k:v for k,v in byq.items() if all(rule in v for rule in rules)}
  main=[v for v in complete.values() if v[rules[0]]['probe']=='main'];groups={v[rules[0]]['group'] for v in main}
  if not main:continue
  atomic=[v for v in complete.values() if v[rules[0]]['probe']=='atomic' and v[rules[0]]['group'] in groups]
  member_ids={v[rules[0]]['family_id'] for v in main};members.extend(member_ids)
  for rule in rules:out.append([LABEL[m],labels[rule],len(groups),len(main),pct([v[rule]['answer_f1'] for v in main]),len(atomic),pct([v[rule]['answer_f1'] for v in atomic])])
  controls=available('pieces',dataset='musique',method=m,variant='generation')
  for kind,condition in [('Full supporting text','C'),('Jointly written memory','P'),('Best single-piece memory','P')]:
   mainvals=[];atomicvals=[]
   for probe,questions,values in [('main',main,mainvals),('atomic',atomic,atomicvals)]:
    for v in questions:
     q=v[rules[0]];rr=[r for r in controls if r['family_id']==q['family_id'] and r['question']==q['question'] and r['probe']==probe and r['condition']==condition and metric(r,'answer_f1') is not None and (('--piece' in r['source_id']) if kind=='Best single-piece memory' else r['source_id'].endswith('--combined'))]
     assert rr,(m,kind,q['question_id'])
     values.append(max(r['answer_f1'] for r in rr) if kind=='Best single-piece memory' else rr[0]['answer_f1'])
   out.append([LABEL[m],kind,len(groups),len(mainvals),pct(mainvals),len(atomicvals),pct(atomicvals)])
 AUDIT['musique_composition']=out;AUDIT['musique_matched_documents']=sorted(set(members))
 return new('MuSiQue supporting paragraphs are written independently. The table compares the final multi-hop question with the constituent questions on exactly the same completed examples and all merger rules. Constituent questions resolve references using the released earlier-hop answers, so they are an easier diagnostic, not an end-to-end reasoning chain. Scores are generated-answer F1. Only '+str(len(set(members)))+' of the 64 selected examples currently have a complete paired comparison.')+table(['Method','Memory / evidence','Examples','Main Q','Main F1','Fact Q','Fact F1'],out)+comment('All displayed compositions score 25.0 F1 on the two main questions, the same as the first-piece control, despite much higher constituent-question scores. These two examples do not establish a benefit from cross-memory reasoning. The best single-piece score chooses the piece with highest score using the reference answer and is an oracle diagnostic: if it already answers a question, that case does not establish that composition was necessary. Jointly written memory and full supporting text are separate controls.')

def same_text_control():
 out=[]
 for ds in DS:
  for m in METHODS:
   baseline={(r['family_id'],r['question']):r for r in available('core',dataset=ds,method=m,condition='P',variant='generation') if metric(r,'answer_f1') is not None}
   pairs=[(baseline[r['family_id'],r['question']],r) for r in available('coldwrite',dataset=ds,method=m,condition='P',variant='generation') if (r['family_id'],r['question']) in baseline and metric(r,'answer_f1') is not None]
   if pairs:out.append([LABEL[ds],LABEL[m],len({a['family_id'] for a,b in pairs}),len(pairs),pct([a['answer_f1'] for a,b in pairs]),pct([b['answer_f1'] for a,b in pairs]),f"{100*statistics.mean(b['answer_f1']-a['answer_f1'] for a,b in pairs):+.1f}"])
 AUDIT['same_text_reencoding']=out
 return new('Same-text control: compare the original adapter with a fresh write of exactly the same document and title, using the same questions. New source identities force a new write rather than a cache hit. This includes variation from writing and subsequent reading; it is not a many-seed variance estimate. GA/D2L runs are complete; LIFT is pending.')+table(['Benchmark','Method','Docs','Questions','Original','Fresh write','Change (pp)'],out)

def native_document_load():
 out=[]
 for ds in DS:
  for m in METHODS:
   g=collections.defaultdict(dict)
   for r in available('core',dataset=ds,method=m,condition='P',variant='generation'):
    if metric(r,'answer_f1') is not None:g[r['family_id'],r['question']][1]=r
   for r in available('pieces',dataset=ds,method=m,condition='P',variant='generation',study_task='native_composition'):
    if metric(r,'answer_f1') is not None:g[r['family_id'],r['question']][r['block_count']]=r
   pairs=[v for v in g.values() if all(n in v for n in [1,2,4])]
   if pairs:out.append([LABEL[ds],LABEL[m],len({v[1]['family_id'] for v in pairs}),len(pairs),*[pct([v[n]['answer_f1'] for v in pairs]) for n in [1,2,4]]])
 AUDIT['native_document_load']=out
 return new('Additional native-writing control: concatenate the target document with 0, 1, or 3 unrelated benchmark documents and write the combined text using each method\'s native procedure. Ask only the original target questions. These are generated-answer F1 scores on matched questions. This control increases unrelated document load; the separate fact-load table queries every added evidence passage.')+table(['Benchmark','Method','Target docs','Questions','1 document','2 documents','4 documents'],out)

def cached_cost():
 data=json.loads((D/'cost.json').read_text());out=[]
 for ds in DS:
  selected=set(AUDIT['cost_common_sources'][ds])
  for condition,label in [('C','Full text'),('R','Retrieval')]:
   rr=[r for r in data if r['method']=='base' and r['source_id'] in selected and r['condition']==condition and r['prefix_cache']]
   base={r['source_id']:r for r in data if r['method']=='base' and r['source_id'] in selected and r['condition']==condition and not r['prefix_cache']}
   if rr:out.append([LABEL[ds],label,len(rr),f"{statistics.median(base[r['source_id']]['median_seconds'] for r in rr):.3f}",f"{statistics.median(r['amortized_seconds_per_query']['100'] for r in rr):.3f}",pct([float(r['cache_tokens_equal']) for r in rr])])
 AUDIT['cached_cost']=out
 return new('Reader-only prefix reuse: the 100-query values below are extrapolated from 30 measured repeats of one query, plus one prefix-construction cost divided by 100. They estimate repeated use of the same cached document/retrieved prefix; distinct-question workloads remain unmeasured. The final column checks exact agreement of all 64 forced output tokens with the uncached run.')+table(['Benchmark','Condition','Docs','No cache (s)','Cached, 100 (s)','64-token match (\\%)'],out)+comment('Prefix reuse reduces the measured serving time, but the 64-token sequences are not always identical. Differences may occur after the answer-ending token because timing forces 64 steps; natural-answer agreement has not been assessed. These timings therefore do not yet establish a quality-preserving speedup.')

def blocks():
 b={
 'Does parametric memory retain the information it was meant to encode?':block_retention(),
 'Can it encode useful information at different levels of granularity?':block_granularity(),
 'Can the model produce the answer or only recognize it among choices?':block_readout(),
 'How much better is the correct adapter than a wrong adapter?':block_wrong(),
 'If a fact changes, does the answer change appropriately, while unchanged facts remain correct?':sensitivity(),
 'Does changing irrelevant text leave answers stable?':sensitivity(True)+same_text_control(),
 'How does performance change with more irrelevant text?':scaling()+comment('GA changes modestly with added distractors on QASPER and MultiFieldQA. D2L is near zero in several longer-context conditions, so those rows give limited evidence about gradual capacity loss. LIFT scaling is still waiting on new adapters. These two distractor lengths do not establish a general scaling law.'),
 'How does performance change with more facts to remember and different evidence positions?':scaling(True)+factload()+native_document_load(),
 'Which composition rule works best as distractor memories increase?':composition_tables(),
 'Can the model answer questions requiring facts from different LoRAs?':musique_composition(),
 'Does attaching a document adapter degrade other capabilities?':preservation(),
 'Does parametric memory improve over retrieval with identical evidence?':retrieval(),
 'How do quality, writing cost, storage, and repeated-query cost compare?':cost()+cached_cost()}
 (D/'report_tables.json').write_text(json.dumps(AUDIT,indent=2))
 return b
