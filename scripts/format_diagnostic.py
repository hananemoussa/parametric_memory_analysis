"""Development-only read-format check on unchanged sealed smoke memories."""
import argparse,collections,json,os,time,traceback
from dataclasses import asdict,replace
from pathlib import Path
import torch
from memory_study.core import *
from memory_study.readers.loading import load_plain,attach_ga,zero_ga_weights
from memory_study.writers.ga import weights_hash
from memory_study.evaluation.metrics import structured_score

p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output-root',required=True);a=p.parse_args()
root=Path(a.output_root).resolve();config=json.loads(Path(a.config).read_text());prior=config['prior_run_id']
old=[json.loads(l) for l in (root/'results'/prior/'predictions.jsonl').read_text().splitlines()]
evaluation=[json.loads(l) for l in (root/'manifests/smoke_evaluation.jsonl').read_text().splitlines()]
sources={s['source_id']:s for s in map(json.loads,(root/'manifests/smoke_sources.jsonl').read_text().splitlines())}
handles={}
for path in (root/'artifacts/memories/ga').glob('*/record.json'):
    r=json.loads(path.read_text());h=MemoryHandle(**r['handle'])
    if any(x['condition']=='P' and x['memory_hash']==h.artifact_hash for x in old):handles[h.source_id]=h
assert set(handles)==set(sources)
wrong=json.loads((root/'manifests/smoke_wrong_sources.json').read_text())
code_hash=digest({str(p.relative_to(root)):file_hash(p) for p in [Path(__file__).resolve(),root/'src/memory_study/readers/loading.py',root/'src/memory_study/core.py',root/'src/memory_study/evaluation/metrics.py']})
run=digest({'config':config,'code_hash':code_hash,'sources':file_hash(root/'manifests/smoke_sources.jsonl'),'evaluation':file_hash(root/'manifests/smoke_evaluation.jsonl'),'memory_hashes':{k:h.artifact_hash for k,h in handles.items()}})[:20]
out=root/'results'/run;out.mkdir(parents=True,exist_ok=True)
write_json(out/'run_manifest.json',{'run_id':run,'scope':'smoke_read_format_diagnostic','config':config,'code_hash':code_hash,'writer_calls':0,'prior_run_id':prior,'scheduled_predictions':48,'native_recipe':'unchanged sealed short GA memories','experimental_intervention':'same explicit output-format instruction for all six conditions','compatibility_port':None},immutable=True)
rows=[]
if (out/'predictions.jsonl').exists():rows=[json.loads(l) for l in (out/'predictions.jsonl').read_text().splitlines()]
done={r['prediction_key'] for r in rows}
def infer(model,tok,q,condition,memory=None,weights=None):
    r=ReadRequest(q['question_id'],q['question'],sources[q['source_id']]['title'],evidence=sources[q['source_id']]['text'] if condition=='C' else q['evidence'] if condition=='O' else '')
    prompt=config['instruction']+'\n\n'+common_prompt(r)
    key=digest({'run':run,'question':q['question_id'],'condition':condition,'memory_hash':memory.artifact_hash if memory else None,'prompt':prompt})
    if key in done:return
    ids=tok.apply_chat_template([{'role':'user','content':prompt}],return_tensors='pt',add_generation_prompt=True).to(model.device)
    kw={} if weights is None else {'fastlora_weights':weights}
    if memory:memory.verify()
    torch.cuda.synchronize();start=time.perf_counter()
    with torch.inference_mode():output=model.generate(inputs=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=64,pad_token_id=tok.eos_token_id,**kw)
    torch.cuda.synchronize();new=output[0,len(ids[0]):].tolist();raw=tok.decode(new,skip_special_tokens=True)
    row={'run_id':run,'scope':'smoke_read_format_diagnostic','panel':'mistral','source_id':q['source_id'],'question_id':q['question_id'],'condition':condition,'method':'base' if condition in ('B','C','O') else 'ga','memory_hash':memory.artifact_hash if memory else None,'prediction_key':key,'exact_read_prompt':prompt,'template_hash':digest(tok.chat_template),'prompt_token_ids':ids[0].tolist(),'prompt_tokens':len(ids[0]),'generated_token_ids':new,'raw_output':raw,'generated_tokens':len(new),'output_limit_hit':len(new)==64,'seconds':time.perf_counter()-start,'resource_status':'ok'}
    append_jsonl(out/'predictions.jsonl',row);rows.append(row);done.add(key)
    if memory:memory.verify()
try:
    base,tok,prep=load_plain(root)
    for q in evaluation:
        for condition in ['B','C','O']:infer(base,tok,q,condition)
    model=attach_ga(base,prep);zeros=zero_ga_weights(model)
    cached={sid:torch.load(h.artifact_path,map_location=model.device,weights_only=True) for sid,h in handles.items()}
    before={sid:weights_hash(w) for sid,w in cached.items()}
    for q in evaluation:
        infer(model,tok,q,'M0',weights=zeros)
        for condition,sid in [('P',q['source_id']),('W',wrong[q['source_id']])]:infer(model,tok,q,condition,handles[sid],cached[sid])
    assert before=={sid:weights_hash(w) for sid,w in cached.items()}
    for h in handles.values():h.verify()
    # Gold is consulted only after all inference is complete.
    gold={q['question_id']:q for q in evaluation};scores=[]
    for row in rows:
        q=gold[row['question_id']];scores.append({k:row[k] for k in ['run_id','panel','method','condition','source_id','question_id','prediction_key','resource_status']}|{'answer_type':q['answer_type'],'gold':q['gold'],**structured_score(row['raw_output'],q['gold'],q['answer_type'])})
    write_json(out/'scores.json',scores,immutable=True)
    summary=[]
    for c in ['B','C','O','M0','P','W']:
        group=[x for x in scores if x['condition']==c]
        summary.append({'condition':c,'n':len(group),'exact_match_correct':sum(x['exact_match'] for x in group),'invalid_output':sum(x['parsing_status']!='ok' for x in group),'category_correct':sum(x['exact_match'] for x in group if x['answer_type']=='category'),'value_correct':sum(x['exact_match'] for x in group if x['answer_type']=='value')})
    report={'status':'ok','run_id':run,'prior_run_id':prior,'predictions':len(rows),'memory_unchanged':True,'writer_calls':0,'hardware':torch.cuda.get_device_name(),'summary':summary,'interpretation':'Tiny development format check only; no test inference.'}
    write_json(root/'reports/format_diagnostic.json',report);append_jsonl(out/'status.jsonl',{'status':'ok','slurm_job_id':os.environ.get('SLURM_JOB_ID'),'run_id':run});print(json.dumps(report,indent=2))
except Exception as e:
    report={'status':'oom' if 'out of memory' in str(e).lower() else 'writer_error','run_id':run,'config_hash':digest(config),'exception':str(e),'traceback':traceback.format_exc()}
    write_json(root/'reports/format_diagnostic.json',report);append_jsonl(out/'status.jsonl',report);raise
