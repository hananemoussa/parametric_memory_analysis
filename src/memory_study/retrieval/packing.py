"""Local packing accelerator, preserving the original prefix-by-prefix decision exactly."""
def pack_batched(ranked,source_ids,tokenizer,budget):
    used=set();pieces=[];manifest=[]
    for c in ranked:
        remaining=[i for i in range(c.start,c.end) if i not in used]
        spans=[]
        for i in remaining:
            if not spans or i!=spans[-1][-1]+1:spans.append([])
            spans[-1].append(i)
        for span in spans:
            prefix_ids=[source_ids[span[0]:span[k]+1] for k in range(len(span))]
            decoded=tokenizer.batch_decode(prefix_ids,skip_special_tokens=False)
            options=[f'[tokens {span[0]}:{span[k]+1}]\n'+text for k,text in enumerate(decoded)]
            candidates=['\n\n'.join(pieces+[text]) for text in options]
            counts=[len(ids) for ids in tokenizer(candidates,add_special_tokens=False)['input_ids']]
            # Stop at the first over-budget prefix, just as the original loop does.
            count=next((i for i,n in enumerate(counts) if n>budget),len(span))
            if count:
                chosen=span[:count];pieces.append(options[count-1]);used.update(chosen)
                manifest.append({'chunk_id':c.chunk_id,'start':chosen[0],'end':chosen[-1]+1,'partial':count<len(span)})
            if count<len(span):return '\n\n'.join(pieces),manifest
    return '\n\n'.join(pieces),manifest
