"""Prepare all64 paired source families, with immutable source-only writer manifests."""
import json,random,re,collections
from dataclasses import asdict
from pathlib import Path
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.data.fixtures import make_records
from memory_study.data.round_variants import build_block,positions,questions,exact_tail,build_at_positions
root=Path(__file__).resolve().parents[1];base=root/'manifests/analysis_round1';out=base/'variants';out.mkdir(parents=True,exist_ok=True)
prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
original={s['source_id']:s for s in map(json.loads,(base/'sources.jsonl').read_text().splitlines()) if s['source_id'].startswith('round1-synthetic-')}
construction={r['source_id']:r for r in map(json.loads,(base/'construction.jsonl').read_text().splitlines()) if r['source_id'] in original}
extension={r['source_id']:r for r in json.loads((base/'haystacks_extended.json').read_text())['families']}
ss=[];qs=[];ledger=[];anchors=[1,5,9,13,17,21,25,29]
def add(family,name,text,records,indices,extra=None):
    sid=family+'--'+name;source=SourceEpisode(sid,family,'test',family,text)
    ss.append(asdict(source));qs.extend(questions(sid,family,records,indices))
    ledger.append({'source_id':sid,'family_id':family,'variant':name,'source_sha256':source.source_hash,'source_tokens':len(tok.encode(text,add_special_tokens=False)),'record_count':len(records),'record_positions':positions(tok,text,records),'construction':'our controlled derivative, not unmodified official RULER','base_source_sha256':digest(original[family]['text']),**(extra or {})})
    return sid
for family,source in original.items():
    index=int(family.rsplit('-',1)[1]);records=make_records(20261113+100000+index,512);r32=records[:32];hay=Path(construction[family]['haystack_path']).read_text();long_hay=Path(extension[family]['path']).read_text()
    # Original4K source is reused by reference for the length baseline.
    ledger.append({'source_id':family,'family_id':family,'variant':'length4096','reuse_primary':True,'source_tokens':4096,'record_positions':construction[family]['record_positions']})
    # One suffix replacement, with the selected anchor counterbalanced over families.
    changed=anchors[index%8];rng=random.Random(digest([family,'replacement']));suffix=f'{rng.randrange(1000000):06d}'
    while suffix in {r['suffix'] for r in records}:suffix=f'{rng.randrange(1000000):06d}'
    edited=[dict(r) for r in r32];old=edited[changed]['value'];edited[changed].update(suffix=suffix,value=edited[changed]['category']+'-'+suffix);edited[changed]['sentence']=edited[changed]['sentence'].replace(old,edited[changed]['value'])
    text=source['text'].replace(r32[changed]['sentence'],edited[changed]['sentence']);add(family,'factual_edit',text,edited,anchors,{'changed_record_index':changed,'old_value':old,'new_value':edited[changed]['value'],'token_delta':len(tok.encode(text,add_special_tokens=False))-4096})
    # Alter a sentence in the initial distractor segment; every fact byte remains fixed.
    end=source['text'].index(r32[0]['sentence']);prefix=source['text'][:end];word=re.search(r'\b[A-Za-z]{3,}\b',prefix)
    if not word:raise ValueError('No eligible distractor word')
    replacement='unremarkable' if word.group().lower()!='unremarkable' else 'ordinary';text=source['text'][:word.start()]+replacement+source['text'][word.end():]
    add(family,'irrelevant_edit',text,r32,anchors,{'changed_char_start':word.start(),'old_distractor_word':word.group(),'new_distractor_word':replacement,'token_delta':len(tok.encode(text,add_special_tokens=False))-4096})
    add(family,'identical_reencoding',source['text'],r32,anchors,{'identical_writer_text_and_title':True,'fresh_write_identity':True,'seed':42})
    # The16K source is literally four independently encodable4K blocks.
    hids=tok.encode(hay,add_special_tokens=False);blocks=[]
    for b in range(4):
        h=tok.decode(hids[b*8192:(b+1)*8192],skip_special_tokens=False);block=build_at_positions(tok,h,r32[b*8:(b+1)*8],[.025+.125*j for j in range(8)],4096);blocks.append(block)
        add(family,f'block{b}',block,r32[b*8:(b+1)*8],[1,5],{'block_index':b,'global_record_indices':list(range(b*8,(b+1)*8)),'haystack_token_span':[b*8192,(b+1)*8192]})
    full=''.join(blocks);assert len(tok.encode(full,add_special_tokens=False))==16384
    assert tok.encode(full,add_special_tokens=False)==sum([tok.encode(b,add_special_tokens=False) for b in blocks],[])
    add(family,'length16384',full,r32,anchors,{'literal_concatenated_blocks':True})
    # Other lengths preserve the same facts; positions/bands are recorded for auditing.
    for length in [32000,64000,128000]:
        fractions=[r['relative_position'] for r in construction[family]['record_positions']]
        text=build_at_positions(tok,long_hay if length>32000 else hay,r32,fractions,length)
        sid=add(family,f'length{length}',text,r32,anchors,{'haystack_path':extension[family]['path'] if length>32000 else construction[family]['haystack_path'],'uses_official_training_extension':length>32000})
        if length==32000:
            uniform=random.Random(digest([family,'uniform-load',32])).sample([i for i in range(32) if i not in anchors],16);qs.extend(questions(sid,family,r32,uniform,'uniform'))
    for load in [128,512]:
        rr=records[:load];fractions=[r['relative_position'] for r in construction[family]['record_positions']]
        extras_per_gap=(load-32)//32;extra_positions=[]
        for j in range(32):
            stop=fractions[j+1] if j<31 else .995
            extra_positions.extend(fractions[j]+(stop-fractions[j])*k/(extras_per_gap+1) for k in range(1,extras_per_gap+1))
        text=build_at_positions(tok,hay,rr,fractions+extra_positions,32000);sid=add(family,f'load{load}',text,rr,anchors)
        uniform=random.Random(digest([family,'uniform-load',load])).sample([i for i in range(load) if i not in anchors],16);qs.extend(questions(sid,family,rr,uniform,'uniform'))
    # Position intervention moves only one anchor; other fact ordering stays fixed.
    anchor=1;sentence=r32[anchor]['sentence'];without=full.replace(sentence,'',1)
    for fraction in [.1,.5,.9]:
        offsets=tok(without,add_special_tokens=False,return_offsets_mapping=True).offset_mapping;cut=offsets[int(16384*fraction)][0]
        # Keep insertion out of every other fact sentence.
        for r in r32:
            if r is r32[anchor]:continue
            start=without.index(r['sentence']);stop=start+len(r['sentence'])
            if start<cut<stop:cut=stop
        body=without[:cut]+'\n'+sentence+'\n'+without[cut:]
        last=max(body.index(r['sentence'])+len(r['sentence']) for r in r32)
        text=exact_tail(tok,body[:last],body[last:]+tok.decode(hids[40000:41024]),16384)
        add(family,f'position{int(fraction*100)}',text,r32,anchors,{'moved_record_index':anchor,'target_position':fraction})
    print(family,'prepared',flush=True)
def freeze(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True);content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
    if path.exists():assert path.read_text()==content,path
    else:tmp=path.with_suffix('.tmp');tmp.write_text(content);tmp.replace(path)
freeze(out/'sources.jsonl',ss);freeze(out/'evaluation.jsonl',qs);freeze(out/'construction.jsonl',ledger)
# Pair adjacent families and identical intervention for wrong-memory control.
shards=[]
for i in range(0,64,2):
    families=[f'round1-synthetic-{j:03d}' for j in [i,i+1]];selected=[s for s in ss if s['family_id'] in families];ids={s['source_id'] for s in selected};path=out/'shards'/f'{i//2:03d}'
    freeze(path/'sources.jsonl',selected);freeze(path/'evaluation.jsonl',[q for q in qs if q['source_id'] in ids]);wrong={s['source_id']:s['source_id'].replace(s['family_id'],families[1] if s['family_id']==families[0] else families[0]) for s in selected};write_json(path/'wrong_sources.json',wrong,immutable=True)
    shards.append({'index':i//2,'families':families,'sources':len(selected),'path':str(path)})
write_json(out/'shards.json',shards,immutable=True)
write_json(out/'selection.json',{'families':64,'sources':len(ss),'questions':len(qs),'variant_counts':dict(collections.Counter(x['variant'] for x in ledger)),'source_hash':file_hash(out/'sources.jsonl'),'eval_hash':file_hash(out/'evaluation.jsonl'),'test_scores_accessed':False,'missing_axes':['incremental appended sources','partition policies','BABILong controlled placement','preservation','RepoQA','EntiGraph']},immutable=True)
print('SEALED',len(ss),len(qs),flush=True)
