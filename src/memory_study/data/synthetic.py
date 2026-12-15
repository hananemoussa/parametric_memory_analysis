"""Token-exact development record sources with pinned PG-19 distractors."""
from memory_study.core import SourceEpisode,digest
from memory_study.data.fixtures import make_records

def assemble_records(tokenizer,haystack,seed,source_id,target_tokens=4096):
    records=make_records(seed,32)
    if any(r['key'] in haystack for r in records):raise ValueError('Random key occurs in distractor source')
    hay=tokenizer.encode(haystack,add_special_tokens=False)
    if len(hay)<target_tokens*2:raise ValueError('Insufficient disjoint book allocation')
    # Leave a trailing distractor reserve so exact-length adjustment never cuts facts.
    fact_cost=sum(len(tokenizer.encode(r['sentence'],add_special_tokens=False))+3 for r in records)
    block=max(1,(target_tokens-fact_cost-128)//32)
    if fact_cost+128>=target_tokens:raise ValueError('Whole records do not fit requested source')
    parts=[];cursor=0;segments=[]
    for i,r in enumerate(records):
        start=cursor;cursor+=block;text=tokenizer.decode(hay[start:cursor],skip_special_tokens=False)
        parts.extend([text,'\n',r['sentence'],'\n'])
        segments.append({'record_index':i,'book_token_start':start,'book_token_end':cursor})
    body=''.join(parts)
    if len(tokenizer.encode(body,add_special_tokens=False))>=target_tokens:raise ValueError('Whole-fact body exceeds budget')
    tail=tokenizer.decode(hay[cursor:cursor+target_tokens],skip_special_tokens=False)
    candidate=body+tail;encoded=tokenizer(candidate,add_special_tokens=False,return_offsets_mapping=True)
    if len(encoded.input_ids)<target_tokens:raise ValueError('Haystack tail too short')
    cut=encoded.offset_mapping[target_tokens-1][1]
    text=candidate[:cut]
    if len(text)<len(body) or len(tokenizer.encode(text,add_special_tokens=False))!=target_tokens:raise ValueError('Exact token round-trip failed')
    offsets=tokenizer(text,add_special_tokens=False,return_offsets_mapping=True).offset_mapping
    positions=[]
    for i,r in enumerate(records):
        assert text.count(r['sentence'])==1
        start=text.index(r['sentence']);end=start+len(r['sentence'])
        token_indices=[j for j,(a,b) in enumerate(offsets) if b>start and a<end]
        positions.append({'record_index':i,'char_start':start,'char_end':end,'token_start':min(token_indices),'token_end':max(token_indices)+1,'relative_position':min(token_indices)/target_tokens})
    source=SourceEpisode(source_id,source_id,'dev',source_id,text)
    # Fixed source-independent positions; all 32 records remain indistinguishable to writer.
    queried=(1,5,9,13,17,21,25,29)
    evaluation=[]
    for index in queried:
        r=records[index]
        for kind in ['category','value']:
            q=f'What category is assigned to registry entry {r["key"]}?' if kind=='category' else f'What is the complete assigned value for registry entry {r["key"]}?'
            evaluation.append({'source_id':source_id,'family_id':source_id,'split':'dev','question_id':f'{source_id}-r{index}-{kind}','question':q,'answer_type':kind,'gold':r[kind],'evidence':r['sentence'],'record_index':index})
    ledger={'construction':'controlled RULER-derived record recall; not unmodified RULER','source_tokens_without_special':target_tokens,'writer_tokens_with_special':len(tokenizer.encode(text)),'records':32,'queried_records':list(queried),'seed':seed,'book_segments':segments,'tail_book_token_start':cursor,'tail_decoded_chars_used':len(text)-len(body),'book_token_allocation_end_upper_bound':cursor+target_tokens,'record_positions':positions,'source_sha256':source.source_hash}
    return source,evaluation,ledger
