"""Freeze automatically screened local question/edit derivatives; disclose exclusions."""
import json,collections
from six_axis_common import *
def main():
 tok=tokenizer();ss,qq=originals();qmap=collections.defaultdict(list)
 for q in qq:qmap[q['source_id']].append(q)
 units=[];new=[];excluded=[];fact_candidates=[]
 for s in ss:
  r=json.loads((ROOT/'reports/six_axis/annotations'/f'{s["source_id"]}.json').read_text())
  if r['status']!='screened':excluded.append({'source_id':s['source_id'],'component':'all_derivatives','reason':r.get('reason')});continue
  assert r['source_hash']==digest(s['text']);p=r['proposal'];v=r['review_result'];ds=qmap[s['source_id']][0]['dataset'];qs=[]
  mc={x['question_id']:x['distractors'] for x in p.get('mc',[]) if x['question_id'] in v.get('mc_ok',[])}
  for q in qmap[s['source_id']]:
   if q['question_id'] not in v.get('support_ok',[]):
    excluded.append({'source_id':s['source_id'],'component':'supported_subset','question_id':q['question_id'],'reason':'automatic source support not approved; original result retained'});continue
   nq=q|dict(study_task='matched_readout',source_support='automatic_screen_passed_human_pending')
   if not nq.get('options') and q['question_id'] in mc:
    options=[q['gold']]+mc[q['question_id']]
    if len(options)!=4 or len(set(x.casefold() for x in options))!=4:continue
    options=sorted(options,key=lambda x:digest([q['question_id'],x]));nq.update(options=options,target_idx=options.index(q['gold']),choices_origin='locally constructed Qwen72B, separately screened')
   qs.append(nq)
  for i in v.get('granularity_ok',[]):
   if not isinstance(i,int) or not 0<=i<len(p.get('granularity',[])):continue
   pair=p['granularity'][i]
   for level,q in pair.items():
    nq=dict(source_id=s['source_id'],family_id=s['family_id'],split='test',dataset=ds,question_id=s['source_id']+f'--granularity{i}-{level}',question=q['question'],gold=q['answer'],answers=[q['answer']],evidence=q['evidence'],answer_type='natural',study_task='granularity',probe=level,pair_id=s['source_id']+f'--pair{i}',annotation_status='automatic_screen_human_pending')
    qs.append(nq)
    if level=='fine' and i in v.get('factload_ok',[]):fact_candidates.append((s,nq))
  edits=p.get('edits') or [];valid=v.get('edits_ok') is True and len(edits)==3
  if valid:
   for i,e in enumerate(edits):
    if e.get('benchmark_question_id') not in {q['question_id'] for q in qs}:
     qs.append(dict(source_id=s['source_id'],family_id=s['family_id'],split='test',dataset=ds,question_id=s['source_id']+f'--editprobe{i}',question=e['question'],gold=e['old_answer'],answers=[e['old_answer']],answer_type='natural',study_task='sensitivity',probe='fact',edit_index=i))
  if qs:units.append((s,[q|dict(version='original',changed=False) for q in qs]))
  else:excluded.append({'source_id':s['source_id'],'component':'questions','reason':'no approved questions'})
  if valid:
   for n in [1,2,3]:
    txt=s['text']
    for e in edits[:n]:txt=txt.replace(e['old'],e['new'])
    vs=source_variant(s,'edit'+str(n),txt);new.append(vs);vq=[]
    for q in qs:
     # Granularity is a separate intervention; do not assume its answers remain valid after editing.
     if q['study_task']=='granularity':continue
     match=next((e for i,e in enumerate(edits[:n]) if e.get('benchmark_question_id')==q['question_id'] or q.get('edit_index')==i),None)
     nq=q|dict(source_id=vs['source_id'],question_id=q['question_id']+'--edit'+str(n),paired_question_id=q['question_id'],version='edit'+str(n),study_task='sensitivity',changed=bool(match),old_gold=q['gold'])
     if match:nq.update(gold=match['new_answer'],answers=[match['new_answer']]);nq.pop('options',None);nq.pop('target_idx',None)
     vq.append(nq)
    units.append((vs,vq))
  else:excluded.append({'source_id':s['source_id'],'component':'edits','reason':v.get('reasons','not approved')})
  ie=p.get('irrelevant_edit')
  if ie and v.get('irrelevant_ok') is True and qs:
   vs=source_variant(s,'irrelevant',s['text'].replace(ie['old'],ie['new']));new.append(vs)
   units.append((vs,[q|dict(source_id=vs['source_id'],question_id=q['question_id']+'--irrelevant',paired_question_id=q['question_id'],version='irrelevant',study_task='sensitivity',changed=False) for q in qs if q['study_task']!='granularity']))
 for i,(s,qs) in enumerate(units):shard('derived',i,[s],qs,sum([make_reads(tok,s,q) for q in qs],[]))
 # Capacity: number of independently queried evidence passages at fixed source length.
 # These are verbatim benchmark passages, not generated facts or identifier contexts.
 loads=[]
 for ds in ['qasper','multifieldqa','fictionalqa']:
  eligible=[(s,q) for s,q in fact_candidates if q['dataset']==ds and q['evidence'] in s['text']]
  bysource={s['source_id']:(s,q) for s,q in eligible};eligible=list(bysource.values())
  if len(eligible)<4:excluded.append({'component':'factload','dataset':ds,'reason':'fewer than four supported distinct documents'});continue
  for s,q in eligible:
   others=sorted([(t,r) for t,r in eligible if t['source_id']!=s['source_id']],key=lambda x:digest([s['source_id'],x[0]['source_id']]))[:3]
   chosen=[(s,q)]+others
   # Same irrelevant book filler is shared across load conditions; source length fixed.
   h=json.loads((ROOT/'manifests/analysis_round1/haystacks_extended.json').read_text())['families'];h=list(h.values()) if isinstance(h,dict) else h
   row=h[int(digest(s['source_id'])[:8],16)%64];path=row if isinstance(row,str) else row.get('path') or row.get('haystack_path');book=tok.encode(Path(path).read_text(),add_special_tokens=False)
   for count in [1,2,4]:
    evidence='\n\n'.join(r['evidence'] for t,r in chosen[:count]);length=len(tok.encode(evidence,add_special_tokens=False))
    if length>12000:excluded.append({'component':'factload','source_id':s['source_id'],'count':count,'reason':'complete evidence exceeds fixed budget'});continue
    text=evidence+'\n\n'+tok.decode(book[:16384-length-4],skip_special_tokens=False);vs=source_variant(s,'factload'+str(count),text);new.append(vs)
    vq=[r|dict(source_id=vs['source_id'],family_id=s['family_id'],question_id=vs['source_id']+'--'+r['question_id'],study_task='factload',probe='target' if j==0 else 'added',queried_fact_count=count,version=str(count)) for j,(t,r) in enumerate(chosen[:count])]
    loads.append((vs,vq))
 for i,(s,qs) in enumerate(loads):shard('factload',i,[s],qs,sum([make_reads(tok,s,q) for q in qs],[]))
 freeze(BASE/'derived_sources.jsonl',new)
 # Existing source-only manifest is extended once before native teacher preparation.
 sourcefile=BASE/'sources.jsonl';base=rows(sourcefile);seen={s['source_id']:s for s in base}
 for s in new:
  if s['source_id'] in seen:assert seen[s['source_id']]==s
  else:base.append(s);seen[s['source_id']]=s
 sourcefile.write_text(''.join(json.dumps(s,sort_keys=True,ensure_ascii=False)+'\n' for s in base))
 write_json(BASE/'derived_counts.json',dict(derived=len(units),factload=len(loads),new_sources=len(new),exclusions=excluded,review_status='automatic two-pass screening only; human review pending; no prediction-based selection'),immutable=True)
 print('Derived shards',len(units),'factload',len(loads),'exclusions',len(excluded),flush=True)
if __name__=='__main__':main()
