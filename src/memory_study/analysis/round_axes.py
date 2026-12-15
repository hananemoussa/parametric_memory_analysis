"""Family-paired cross-condition analysis from sealed completed test results only."""
import json,collections
from pathlib import Path
from memory_study.core import file_hash,digest
from memory_study.evaluation.metrics import paired_cluster_interval

def completed_rows(root,scope,method,filename='scores.jsonl'):
 folder=root/'reports/analysis_round1'/scope
 if scope=='primary':folder=root/'reports/analysis_round1'
 rows=[]
 for p in sorted(folder.glob(method+'-*.json')):
  status=json.loads(p.read_text());result=root/'results/analysis_round1'/status.get('run_id','')/filename
  if status.get('status') in ('ok','completed_with_failures') and result.exists():rows.extend(map(json.loads,result.read_text().splitlines()))
 return rows

def paired(a,b,identity=lambda r:(r['family_id'],r['question_id']),score='score',operation='difference'):
 aa={identity(r):r for r in a if r.get(score) is not None};bb={identity(r):r for r in b if r.get(score) is not None};families=collections.defaultdict(list)
 for k in aa.keys()&bb.keys():families[k[0]].append(aa[k][score]*bb[k][score] if operation=='joint' else aa[k][score]-bb[k][score])
 return paired_cluster_interval(families)

def collect_axes(root):
 root=Path(root);questions={}
 for scope in ['','variants','incremental','controlled_babilong','seeds']:
  p=root/'manifests/analysis_round1'/scope/'evaluation.jsonl'
  if p.exists():questions.update({q['question_id']:q for q in map(json.loads,p.read_text().splitlines())})
 # Factual edits are counterbalanced: use the frozen construction ledger, not
 # the separate position diagnostic's fixed record index.
 construction=root/'manifests/analysis_round1/variants/construction.jsonl'
 edits={r['family_id']:r for r in map(json.loads,construction.read_text().splitlines()) if r.get('variant')=='factual_edit'}
 def identity(r):return r['family_id'],questions.get(r['question_id'],{}).get('paired_question_id',r['question_id'])
 def source_variant(r):return r['source_id'].split('--',1)[1] if '--' in r['source_id'] else 'original'
 contrasts=[];composition=[];maintenance=[];conditional=[]
 for method in ['ga','d2l','lift']:
  primary=completed_rows(root,'primary',method);variants=completed_rows(root,'variants',method);partitions=completed_rows(root,'partitions',method);incremental=completed_rows(root,'incremental',method)
  keep=lambda rows,c='P':[r for r in rows if r['condition']==c and r.get('variant')=='generation' and r.get('answer_type')=='value']
  base=keep(primary);var=keep(variants)
  comparisons=[('length_scaling','length32000','original'),('fact_load','load512','length32000'),('irrelevant_change','irrelevant_edit','original'),('identical_source_reencoding','identical_reencoding','original'),('position','position90','position10')]
  for axis,current,control in comparisons:
   aa=[r for r in var if source_variant(r)==current];bb=base if control=='original' else [r for r in var if source_variant(r)==control]
   if axis=='fact_load':
    aa=[r for r in aa if questions[r['question_id']]['probe_role']=='anchor'];bb=[r for r in bb if questions[r['question_id']]['probe_role']=='anchor']
   if axis=='position':aa=[r for r in aa if questions[r['question_id']]['record_index']==1];bb=[r for r in bb if questions[r['question_id']]['record_index']==1]
   contrasts.append({'axis':axis,'method':method,'contrast':current+' - '+control,'estimate':paired(aa,bb,identity)})
  edit=[r for r in var if source_variant(r)=='factual_edit'];changed=lambda r:questions[r['question_id']]['record_index']==edits[r['family_id']]['changed_record_index']
  contrasts.append({'axis':'sensitivity','method':method,'contrast':'joint_original_and_new_value_success','estimate':paired([r for r in edit if changed(r)],[r for r in base if changed(r)],identity,operation='joint')})
  contrasts.append({'axis':'sensitivity','method':method,'contrast':'unchanged_anchor_accuracy_change','estimate':paired([r for r in edit if not changed(r)],[r for r in base if not changed(r)],identity)})
  contrasts.append({'axis':'partition_robustness','method':method,'contrast':'shifted - native16K','estimate':paired(keep(partitions),[r for r in var if source_variant(r)=='length16384'],identity),'applicability':'native full-source LIFT has no external block partition' if method=='lift' else 'native GA/D2L boundary intervention'})
  para=[r for r in primary if r['condition']=='P' and r.get('variant')=='paraphrase' and r.get('answer_type')=='value']
  contrasts.append({'axis':'read_format_transfer','method':method,'contrast':'paraphrase - direct','estimate':paired(para,base,identity)})
  if method=='lift':
   for seed in [43,44]:
    repeat=keep(completed_rows(root,f'seeds/seed{seed}',method));contrasts.append({'axis':'optimizer_seed','method':method,'contrast':f'seed{seed} - seed42','estimate':paired(repeat,base+var,lambda r:(r['family_id'],r['question_id'])),'teacher_cache':'fixed source-specific QA; no teacher-generation variation inferred'})
  # Merger singleton controls use the same FP32 effective-operator PEFT port.
  merger_rows=[]
  for p in (root/f'reports/analysis_round1/composition/test/{method}').glob('*.json'):
   status=json.loads(p.read_text());f=root/'results/analysis_round1'/status.get('run_id','')/'composition_scores.jsonl'
   if status.get('status') in ('ok','completed_with_failures') and f.exists():merger_rows.extend(map(json.loads,f.read_text().splitlines()))
  single=[r for r in merger_rows if r['config']['rule']=='singleton' and r['answer_type']=='value'];groups=collections.defaultdict(list)
  for r in merger_rows:
   if r['config']['rule']!='singleton' and r['answer_type']=='value':groups[digest(r['config'])].append(r)
  for rows in groups.values():composition.append({'method':method,'config':rows[0]['config'],'contrast':'composed - isolated singleton port','estimate':paired(rows,single,score='exact_match'),'native_reader_scores_reported_separately':True})
  mr=completed_rows(root,'maintenance',method,'maintenance_scores.jsonl')
  for transition in ['append1','append2','append4','replace4']:
   aa=[r for r in mr if r['transition']==transition and r['mode']=='online' and r['answer_type']=='value'];bb=[r for r in mr if r['transition']==transition and r['mode']=='offline' and r['answer_type']=='value']
   maintenance.append({'method':method,'transition':transition,'contrast':'native_online - native_offline_fixed_blocks','estimate':paired(aa,bb,score='exact_match')})
   reference=[r for r in keep(incremental) if source_variant(r)==('replace_full4' if transition=='replace4' else 'append2')] if transition in ['append2','replace4'] else [r for r in var if source_variant(r)==('length16384' if transition=='append4' else 'block0')]
   left=[dict(r,score=r['exact_match']) for r in aa];maintenance.append({'method':method,'transition':transition,'contrast':'fixed_block_maintenance - native_full_recompute','estimate':paired(left,reference,identity),'tokenization':'Fixed-block and globally rebalanced whole-source procedures differ explicitly'})
  controlled=completed_rows(root,'controlled_babilong',method);groups=collections.defaultdict(list)
  for r in controlled:groups[(r['dataset'],r['condition'],r.get('placement'))].append(r)
  for (dataset,condition,placement),rows in groups.items():
   sourcegroups=collections.defaultdict(list)
   for r in rows:sourcegroups[r['source_id']].append(r)
   eligible=[];allfamilies=[]
   for values in sourcegroups.values():
    joint=[r for r in values if r.get('probe_role')=='joint'];atoms=[r for r in values if r.get('probe_role')=='atomic']
    if len(joint)!=1 or not atoms:continue
    atom_ok=all(r['score']==1 and r['resource_status']=='ok' for r in atoms);allfamilies.append((joint[0]['family_id'],atom_ok,joint[0]['score']))
    if atom_ok:eligible.append(joint[0]['score'])
   # Bootstrap entire families before conditioning; do not resample only the successes.
   interval=None
   if allfamilies and eligible:
    import random
    rng=random.Random(20261113);boot=[]
    for _ in range(10000):
     sample=rng.choices(allfamilies,k=len(allfamilies));den=sum(x[1] for x in sample)
     if den:boot.append(sum(x[2] for x in sample if x[1])/den)
    boot.sort()
    if boot:interval=[boot[int(.025*len(boot))],boot[min(len(boot)-1,int(.975*len(boot)))]]
   conditional.append({'method':method,'dataset':dataset,'condition':condition,'placement':placement,'completed_families':len(allfamilies),'all_atomic_correct_denominator':len(eligible),'joint_accuracy_given_all_atomic_correct':sum(eligible)/len(eligible) if eligible else None,'ci95':interval,'interpretation':'Descriptive conditional subset; not a causal integration estimate'})
  for task in ['qa1','qa2','qa3']:
   aa=[r for r in controlled if r.get('placement')=='across' and r.get('probe_role')=='joint' and r['condition']=='P' and r['dataset']=='babilong/'+task];bb=[r for r in controlled if r.get('placement')=='within' and r.get('probe_role')=='joint' and r['condition']=='P' and r['dataset']=='babilong/'+task]
   contrasts.append({'axis':'controlled_integration','method':method,'task':task,'contrast':'across - within','estimate':paired(aa,bb,identity)})
 costs={p.stem:json.loads(p.read_text()) for p in (root/'reports/analysis_round1/cost').glob('*.json')}
 return {'cross_axis_contrasts':contrasts,'composition':composition,'native_maintenance':maintenance,'atomic_conditional_integration':conditional,'cost_measurements':costs,'incomplete_cells':'Zero-family contrasts mean unavailable results, not zero effects.'}
