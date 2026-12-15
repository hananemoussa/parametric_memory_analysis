"""Seal independent 64-document annotation sets; evaluation never enters writing."""
import json,collections,shutil
from dataclasses import asdict
from pathlib import Path
from priority_v2_remaining_common import ROOT,BASE,freeze,shard,make_reads,tokenizer,rows
from memory_study.core import SourceEpisode,digest,write_json,file_hash,MemoryHandle
REP=ROOT/'reports/priority_v2_remaining';tok=tokenizer();training={};tasklist=[];review=[];counts=collections.Counter()
def qrow(s,ds,uid,question,answer,**extra):
 return dict(source_id=s['source_id'],family_id=s['family_id'],split='test',dataset=ds,question_id=uid,question=question,gold=answer,answers=[answer],answer_type='natural',annotation_status='automatic_human_review_pending',**extra)
def put(scope,ss,qq,seed_options):
 idx=sum(t['scope']==scope for t in tasklist);read=[];smap={s['source_id']:s for s in ss}
 for q in qq:
  rr=make_reads(tok,smap[q['source_id']],q,['B','P','C'])
  if q.get('recognition'):rr=[r for r in rr if r['variant']=='multiple_choice']
  read.extend(rr)
 cfg=shard(scope,idx,ss,qq,read)
 tasklist.append(dict(scope=scope,shard=idx,family_id=ss[0]['family_id'],worker=int(digest(ss[0]['family_id'])[:8],16)%16,lift_seeds=seed_options,config_sha256=file_hash(BASE/scope/'shards'/f'{idx:04d}'/'config.json')))
desired=[['multifieldqa','granularity'],['multifieldqa','edit'],['fictionalqa','edit']]
selected_counts={ds:(json.loads((REP/(ds+'-selection.json')).read_text())['counts'] if (REP/(ds+'-selection.json')).exists() else {'granularity':0,'edit':0}) for ds in ['multifieldqa','fictionalqa']}
ready=[(ds,c) for ds,c in desired if selected_counts[ds][c]==64]
write_json(REP/'eligibility_gate.json',{'ready':ready,'not_ready':[(ds,c,selected_counts[ds][c]) for ds,c in desired if (ds,c) not in ready],'minimum_documents':64},immutable=True)
assert ready,'No additional complete benchmark experiment; do not silently reduce sample size'
write_json(BASE/'cells.json',ready,immutable=True)
for ds in ['qasper','multifieldqa','fictionalqa']:
 if not any(cell[0]==ds for cell in ready):continue
 selected=json.loads((REP/(ds+'-selection.json')).read_text())
 pool=rows(BASE/(ds+'-candidates.jsonl'));assert selected['candidate_manifest_sha256']==file_hash(BASE/(ds+'-candidates.jsonl'))
 for component,indices in selected['selected_indices'].items():
  if [ds,component] not in json.loads((BASE/'cells.json').read_text()):continue
  assert len(indices)==64, 'A benchmark experiment must still have 64 documents'
  for i in indices:
   item=pool[i];s=item['source'];rec=json.loads((REP/'annotations'/ds/f'{i:04d}.json').read_text());assert rec['source_hash']==SourceEpisode(**s).source_hash
   x=rec['selected'][component];review.append(dict(dataset=ds,component=component,source_id=s['source_id'],annotation=x,source_text=s['text'],human_review_status='pending'))
   if component=='granularity':
    training[s['source_id']]=s;uid=s['source_id']+'--r2-granularity'
    q=qrow(s,ds,uid,x['question'],x['fine_answer'],study_task='granularity_v2',axis_item_id=uid,version='original',hierarchy=x['hierarchy'],coarse_answer=x['coarse_answer'],fine_aliases=x.get('fine_aliases',[]),evidence=x['evidence'])
    qs=[q]
    for level in ['broad','close']:
     opts=[x['fine_answer']]+x[level+'_distractors'];opts=sorted(opts,key=lambda z:digest([uid,level,z]));qs.append(q|dict(question_id=uid+'--'+level,recognition=level,options=opts,target_idx=opts.index(x['fine_answer'])))
    put('granularity',[s],qs,[42])
    old=ROOT/'artifacts/lift_handles'/f'{s["source_id"]}.json'
    if old.exists():
     record=json.loads(old.read_text());h=MemoryHandle(**record['handle']);assert h.source_hash==SourceEpisode(**s).source_hash;h.verify();write_json(ROOT/'artifacts/priority_v2_remaining/lift_handles/seed42'/old.name,record,immutable=True)
   else:
    orig=asdict(SourceEpisode(s['source_id']+'--r2-original',s['family_id'],'test',s['title'],s['text']));edit=asdict(SourceEpisode(s['source_id']+'--r2-edit1',s['family_id'],'test',s['title'],s['text'].replace(x['old'],x['new'])));repeat=asdict(SourceEpisode(s['source_id']+'--r2-repeat',s['family_id'],'test',s['title'],s['text']))
    assert orig['text']!=edit['text'] and orig['text']==repeat['text'];training[orig['source_id']]=orig;training[edit['source_id']]=edit;qs=[]
    for version,v in [('original',orig),('edited',edit),('repeat',repeat)]:
     base=s['source_id']+'--r2-edit';qs.append(qrow(v,ds,base+'--target--'+version,x['question'],x['new_answer'] if version=='edited' else x['old_answer'],study_task='single_fact_edit_v2',axis_item_id=base,question_role='target',version=version,old_answer=x['old_answer'],new_answer=x['new_answer'],edit_old=x['old'],edit_new=x['new']))
     for j,u in enumerate(x['unchanged']):qs.append(qrow(v,ds,base+'--unchanged'+str(j)+'--'+version,u['question'],u['answer'],study_task='single_fact_edit_v2',axis_item_id=base,question_role='unchanged'+str(j),version=version,evidence=u['evidence']))
    put('edits',[orig,edit,repeat],qs,[42,43,44])
   counts[ds,component]+=1
freeze(BASE/'sources.jsonl',list(training.values()));freeze(BASE/'tasks.jsonl',tasklist);freeze(BASE/'review_items.jsonl',review)
write_json(REP/'sealed.json',{'status':'sealed','counts':{ds:{c:counts[ds,c] for c in ['granularity','edit']} for ds in ['qasper','multifieldqa','fictionalqa']},'source_count':len(training),'tasks':len(tasklist),'human_review':'pending; all results provisional','source_manifest_sha256':file_hash(BASE/'sources.jsonl'),'task_manifest_sha256':file_hash(BASE/'tasks.jsonl')},immutable=True)
print('SEALED',len(tasklist),'tasks',len(training),'source-only teacher/training sources')
