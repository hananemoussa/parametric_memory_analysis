"""GA component of Stage 1: four frozen synthetic dev sources, eight conditions.

D2L/LIFT and natural tasks are explicitly pending. No test families are read.
"""
import argparse,collections,json,os,time,traceback
from dataclasses import asdict
from pathlib import Path
import torch
from memory_study.core import *
from memory_study.readers.loading import load_plain,attach_ga,zero_ga_weights
from memory_study.writers.ga import generate,weights_hash
from memory_study.writers.ga_sequential import GASequentialWriter,POLICY
from memory_study.retrieval.bm25 import BM25,chunks,pack
from memory_study.evaluation.metrics import structured_score

p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve();cfg=json.loads(Path(a.config).read_text());lock=json.loads((root/'configs/artifacts.lock.json').read_text())
compat=json.loads((root/'reports/ga_long_compatibility.json').read_text())
if compat.get('status')!='ok' or not compat.get('all_native_checks_passed'):raise ValueError('Native long-source gate has not passed')
selected=json.loads((root/'manifests/stage1_synthetic_selection.json').read_text())['source_ids']
all_sources=[SourceEpisode(**json.loads(l)) for l in (root/'manifests/synthetic_dev_sources.jsonl').read_text().splitlines()]
sources={s.source_id:s for s in all_sources if s.source_id in selected}
if len(sources)!=4 or any(s.split!='dev' for s in sources.values()):raise ValueError('Pilot requires four selected development sources')
# Wrong-source memories must be reused within the four actually scheduled writes.
from memory_study.data.fixtures import derangement
wrong=derangement(selected)
source_manifest_hash=file_hash(root/'manifests/synthetic_dev_sources.jsonl');eval_hash=file_hash(root/'manifests/synthetic_dev_evaluation.jsonl')
code_paths=[Path(__file__).resolve()]+sorted((root/'src/memory_study').rglob('*.py'))
code_hash=digest({str(f.relative_to(root)):file_hash(f) for f in code_paths})
run=digest({'config':cfg,'code_hash':code_hash,'lock':lock,'sources':source_manifest_hash,'evaluation':eval_hash})[:20];out=root/'results'/run;pred_dir=out/'predictions';pred_dir.mkdir(parents=True,exist_ok=True)
conditions=['B','C','O','R','M0','P','W','H']
manifest={'run_id':run,'scope':'stage1_ga_synthetic_component','panel':'mistral','source_ids':selected,'source_manifest_hash':source_manifest_hash,'evaluation_manifest_hash':eval_hash,'wrong_source_mapping':wrong,'config':cfg,'config_hash':digest(cfg),'code_hash':code_hash,'native_recipe':'GA sequential, 1024 max chunk, pre-norm-sum, pinned checkpoint','compatibility_port':'native statistic persistence; controlled common prompt','experimental_intervention':'development output-format instructions, fixed by answer type across every condition','memory_writes':4,'planned_questions':64,'planned_predictions':512,'pending_methods':['d2l','lift'],'pending_tasks':['qasper','multifieldqa'],'native_gate_run_id':compat['run_id']}
write_json(out/'run_manifest.json',manifest,immutable=True)
report={'run_id':run,'status':'running','scope':manifest['scope'],'planned_predictions':512,'planned_writes':4,'completed_predictions':0}
def persist():write_json(root/'reports/ga_synthetic_pilot.json',report)

def run_read(model,tok,q,condition,request,memory=None,weights=None,writer_failure=None,evidence_meta=None):
    method='base' if condition in ('B','C','O','R') else 'ga'
    memory_hash=memory.artifact_hash if memory else 'source_free' if condition=='M0' else None
    key=prediction_key(memory_hash,request,condition,{'run_id':run,'method':method},evidence_ids=tuple((m['chunk_id'],m['start'],m['end']) for m in evidence_meta or []))
    destination=pred_dir/(key+'.json')
    if destination.exists():return json.loads(destination.read_text())
    row={'run_id':run,'panel':'mistral','scope':manifest['scope'],'source_id':q['source_id'],'family_id':q['family_id'],'question_id':q['question_id'],'method':method,'condition':condition,'memory_hash':memory_hash,'prediction_key':key,'template_hash':digest({'chat_template':tok.chat_template,'common_prompt_version':1,'output_instructions':cfg['output_instructions']}),'exact_read_prompt':common_prompt(request),'evidence_hash':digest(request.evidence) if request.evidence else None,'retrieval_evidence':evidence_meta,'raw_output':'','resource_status':'writer_error' if writer_failure else 'ok'}
    if writer_failure:row['exception']=writer_failure
    else:
        try:
            torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();start=time.perf_counter();prediction=generate(model,tok,request,weights);torch.cuda.synchronize()
            row.update(raw_output=prediction.raw_output,prompt_token_ids=prediction.prompt_token_ids,prompt_tokens=len(prediction.prompt_token_ids),generated_token_ids=prediction.generated_token_ids,generated_tokens=len(prediction.generated_token_ids),seconds=time.perf_counter()-start,peak_allocated_bytes=torch.cuda.max_memory_allocated(),output_limit_hit=len(prediction.generated_token_ids)>=request.max_new_tokens)
        except Exception as e:
            row.update(resource_status='oom' if 'out of memory' in str(e).lower() else 'writer_error',exception=str(e),traceback=traceback.format_exc());torch.cuda.empty_cache()
    write_json(destination,row,immutable=True)
    return row

try:
    base,tok,prep=load_plain(root)
    # Retrieval indexes only the source. Evaluation annotations are not available here.
    indices={};source_ids={}
    for sid,s in sources.items():
        ids=tok.encode(s.text,add_special_tokens=False)
        if len(ids)!=4096:raise ValueError('Synthetic source length changed')
        source_ids[sid]=ids;indices[sid]=BM25(chunks(ids,tok,512,64),k1=1.2,b=.75)
    evaluation=[json.loads(l) for l in (root/'manifests/synthetic_dev_evaluation.jsonl').read_text().splitlines() if json.loads(l)['source_id'] in sources]
    if len(evaluation)!=64:raise ValueError('Expected 64 development probes')
    request_map={};retrieval={};evidence_rows=[]
    for q in evaluation:
        sid=q['source_id'];qid=q['question_id'];ranked=indices[sid].search(q['question'])
        # Include the literal common evidence header in the 512-token budget.
        budget=cfg['retrieval_budget_tokens'];reserve=len(tok.encode('Evidence:\n',add_special_tokens=False))+2
        evidence,meta=pack(ranked,source_ids[sid],tok,budget-reserve)
        if len(tok.encode('Evidence:\n'+evidence,add_special_tokens=False))>budget:raise ValueError('Evidence budget exceeded')
        retrieval[qid]=(evidence,meta);evidence_rows.append({'question_id':qid,'source_id':sid,'evidence':evidence,'evidence_hash':digest(evidence),'spans':meta,'tokens_with_header':len(tok.encode('Evidence:\n'+evidence,add_special_tokens=False))})
        question=q['question']+'\n'+cfg['output_instructions'][q['answer_type']]
        for c in conditions:
            e=sources[sid].text if c=='C' else q['evidence'] if c=='O' else evidence if c in ('R','H') else ''
            request_map[qid,c]=ReadRequest(qid,question,sources[sid].title,evidence=e,max_new_tokens=64)
    write_json(out/'retrieval_evidence.json',evidence_rows,immutable=True)
    write_json(out/'scheduled_reads.json',[{'source_id':q['source_id'],'question_id':q['question_id'],'condition':c} for q in evaluation for c in conditions],immutable=True)
    report['hardware']=torch.cuda.get_device_name();persist();rows=[]
    for q in evaluation:
        for c in ['B','C','O','R']:
            rows.append(run_read(base,tok,q,c,request_map[q['question_id'],c],evidence_meta=retrieval[q['question_id']][1] if c=='R' else None))
        report['completed_predictions']=len(rows);persist()
    model=attach_ga(base,prep);writer=GASequentialWriter(model,tok,root);zeros=zero_ga_weights(model)
    recipe=WriteRecipe('ga',lock['models']['reader']['revision'],lock['models']['ga']['revision'],lock['code']['ga']['revision'],json.dumps({'policy':POLICY,'max_window_size':1024,'dtype':'bfloat16','environment_hash':file_hash(root/'environments/ga.lock')},sort_keys=True),digest({str(f.relative_to(root)):file_hash(f) for f in [root/'src/memory_study/writers/ga.py',root/'src/memory_study/writers/ga_sequential.py',root/'src/memory_study/core.py']}),42)
    handles={};failures={}
    for sid,s in sources.items():
        state=out/('write-'+sid+'.json')
        if state.exists():
            previous=json.loads(state.read_text())
            if previous['status']!='ok':failures[sid]=previous['exception'];continue
        try:
            handles[sid]=writer.write(s,recipe);write_json(state,{'status':'ok','handle':asdict(handles[sid])},immutable=True)
        except Exception as e:
            failures[sid]=str(e);write_json(state,{'status':'oom' if 'out of memory' in str(e).lower() else 'writer_error','exception':str(e),'recipe_hash':digest(asdict(recipe))},immutable=True);torch.cuda.empty_cache()
    # Keep sealed emitted factors resident; query generation never calls the writer.
    cached={sid:torch.load(h.artifact_path,map_location=model.device,weights_only=True) for sid,h in handles.items()};before={sid:weights_hash(w) for sid,w in cached.items()}
    for q in evaluation:
        qid=q['question_id'];sid=q['source_id']
        rows.append(run_read(model,tok,q,'M0',request_map[qid,'M0'],weights=zeros))
        for c,encoded_sid in [('P',sid),('W',wrong[sid]),('H',sid)]:
            rows.append(run_read(model,tok,q,c,request_map[qid,c],memory=handles.get(encoded_sid),weights=cached.get(encoded_sid),writer_failure=failures.get(encoded_sid),evidence_meta=retrieval[qid][1] if c=='H' else None))
        report['completed_predictions']=len(rows);persist()
    if before!={sid:weights_hash(w) for sid,w in cached.items()}:raise ValueError('Read changed a sealed memory tensor')
    for h in handles.values():h.verify()
    for q in evaluation:
        rr=next(r for r in rows if r['question_id']==q['question_id'] and r['condition']=='R');hh=next(r for r in rows if r['question_id']==q['question_id'] and r['condition']=='H')
        if rr['evidence_hash']!=hh['evidence_hash'] or rr['exact_read_prompt']!=hh['exact_read_prompt']:raise ValueError('R/H evidence/prompt mismatch')
    # Final scoring is separated from generation; failed/invalid rows remain denominators.
    gold={q['question_id']:q for q in evaluation};scores=[]
    for r in rows:
        q=gold[r['question_id']];score=structured_score(r['raw_output'],q['gold'],q['answer_type'])
        if r['resource_status']!='ok':score['exact_match']=0
        scores.append({k:r[k] for k in ['run_id','panel','method','condition','source_id','family_id','question_id','prediction_key','resource_status']}|{'gold':q['gold'],'answer_type':q['answer_type'],**score})
    for name,data in [('predictions.jsonl',rows),('scores.jsonl',scores)]:
        path=out/name;content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in data)
        if path.exists() and path.read_text()!=content:raise ValueError('Final run output conflict')
        path.write_text(content)
    summary=[]
    for c in conditions:
        group=[s for s in scores if s['condition']==c]
        summary.append({'condition':c,'n':len(group),'completed':sum(s['resource_status']=='ok' for s in group),'exact_match_correct':sum(s['exact_match'] for s in group),'category_correct':sum(s['exact_match'] for s in group if s['answer_type']=='category'),'value_correct':sum(s['exact_match'] for s in group if s['answer_type']=='value'),'invalid_output':sum(s['parsing_status']!='ok' for s in group)})
    report.update(status='ok' if all(r['resource_status']=='ok' for r in rows) else 'completed_with_failures',memory_writes_completed=len(handles),writer_failures=failures,summary=summary,memory_hashes={sid:h.artifact_hash for sid,h in handles.items()},retrieval_hybrid_identical_evidence=True,memory_unchanged=True,remaining='D2L/LIFT and natural-source components pending; this is not the complete matched Stage 1 pilot.')
    persist();append_jsonl(out/'status.jsonl',{'status':report['status'],'slurm_job_id':os.environ.get('SLURM_JOB_ID'),'run_id':run});print(json.dumps(report,indent=2))
except Exception as e:
    report.update(status='oom' if 'out of memory' in str(e).lower() else 'writer_error',exception=str(e),traceback=traceback.format_exc());persist();append_jsonl(out/'status.jsonl',{'status':report['status'],'slurm_job_id':os.environ.get('SLURM_JOB_ID'),'run_id':run,'exception':str(e)});raise
