import argparse,json,subprocess,sys
from dataclasses import asdict
from pathlib import Path
from memory_study.core import SourceEpisode,digest,file_hash,write_json
from memory_study.data.fixtures import smoke_episodes,derangement

def load(config,output):
    config=Path(config).resolve();root=Path(output).resolve();cfg=json.loads(config.read_text())
    lock=json.loads((config.parent/cfg['artifact_lock']).read_text())
    if cfg['writer_question_access']!='forbidden':raise ValueError('Writer question access must be forbidden')
    return cfg,lock,root

def prepare(cfg,lock,root):
    sources,evaluation=smoke_episodes()
    for name,rows in [('smoke_sources.jsonl',sources),('smoke_evaluation.jsonl',evaluation)]:
        p=root/'manifests'/name;content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
        if p.exists() and p.read_text()!=content:raise ValueError(f'Frozen manifest changed: {p}')
        p.write_text(content)
    write_json(root/'manifests/smoke_wrong_sources.json',derangement([s['source_id'] for s in sources]),immutable=True)
    write_json(root/'manifests/smoke_manifest.json',{'label':'native_smoke_only_not_4K_pilot','sources':len(sources),'questions':len(evaluation),'config_hash':digest(cfg),'artifact_lock_hash':digest(lock),'sources_hash':file_hash(root/'manifests/smoke_sources.jsonl'),'evaluation_hash':file_hash(root/'manifests/smoke_evaluation.jsonl')},immutable=True)
    return {'status':'ok','sources':len(sources),'questions':len(evaluation),'label':'smoke_only'}

def validate(cfg,lock,root):
    errors=[]
    for name,spec in lock['code'].items():
        p=root/'third_party'/name
        proc=subprocess.run(['git','-C',str(p),'rev-parse','HEAD'],capture_output=True,text=True)
        if proc.returncode or proc.stdout.strip()!=spec['revision']:errors.append(f'{name}: revision mismatch')
        diff=subprocess.run(['git','-C',str(p),'diff','--binary','HEAD'],capture_output=True,text=True)
        if diff.stdout:errors.append(f'{name}: upstream changes require recorded patch')
    if file_hash(root/'PROJECT_PLAN.txt')!=lock['plan_sha256']:errors.append('Plan copy changed')
    path=root/'manifests/smoke_manifest.json'
    if path.exists():
        m=json.loads(path.read_text())
        for field,name in [('sources_hash','smoke_sources.jsonl'),('evaluation_hash','smoke_evaluation.jsonl')]:
            if file_hash(root/'manifests'/name)!=m[field]:errors.append(f'Manifest changed: {name}')
        sources=[SourceEpisode(**json.loads(l)) for l in (root/'manifests/smoke_sources.jsonl').read_text().splitlines()]
        ids={s.source_id for s in sources}
        if len(ids)!=len(sources):errors.append('Duplicate source IDs')
        families={}
        for s in sources:
            if s.family_id in families and families[s.family_id]!=s.split:errors.append('Family split leakage')
            families[s.family_id]=s.split
        for l in (root/'manifests/smoke_evaluation.jsonl').read_text().splitlines():
            if json.loads(l)['source_id'] not in ids:errors.append('Orphan evaluation question')
    result={'status':'ok' if not errors else 'writer_error','errors':errors,'model_native_checks':'See GPU compatibility report; CPU validation does not establish parity.'}
    write_json(root/'reports/cpu_validation.json',result)
    if errors:raise ValueError('; '.join(errors))
    return result

def dry_run(cfg,lock,root):
    budget=Path(root/'configs'/cfg['runner']['budget_config'])
    if not budget.is_file():raise ValueError('Batch resource budget missing')
    manifest={'status':'planned_not_measured','stage0':{'smoke_sources':2,'smoke_questions':8,'initial_gpu_job_limit_hours':1},'stage1':{'sources':{'synthetic_4k':4,'qasper':2,'multifieldqa':2},'writes_per_method':8,'total_writes_three_methods':24,'lift_teacher_requests':None,'lift_training_tokens':None,'reads':None,'read_formula':'sum over actual source questions and eligible conditions; B/C/O/R shared, M0/P/W/H per method','natural_question_count':'Unresolved until frozen selection','long_source_profile':'additional required development write, not included in eight-source pilot'},'later_lift_writes':{'stage2':72,'stage3_additional':144,'stage4_blocks':32,'stage4_seed_repeats':16,'total_excluding_development':264},'device_hours_estimate':None,'storage_estimate_bytes':None,'estimate_blocker':'Requires measured native/pilot timings and exact token counts','budget':json.loads(budget.read_text()),'config_hash':digest(cfg)}
    write_json(root/'reports/workload_forecast.json',manifest);return manifest

def analyze(cfg,lock,root):
    rows=[]
    for p in sorted((root/'results').glob('*/scores.jsonl')):
        manifest=p.parent/'run_manifest.json'
        if manifest.exists() and json.loads(manifest.read_text()).get('scope')!='native_smoke':
            continue  # Development analyses have a separate entry point.
        rows.extend(json.loads(l) for l in p.read_text().splitlines())
    rows=list({r['prediction_key']:r for r in rows}.values())
    groups={}
    for row in rows:
        key=(row['run_id'],row['panel'],row['method'],row['condition'],row['answer_type'])
        groups.setdefault(key,[]).append(row)
    table=[]
    for key,g in sorted(groups.items()):
        valid=[r for r in g if r['resource_status']=='ok']
        table.append(dict(zip(['run_id','panel','method','condition','answer_type'],key),n=len(g),completed=len(valid),completion_rate=len(valid)/len(g),unconditional_accuracy=sum(r.get('exact_match',0) for r in g)/len(g),accuracy_completed=sum(r.get('exact_match',0) for r in valid)/len(valid) if valid else None))
    report={'scope':'native_smoke_only','groups':table,'denominator_scope':'Recorded predictions, grouped by attempt. See Slurm status for incomplete/failed attempts; no pooling across attempts.','warning':'No scientific effect inference from tiny implementation fixtures.'}
    write_json(root/'reports/smoke_summary.json',report);return report

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','validate','write','evaluate','analyze','dry-run']);p.add_argument('--config',required=True);p.add_argument('--output-root',required=True);p.add_argument('--method',choices=['ga','d2l','lift','entigraph'],default='ga');p.add_argument('--scope',choices=['smoke'],default='smoke');a=p.parse_args()
    cfg,lock,root=load(a.config,a.output_root)
    if a.command in ['write','evaluate']:
        if a.method!='ga':
            result={'status':'not_applicable' if a.method=='entigraph' and a.command=='write' else 'unsupported','method':a.method,'stage':a.command,'reason':'EntiGraph is fixed memory only' if a.method=='entigraph' and a.command=='write' else 'Native wrapper validation pending; no substitute method is run'}
            write_json(root/'reports'/f'{a.method}_{a.command}_status.json',result);print(json.dumps(result));sys.exit(2)
        from memory_study.writers.ga import run_smoke
        result=run_smoke(cfg,lock,root,phase=a.command)
    else:result=globals()[a.command.replace('-','_')](cfg,lock,root)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
