"""Read-only audit of saved generation scores; diagnostics do not replace official metrics."""
import json,collections,hashlib,datetime,re,sys,csv,statistics,ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from memory_study.evaluation.released_facts import BIO,extract_answer,generation_metrics
sys.path.insert(0,str(ROOT/'third_party/musique'))
from metrics.answer import compute_exact,compute_f1
OUT=ROOT/'reports/generated_answer_scoring_audit';OUT.mkdir(exist_ok=True)
refs={};rows=[];mismatches=[]
def read(p):
 data=p.read_bytes();refs[str(p.relative_to(ROOT))]=hashlib.sha256(data).hexdigest();return [json.loads(x) for x in data.decode().splitlines()]
def contains(p,g):
 pp=BIO.normalize_answer(p).split();gg=BIO.normalize_answer(g).split();return bool(gg) and any(pp[i:i+len(gg)]==gg for i in range(len(pp)-len(gg)+1))
def strip_prefix(p):return re.sub(r'^\s*(?:answer|a)\s*:\s*','',p,flags=re.I).strip()
for scope,shards in [('released_fact_evals',range(16)),('robust_evals',list(range(8))+list(range(40,56))),('natural_fact_edits',range(32))]:
 for method in ['ga','d2l','lift']:
  for shard in shards:
   rp=ROOT/f'reports/{scope}/{method}-{shard:03d}.json';report=json.loads(rp.read_text());assert report['status'] in ['ok','completed_with_failures']
   qpath=ROOT/f'manifests/{scope}/shards/{shard:03d}/evaluation.jsonl';qs={q['question_id']:q for q in read(qpath)};out=ROOT/f'results/{scope}/{report["run_id"]}'
   pred=read(out/'predictions.jsonl');sc=read(out/'scores.jsonl');scores={(r['question_id'],r['condition'],r.get('variant','generation')):r for r in sc}
   for p in pred:
    if p['variant']!='generation' or p['condition'] not in ['B','P','C','O']:continue
    q=qs[p['question_id']]
    if q.get('answerable') is False or p['resource_status'] in ['not_applicable','unsupported']:continue
    if scope=='natural_fact_edits' and q['edit_count']!=0:continue
    golds=q['answers'];raw=p.get('raw_output','');extracted=raw if q['dataset']=='musique' else extract_answer(raw);ok=p['resource_status']=='ok'
    if q['dataset']=='musique':em=max(compute_exact(g,raw) for g in golds) if ok else 0;f1=max(compute_f1(g,raw) for g in golds) if ok else 0
    else:
     val=generation_metrics(raw,q['gold']) if ok else {'exact_match':0,'answer_f1':0};em=val['exact_match'];f1=val['answer_f1']
    saved=scores[q['question_id'],p['condition'],p['variant']]
    if abs(em-saved['exact_match'])>1e-9 or abs(f1-saved['answer_f1'])>1e-9:mismatches.append({'scope':scope,'method':method,'question_id':q['question_id'],'condition':p['condition']})
    gold_present=ok and any(contains(extracted,g) for g in golds);rawpresent=ok and any(contains(raw,g) for g in golds)
    whole_em=ok and any(BIO.normalize_answer(extracted)==BIO.normalize_answer(g) for g in golds)
    first=re.split(r'(?<=[.!?])\s+|\n',extracted.strip(),maxsplit=1)[0]
    others=[o for o in q.get('options',[]) if BIO.normalize_answer(o) not in [BIO.normalize_answer(g) for g in golds]]
    r=dict(scope=scope,method=method,dataset=q['dataset'],prompt=q.get('prompt_form','memory_title'),probe=q.get('probe','fact'),condition=p['condition'],source_id=p['source_id'],family_id=p['family_id'],question_id=p['question_id'],question=q['question'],golds=golds,raw_output=raw,extracted_output=extracted,resource_status=p['resource_status'],em=float(em),f1=f1,normalized_whole_em=float(whole_em),gold_contiguous_in_output=int(gold_present),gold_in_raw_output=int(rawpresent),gold_in_first_sentence=int(ok and any(contains(first,g) for g in golds)),gold_present_but_em_zero=int(gold_present and not em),first_sentence_em=int(ok and any(BIO.normalize_answer(first)==BIO.normalize_answer(g) for g in golds)),prefix_removed_em=int(ok and any(BIO.normalize_answer(strip_prefix(extracted))==BIO.normalize_answer(g) for g in golds)),extraction_changed=int(extracted!=raw),extraction_removed_gold=int(rawpresent and not gold_present),gold_also_contains_distractor=int(gold_present and any(contains(extracted,o) for o in others)),output_limit_hit=int(p.get('output_limit_hit',False)),generated_tokens=p.get('generated_tokens',0),prediction_file=str((out/'predictions.jsonl').relative_to(ROOT)),read_id=p['read_id'])
    rows.append(r)
groups=collections.defaultdict(list)
for r in rows:groups[tuple(r[k] for k in ['scope','method','dataset','prompt','probe','condition'])].append(r)
table=[]
for key,rr in groups.items():
 out=dict(zip(['scope','method','dataset','prompt','probe','condition'],key));out.update(n=len(rr),contexts=len({r['family_id'] for r in rr}),failed=sum(r['resource_status']!='ok' for r in rr))
 for metric in ['em','f1','normalized_whole_em','gold_contiguous_in_output','gold_in_raw_output','gold_in_first_sentence','gold_present_but_em_zero','first_sentence_em','prefix_removed_em','extraction_changed','extraction_removed_gold','gold_also_contains_distractor','output_limit_hit','generated_tokens']:out[metric]=sum(r[metric] for r in rr)/len(rr)
 table.append(out)
# Deterministic case review sample, fixed before inspecting these outputs: 20 per dataset/protocol.
review=[]
for scope,ds,form,probe in [('released_fact_evals','biocite','memory_title','fact'),('robust_evals','fictionalqa','official','fact'),('robust_evals','musique','longbench','main')]:
 eligible=[r for r in rows if (r['scope'],r['dataset'],r['prompt'],r['probe'],r['method'],r['condition'])==(scope,ds,form,probe,'ga','C')]
 for r in sorted(eligible,key=lambda r:hashlib.sha256(('em-audit-review-v1:'+r['question_id']).encode()).hexdigest())[:20]:review.append(r)
summary={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'rows':len(rows),'saved_score_mismatches':mismatches,'table':table,'definitions':{'em':'Existing pinned official BioCite/MuSiQue scorer applied to full generated answer. FictionalQA generation uses BioCite scorer as our supplementary metric.','gold_contiguous_in_output':'Any normalized gold token sequence appears contiguously in the extracted answer. Diagnostic only: can credit negations, quoted options, wrong relations or contradictory text. Not semantic accuracy.','first_sentence_em':'Exact match on first sentence/line; fixed diagnostic, not benchmark scorer.','output_limit_hit':'Generation reached max_new_tokens; does not prove answer was cut off.','scope':'Saved predictions only; primary seed 42; answerable MuSiQue; BioCite edits original version only. Source/memory/question protocols unchanged.','averaging':'Question-weighted proportions. MuSiQue main has 64 unique questions; constituent questions are separate rows. No cross-benchmark pooled accuracy.'},'source_hashes':refs,'scorer_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'src/memory_study/evaluation/released_facts.py',ROOT/'third_party/biocite/utils/qa_eval.py',ROOT/'third_party/biocite/utils/eval.py',ROOT/'third_party/musique/metrics/answer.py']}}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');(OUT/'rows.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows));(OUT/'review_sample.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in review))
with (OUT/'summary.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
print('Audited',len(rows),'predictions; saved-score mismatches',len(mismatches))
for r in table:
 if r['condition']=='C' and (r['scope']!='robust_evals' or r['probe'] in ['main','fact']):print({k:r[k] for k in ['scope','method','dataset','prompt','probe','n','em','f1','gold_contiguous_in_output','gold_present_but_em_zero','extraction_removed_gold','output_limit_hit']})
