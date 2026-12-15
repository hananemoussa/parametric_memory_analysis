"""Freeze evaluation eligibility using sealed adapter availability, never evaluation scores."""
from pathlib import Path
import json,datetime,collections,hashlib
from memory_study.core import SourceEpisode
ROOT=Path(__file__).resolve().parents[1];stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');out=ROOT/'reports/six_axis'/('lift_ready_'+stamp);out.mkdir()
ready={};trained=set()
for f in (ROOT/'reports/six_axis/lift_training/seed42').glob('*.json'):
 d=json.loads(f.read_text())
 if d['status']=='ok':trained.add(d['source_id'])
for f in (ROOT/'artifacts/lift_handles').glob('*.json'):
 d=json.loads(f.read_text());h=d['handle'];sid=h['source_id'];path=Path(h['artifact_path'])
 if sid in trained or '--six-' not in sid and not sid.startswith('six-musique-'):
  assert d['export_reload_logits_equal'] and path.is_file(),sid
  ready[sid]=h
hashes={}
with (ROOT/'manifests/six_axis/sources.jsonl').open() as stream:
 for l in stream:
  s=SourceEpisode(**json.loads(l))
  if s.source_id in ready:assert ready[s.source_id]['source_hash']==s.source_hash;hashes[s.source_id]=s.source_hash
assert trained<=set(hashes)
tasks=[];coverage=collections.Counter();skipped=[]
for scope in ['derived','scaling','factload','pieces','coldwrite']:
 for directory in sorted((ROOT/f'manifests/six_axis/{scope}/shards').glob('*')):
  ss=[json.loads(l) for l in (directory/'sources.jsonl').read_text().splitlines()];ids={s['source_id'] for s in ss};selected=sorted(ids&trained)
  if not selected:continue
  status=ROOT/f'reports/six_axis/{scope}/lift-{directory.name}.json'
  if status.exists() and json.loads(status.read_text()).get('status') in ['ok','completed_with_failures']:
   skipped.append(dict(scope=scope,shard=int(directory.name),source_ids=selected));continue
  cfg=json.loads((directory/'config.json').read_text());assert not set(cfg['conditions'])&{'W','H'},'Ready-only split needs no other source dependency'
  reads=[json.loads(l) for l in (directory/'reads.jsonl').read_text().splitlines()];reads=[r for r in reads if r['source_id'] in selected]
  assert all(s['source_id'] not in selected or SourceEpisode(**s).source_hash==hashes[s['source_id']] for s in ss)
  for sid in selected:coverage[scope]+=1
  tasks.append(dict(scope=scope,shard=int(directory.name),source_ids=selected,partial=len(selected)!=len(ids),config_sha256=hashlib.sha256((directory/'config.json').read_bytes()).hexdigest(),scheduled_reads=sum(r['status']=='scheduled' for r in reads),all_reads=len(reads)))
covered={sid for t in tasks+skipped for sid in t['source_ids']};assert covered==trained,(len(covered),len(trained),trained-covered)
groups=[json.loads(l) for l in (ROOT/'manifests/six_axis/composition_groups.jsonl').read_text().splitlines()];composition=[]
for g in groups:
 if set(g['blocks'])<=set(ready):composition.append(dict(group=g['index'],dataset=g['dataset'],blocks=g['blocks']))
plan=dict(created_utc=stamp,selection='All sealed new LIFT adapters available at snapshot; no score-based selection; incomplete multi-source batches split by source; unchanged frozen questions and reads.',trained_adapter_count=len(trained),trained_source_ids=sorted(trained),handles={sid:ready[sid] for sid in sorted(covered|{s for g in composition for s in g['blocks']})},tasks=tasks,already_completed=skipped,adapters_by_scope=dict(coverage),tasks_by_scope=dict(collections.Counter(t['scope'] for t in tasks)),partial_batches=sum(t['partial'] for t in tasks),composition=composition,composition_by_dataset=dict(collections.Counter(g['dataset'] for g in composition)))
(out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(ROOT/'reports/six_axis/lift_ready_latest.json').write_text(json.dumps({'plan':str(out/'plan.json')},indent=2)+'\n');print(json.dumps({k:plan[k] for k in ['trained_adapter_count','adapters_by_scope','tasks_by_scope','partial_batches','composition_by_dataset']},indent=2));print('PLAN',out/'plan.json')
