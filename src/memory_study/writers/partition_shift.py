"""Declared writer-boundary intervention; source bytes and native neural calls fixed."""
import contextlib,math
import torch
from memory_study.core import SourceEpisode
from memory_study.writers.ga_sequential import balanced_layout

def shifted_offsets(length,width):
    cuts=[0,min(length,max(1,width//2))]
    while cuts[-1]<length:cuts.append(min(length,cuts[-1]+width))
    return list(zip(cuts,cuts[1:]))

def encode_ga_shifted(model,tokenizer,source,seed=42,max_window=1024):
    assert type(source) is SourceEpisode
    torch.manual_seed(seed);torch.cuda.manual_seed_all(seed);encoded=tokenizer(source.text,return_tensors='pt');ids=encoded.input_ids;original=balanced_layout(ids.shape[-1],max_window);width=original['window_size'];offsets=shifted_offsets(ids.shape[-1],width)
    padded=torch.full((1,len(offsets),width),tokenizer.pad_token_id,dtype=ids.dtype,device=model.device);masks=torch.zeros_like(padded)
    for i,(start,end) in enumerate(offsets):padded[0,i,:end-start]=ids[0,start:end].to(model.device);masks[0,i,:end-start]=1
    assert torch.equal(padded[masks.bool()].cpu(),ids.flatten())
    with torch.inference_mode():
        outputs=model(input_ids=padded,attention_mask=masks,output_hidden_states=True);rng={'cpu':torch.get_rng_state(),'cuda':torch.cuda.get_rng_state(model.device).cpu()};exported=model.to_lora_weights(outputs.hidden_states,masks,return_outer_product=True)
    stats={name:v['outer_product'] for name,v in exported.items()};weights={name:{k:v[k] for k in ('lora_a','lora_b')} for name,v in exported.items()};coverage={'policy':'half_native_window_boundary_shift','source_token_ids':ids[0].tolist(),'source_tokens_without_special':len(tokenizer.encode(source.text,add_special_tokens=False)),'writer_tokens_including_special':ids.numel(),'window_size':width,'num_chunks':len(offsets),'offsets':offsets,'attention_mask':masks.cpu().tolist(),'all_native_tokens_covered_once':True,'baseline_layout':original,'edge_policy':'Partial first and last chunks; their count/storage effects reported'}
    return weights,stats,rng,coverage

def preprocess_d2l_shifted(source,tokenizer):
    assert type(source) is SourceEpisode
    from ctx_to_lora.data.processing import tokenize_ctx_text,split_too_long_ctx
    from ctx_to_lora.data.collator import generation_collator
    from ctx_to_lora.data.definitions import CTX_AFFIXES
    from memory_study.writers.d2l import BASE
    ids=tokenize_ctx_text({'context':[source.text]},tokenizer)['ctx_ids'][0];baseline=split_too_long_ctx({'ctx_ids':ids},BASE,None,512,-1,None,False)['ctx_ids'];width=math.ceil(len(ids)/len(baseline));offsets=shifted_offsets(len(ids),width);prefix=CTX_AFFIXES[BASE]['prefix'];suffix=CTX_AFFIXES[BASE]['suffix'];chunks=[];restored=[]
    for i,(start,end) in enumerate(offsets):
        part=ids[start:end];restored.extend(part);chunks.append((prefix if i>0 else [])+part+(suffix if i<len(offsets)-1 else []))
    assert restored==ids
    batch=generation_collator([{'input_ids':[tokenizer.bos_token_id,tokenizer.eos_token_id],'labels':torch.tensor([-100,0]),'ctx_ids':chunks}],tokenizer);fields={k:batch[k] for k in ['ctx_ids','ctx_attn_mask','n_ctx_chunks']}
    return fields,{'policy':'half_native_window_boundary_shift','native_token_ids':ids,'chunk_token_ids':chunks,'chunk_post_affix_lengths':[len(c) for c in chunks],'n_chunks':len(chunks),'offsets':offsets,'all_native_tokens_covered_once':True,'baseline_chunk_count':len(baseline),'baseline_balanced_width':width,'edge_policy':'Partial first/last chunks; unchanged official affixes/collator; extra allocated rank reported'}
