from collections import Counter
from dataclasses import dataclass
import math,re
@dataclass(frozen=True)
class Chunk:
    chunk_id:str
    start:int
    end:int
    text:str

def chunks(token_ids,tokenizer,size=512,overlap=64):
    if not 0<=overlap<size:raise ValueError('Invalid overlap')
    result=[]
    for start in range(0,len(token_ids),size-overlap):
        end=min(start+size,len(token_ids));result.append(Chunk(f'{start:09d}',start,end,tokenizer.decode(token_ids[start:end],skip_special_tokens=False)))
        if end==len(token_ids):break
    return result

def lexical(text):return re.findall(r'\w+',text.lower(),flags=re.UNICODE)

class BM25:
    def __init__(self,chunks,k1=1.2,b=.75):
        self.chunks=chunks;self.counts=[Counter(lexical(c.text)) for c in chunks];self.k1=k1;self.b=b
        self.lengths=[sum(c.values()) for c in self.counts];self.average=sum(self.lengths)/len(chunks) if chunks else 1
        self.df=Counter(t for c in self.counts for t in c)
    def search(self,question):
        query=set(lexical(question));scored=[]
        for chunk,counts,length in zip(self.chunks,self.counts,self.lengths):
            score=0
            for token in query:
                tf=counts[token];df=self.df[token]
                if tf:score+=math.log(1+(len(self.chunks)-df+.5)/(df+.5))*tf*(self.k1+1)/(tf+self.k1*(1-self.b+self.b*length/(self.average or 1)))
            scored.append((score,chunk))
        return [c for _,c in sorted(scored,key=lambda x:(-x[0],x[1].chunk_id))]

def pack(ranked,source_ids,tokenizer,budget):
    """Offset deduplication; budget includes headers; R/H share returned evidence."""
    used=set();pieces=[];manifest=[]
    for c in ranked:
        remaining=[i for i in range(c.start,c.end) if i not in used]
        if not remaining:continue
        # Split into contiguous spans rather than joining across already-used gaps.
        spans=[]
        for i in remaining:
            if not spans or i!=spans[-1][-1]+1:spans.append([])
            spans[-1].append(i)
        for span in spans:
            chosen=[]
            for i in span:
                candidate=chosen+[i]
                text=f'[tokens {candidate[0]}:{candidate[-1]+1}]\n'+tokenizer.decode([source_ids[j] for j in candidate],skip_special_tokens=False)
                merged='\n\n'.join(pieces+[text])
                if len(tokenizer.encode(merged,add_special_tokens=False))>budget:break
                chosen=candidate
            if chosen:
                pieces.append(f'[tokens {chosen[0]}:{chosen[-1]+1}]\n'+tokenizer.decode([source_ids[j] for j in chosen],skip_special_tokens=False))
                used.update(chosen);manifest.append({'chunk_id':c.chunk_id,'start':chosen[0],'end':chosen[-1]+1,'partial':len(chosen)<len(span)})
            if len(chosen)<len(span):return '\n\n'.join(pieces),manifest
    return '\n\n'.join(pieces),manifest
