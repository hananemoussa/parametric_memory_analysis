"""Local controlled variants; official PG19 text and fixed random record grammar."""
from memory_study.core import digest

def exact_tail(tok,body,tail,target):
    """Trim distractors only, retaining complete facts and a composable newline boundary."""
    candidate=body+tail
    enc=tok(candidate,add_special_tokens=False,return_offsets_mapping=True)
    if len(enc.input_ids)<target:raise ValueError('Insufficient disjoint distractor text')
    for index in range(target-3,min(target+3,len(enc.input_ids))):
        cut=enc.offset_mapping[index][1]
        if cut<len(body):continue
        text=candidate[:cut]+'\n'
        if len(tok.encode(text,add_special_tokens=False))==target:return text
    raise ValueError('No exact token-safe tail cut')

def build_block(tok,hay,records,target):
    if any(r['key'] in hay for r in records):raise ValueError('Key collision with distractors')
    ids=tok.encode(hay,add_special_tokens=False)
    cost=sum(len(tok.encode(r['sentence'],add_special_tokens=False))+3 for r in records)
    each=(target-cost-128)//len(records)
    if each<1:raise ValueError('Complete facts do not fit')
    parts=[' \n'];cursor=0
    for r in records:
        parts.extend([tok.decode(ids[cursor:cursor+each],skip_special_tokens=False),'\n',r['sentence'],'\n']);cursor+=each
    body=''.join(parts)
    text=exact_tail(tok,body,tok.decode(ids[cursor:],skip_special_tokens=False),target)
    assert all(text.count(r['sentence'])==1 for r in records)
    return text

def positions(tok,text,records):
    offsets=tok(text,add_special_tokens=False,return_offsets_mapping=True).offset_mapping;rows=[]
    for i,r in enumerate(records):
        assert text.count(r['sentence'])==1
        start=text.index(r['sentence']);end=start+len(r['sentence']);indices=[j for j,(a,b) in enumerate(offsets) if b>start and a<end]
        rows.append({'record_index':i,'key':r['key'],'char_start':start,'char_end':end,'token_start':min(indices),'token_end':max(indices)+1,'relative_position':min(indices)/len(offsets),'position_band':min(4,int(5*min(indices)/len(offsets)))})
    return rows

def questions(sid,family,records,indices,role='anchor'):
    rows=[]
    for index in indices:
        r=records[index]
        for kind in ['category','value']:
            q=f'What category is assigned to registry entry {r["key"]}?' if kind=='category' else f'What is the complete assigned value for registry entry {r["key"]}?'
            global_index=index+(int(sid.rsplit('--block',1)[1])*8 if '--block' in sid else 0)
            rows.append({'global_record_index':global_index,'source_id':sid,'family_id':family,'split':'test','question_id':f'{sid}-r{index}-{kind}','paired_question_id':f'{family}-r{global_index}-{kind}','question':q,'answer_type':kind,'gold':r[kind],'answers':[r[kind]],'evidence':r['sentence'],'record_index':index,'probe_role':role,'dataset':'synthetic','max_new_tokens':64})
    return rows

def build_at_positions(tok,hay,records,fractions,target):
    """Place complete records at fixed relative offsets, filling only with disjoint text."""
    ids=tok.encode(hay,add_special_tokens=False);cursor=0;body=' \n'
    for record,fraction in sorted(zip(records,fractions),key=lambda pair:pair[1]):
        want=round(target*fraction);current=len(tok.encode(body,add_special_tokens=False));take=want-current-1
        if take<0:raise ValueError('Requested fact positions overlap')
        if cursor+take>len(ids):raise ValueError('Insufficient haystack')
        body+=tok.decode(ids[cursor:cursor+take],skip_special_tokens=False)+'\n'+record['sentence']+'\n';cursor+=take
    return exact_tail(tok,body,tok.decode(ids[cursor:],skip_special_tokens=False),target)
