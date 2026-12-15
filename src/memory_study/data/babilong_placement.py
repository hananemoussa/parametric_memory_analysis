"""Local controlled relocation: unchanged facts, distractor bytes/order and token count."""
import math,re,random,bisect
from memory_study.core import digest

def extract_atoms(text,spans):
    atoms=[];hay=[];cursor=0
    for lo,hi in spans:
        # Carry one existing separator with the complete fact. No characters added.
        if hi<len(text) and text[hi].isspace():hi+=1
        hay.append(text[cursor:lo]);atoms.append(text[lo:hi]);cursor=hi
    hay.append(text[cursor:]);return atoms,''.join(hay)

def insert_atoms(hay,atoms,cuts):
    assert cuts==sorted(cuts)
    chunks=[];spans=[];cursor=0;length=0
    for atom,cut in zip(atoms,cuts):
        piece=hay[cursor:cut];chunks.append(piece);length+=len(piece)
        spans.append((length,length+len(atom.rstrip())));chunks.append(atom);length+=len(atom);cursor=cut
    chunks.append(hay[cursor:]);return ''.join(chunks),spans

def audit(tok,ctx_tok,text,spans,support):
    # Same whole-source tokenizer framing as the native GA and D2L writers.
    ga=tok(text,add_special_tokens=True,return_offsets_mapping=True)
    framed=ctx_tok.apply_chat_template([{'role':'system','content':''},{'role':'user','content':text.strip()}],tokenize=False,add_generation_prompt=True)
    start=framed.index(text.strip());trim=len(text)-len(text.lstrip());d2l=ctx_tok(framed,add_special_tokens=False,return_offsets_mapping=True)
    result={}
    for method,enc,maximum,shift in [('ga',ga,1024,0),('d2l',d2l,512,start-trim)]:
        width=math.ceil(len(enc.input_ids)/math.ceil(len(enc.input_ids)/maximum));chunks=[];intervals=[]
        for index in support:
            lo,hi=spans[index];indices=[j for j,(a,b) in enumerate(enc.offset_mapping) if b>lo+shift and a<hi+shift and b>a]
            assert indices;intervals.append([min(indices),max(indices)+1]);chunks.append(sorted({j//width for j in indices}))
        result[method]={'width':width,'support_chunks':chunks,'support_token_spans':intervals,'union_chunks':sorted({x for c in chunks for x in c}),'source_framed_tokens':len(enc.input_ids)}
    return result

def relocate(tok,ctx_tok,text,annotation,condition,max_trials=1500):
    atoms,hay=extract_atoms(text,annotation['fact_char_spans']);support=sorted(annotation['support_indices']);enc=tok(hay,add_special_tokens=False,return_offsets_mapping=True);target=len(tok.encode(text,add_special_tokens=False));n=len(enc.input_ids)
    boundaries=[m.end() for m in re.finditer(r'\s',hay)];rng=random.Random(int(digest([annotation['source_sha256'],condition])[:16],16))
    def cut_at(token):
        char=enc.offset_mapping[max(0,min(n-1,round(token)))][0];j=bisect.bisect_left(boundaries,char);return boundaries[min(j,len(boundaries)-1)]
    qa1_center=None
    for trial in range(max_trials):
        if condition=='within':
            center=rng.uniform(.2,.8)*n;first,last=support[0],support[-1]
            locations=[center*(i+1)/(first+1) if i<first else center if i<=last else center+(n-center)*(i-last)/(len(atoms)-last) for i in range(len(atoms))]
        else:
            # Spread supporting events; preserve semantic order of every intervening event.
            if len(support)>1:
                anchors=[(-1,.01*n)]+[(i,(.2+.6*k/(len(support)-1))*n) for k,i in enumerate(support)]+[(len(atoms),.99*n)]
                locations=[]
                for i in range(len(atoms)):
                    left,right=next((l,r) for l,r in zip(anchors,anchors[1:]) if l[0]<=i<=r[0]);locations.append(left[1]+(right[1]-left[1])*(i-left[0])/(right[0]-left[0])+rng.randint(-12,12))
            else:
                # qa1 has one supporting sentence: deliberately straddle a native boundary.
                count=math.ceil((target+1)/1024);width=math.ceil((target+1)/count);idx=support[0];prefix_cost=sum(len(tok.encode(atom,add_special_tokens=False)) for atom in atoms[:idx]);center=qa1_center if qa1_center is not None else rng.randrange(1,count)*width-prefix_cost-rng.randrange(3,18)
                locations=[center*(i+1)/(idx+1) if i<idx else center if i==idx else center+(n-center)*(i-idx)/(len(atoms)-idx) for i in range(len(atoms))]
        if condition=='across' and len(support)==1:
            locations=[x if i==support[0] else x+rng.randint(-30,30) for i,x in enumerate(locations)]
        cuts=sorted(cut_at(x) for x in locations);candidate,spans=insert_atoms(hay,atoms,cuts)
        length_ok=len(tok.encode(candidate,add_special_tokens=False))==target
        if not length_ok and not (condition=='across' and len(support)==1):continue
        coverage=audit(tok,ctx_tok,candidate,spans,support)
        if condition=='across' and len(support)==1:
            ga=coverage['ga'];dd=coverage['d2l'];lo,hi=ga['support_token_spans'][0];delta=dd['support_token_spans'][0][0]-lo;pairs=[]
            for g in range(ga['width'],ga['source_framed_tokens'],ga['width']):
                for d in range(dd['width'],dd['source_framed_tokens'],dd['width']):
                    plain_d=d-delta
                    if abs(g-plain_d)<=hi-lo-2:pairs.append((abs((g+plain_d)/2-(lo+hi)/2),(g+plain_d)/2))
            if pairs:
                desired=min(pairs)[1];qa1_center=center+desired-(lo+hi)/2+rng.uniform(-3,3)
            else:qa1_center=None
        if not length_ok:continue
        ok=all((len(v['union_chunks'])==1 if condition=='within' else len(v['union_chunks'])>1) for v in coverage.values())
        if not ok:continue
        assert len(candidate)==len(text)
        recovered=[];cursor=0
        for (lo,hi),atom in zip(spans,atoms):
            assert candidate[lo:lo+len(atom)]==atom;recovered.append(candidate[cursor:lo]);cursor=lo+len(atom)
        recovered.append(candidate[cursor:]);assert ''.join(recovered)==hay
        return candidate,{'status':'ok','condition':condition,'trials':trial+1,'original_tokens':target,'new_tokens':target,'distractor_sha256':digest(hay),'distractor_bytes_and_order_preserved':True,'all_fact_atoms_and_order_preserved':True,'fact_char_spans':spans,'native_writer_coverage':coverage}
    return None,{'status':'structural_exclusion','condition':condition,'trials':max_trials,'reason':'No exact-length placement satisfying both native writer boundary constraints in preregistered deterministic search'}

def atomic_probes(annotation):
    counters={};out=[]
    patterns=[('movement',r'^(\w+) (?:went back|went|journeyed|travelled|moved) to the (\w+)\.$','which location did {name} go to'),('acquisition',r'^(\w+) (?:picked up|got|grabbed|took) the (\w+)(?: there)?\.$','which object did {name} pick up'),('release',r'^(\w+) (?:discarded|dropped|put down|left) the (\w+)(?: there)?\.$','which object did {name} put down')]
    for i,fact in enumerate(annotation['facts']):
        match=None
        for kind,pattern,template in patterns:
            match=re.fullmatch(pattern,fact)
            if match:break
        if not match:raise ValueError('Unregistered atomic event grammar: '+fact)
        name,answer=match.groups();key=(name,kind);counters[key]=counters.get(key,0)+1
        if i in annotation['support_indices']:out.append({'support_index':i,'question':f'Considering the short person-and-object event statements in their listed order, in {name}\'s {kind} event number {counters[key]}, '+template.format(name=name)+'? Return only the one-word answer.','answer':answer,'evidence':fact,'event_kind':kind,'event_ordinal':counters[key]})
    assert len(out)==len(annotation['support_indices']);return out
