"""Separate native-to-port changes from merge changes; report actual FP32 factor bytes."""
import collections,datetime,json
from pathlib import Path
import numpy as np
from memory_study.core import write_json
from memory_study.analysis.robustness import cluster_summary
root=Path(__file__).resolve().parents[1];table=[];coverage=[];smap=json.loads((root/'manifests/natural_axes/source_shards.json').read_text())
for method in ['ga','d2l','lift']:
 states=collections.Counter();native={};groups=collections.defaultdict(lambda:collections.defaultdict(list));storage=collections.defaultdict(set);native_cache={}
 for i in range(64):
  sp=root/f'reports/natural_axes/composition/test/{method}/{i:03d}.json'
  if not sp.exists():states['not_started']+=1;continue
  status=json.loads(sp.read_text());states[status['status']]+=1;path=root/'results/natural_axes'/status['run_id']/'composition_scores.jsonl'
  if not path.exists():continue
  rows=list(map(json.loads,path.read_text().splitlines()));singleton={r['question_id']:r for r in rows if r['config']['rule']=='singleton'}
  for row in rows:
   cfg=row['config'];family=row['family_id'];key=json.dumps(cfg,sort_keys=True);groups['accuracy',key][family].append(row['acc'])
   if row.get('deployment'):storage[key].add(row['deployment']['factor_bytes'])
   base=singleton.get(row['question_id'])
   if base:groups['minus_singleton',key][family].append(row['acc']-base['acc'])
   if cfg['rule']!='singleton':continue
   sid=row['source_id'];shard=smap[sid]
   if shard not in native_cache:
    rp=root/f'reports/natural_axes/{method}-{shard:03d}.json'
    if not rp.exists():continue
    nstatus=json.loads(rp.read_text());pred=root/'results/natural_axes'/nstatus['run_id']/'predictions.jsonl'
    if not pred.exists():continue
    native_cache[shard]={x['question_id']:x for x in map(json.loads,pred.read_text().splitlines()) if x['condition']=='P' and x['variant']=='multiple_choice'}
   original=native_cache[shard].get(row['question_id'])
   if not original or row['resource_status']!='ok' or original['resource_status']!='ok':continue
   ll=np.array(row['candidate_log_likelihoods']);old=np.array(original['candidate_log_likelihoods']);assert row['prompt_hash']==original['prompt_hash'];assert len(ll)==len(old)
   groups['port_vs_native_prediction_disagreement','singleton'][family].append(float(ll.argmax()!=old.argmax()))
   groups['port_vs_native_max_abs_candidate_LL_difference','singleton'][family].append(float(np.max(np.abs(ll-old))))
 coverage.append(dict(method=method,states=dict(states)))
 for (metric,cfg),g in groups.items():table.append(dict(method=method,metric=metric,config=json.loads(cfg) if cfg!='singleton' else cfg,FP32_adapter_factor_bytes=sorted(storage.get(cfg,[])),**cluster_summary(g)))
write_json(root/'reports/natural_axes/composition_audit.json',dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),coverage=coverage,table=table,notes=['Native adapters and the FP32 effective-operator/official PEFT port need not be numerically identical. Native-to-singleton loss must be separated from additional merge loss.','Equal rank across methods is not equal storage: adapted modules and shapes differ. factor_bytes describes deployed FP32 factors, excluding base model, hypernetwork, temporary TIES vectors and serialization overhead.','Primary comparisons are paired within method on the same five questions per target document.','Only valid native/ported pairs contribute to numerical-equivalence diagnostics; unconditional merge quality separately retains failed reads.','Pointwise descriptive intervals; results conditional on fixed shared background collection.']))
print('Composition audit',coverage)
