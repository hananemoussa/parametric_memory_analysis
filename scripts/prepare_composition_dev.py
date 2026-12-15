"""Eight reserved development families for merger strength/density selection only."""
import json
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.data.fixtures import make_records
from memory_study.data.round_variants import build_at_positions,questions
root=Path(__file__).resolve().parents[1];out=root/'manifests/analysis_round1/composition_dev';prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);dev=list(map(json.loads,(root/'manifests/synthetic_dev_construction.jsonl').read_text().splitlines()));all_sources=[];all_qs=[];construction=[]
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text
 else:path.write_text(text)
for index,entry in enumerate(dev):
 family=entry['family_id'];records=make_records(entry['seed'],32);book=root/'.cache/study_data/pg19'/Path(entry['book_file']).name;assert file_hash(book)==entry['book_sha256'];hay=tok.encode(book.read_text(),add_special_tokens=False);blocks=[];sources=[];qs=[]
 for b in range(4):
  text=build_at_positions(tok,tok.decode(hay[b*8192:(b+1)*8192],skip_special_tokens=False),records[b*8:(b+1)*8],[.025+.125*j for j in range(8)],4096);blocks.append(text);sid=f'composition-dev-{index:02d}--block{b}';sources.append(asdict(SourceEpisode(sid,family,'dev',family,text)));qs.extend(q|{'split':'dev'} for q in questions(sid,family,records[b*8:(b+1)*8],[1,5]))
 for count in [2,4]:
  text=''.join(blocks[:count]);assert len(tok.encode(text,add_special_tokens=False))==count*4096;sid=f'composition-dev-{index:02d}--full{count}';sources.append(asdict(SourceEpisode(sid,family,'dev',family,text)));qs.extend(q|{'split':'dev'} for q in questions(sid,family,records[:8*count],[i for i in [1,5,9,13,17,21,25,29] if i<8*count]))
 reads=[]
 for q in qs:
  source=next(s for s in sources if s['source_id']==q['source_id']);instruction='Return only one category name.' if q['answer_type']=='category' else 'Return only the complete CATEGORY-six_digit_suffix value.'
  for c in ['M0','P','C','O']:
   ev=source['text'] if c=='C' else q['evidence'] if c=='O' else '';req=ReadRequest(q['question_id'],q['question']+'\n'+instruction,source['title'],evidence=ev,max_new_tokens=64);ids=tok.apply_chat_template([{'role':'user','content':common_prompt(req)}],tokenize=True,add_generation_prompt=True);reads.append({'read_id':digest([q['question_id'],c]),'source_id':q['source_id'],'family_id':q['family_id'],'question_id':q['question_id'],'dataset':'synthetic','variant':'generation','condition':c,'request':asdict(req),'prompt_token_ids':ids,'status':'scheduled','evidence_hash':digest(ev) if ev else None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None})
 path=out/'shards'/f'{index:03d}'
 for name,rows in [('sources',sources),('evaluation',qs),('reads',reads),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
 write_json(path/'wrong_sources.json',{},immutable=True);write_json(path/'config.json',{'scope':'composition_development_only','shard':index,'split':'dev','source_count':6,'conditions':['M0','P','C','O'],'source_manifest_hash':file_hash(path/'sources.jsonl'),'evaluation_manifest_hash':file_hash(path/'evaluation.jsonl'),'reads_manifest_hash':file_hash(path/'reads.jsonl'),'scheduled_reads':len(reads),'all_rows':len(reads)},immutable=True);all_sources.extend(sources);all_qs.extend(qs);construction.append({'family_id':family,'original_development_book':entry['book_file'],'book_sha256':entry['book_sha256'],'source_ids':[s['source_id'] for s in sources]})
freeze(out/'sources.jsonl',all_sources);freeze(out/'evaluation.jsonl',all_qs);write_json(out/'selection.json',{'families':8,'split':'dev','purpose':'Select merger strength/density without opening frozen test scores','sources':48,'construction':construction,'strength_grid':[.25,.5,1.,2.],'ties_density_grid':[.2,.5,1.],'selection_objective':'Macro source-family full-value exact match on four-block composition at deployment rank128','tie_break_strength_preference':[1.,.5,.25,2.],'tie_break_density_preference':[.5,.2,1.],'test_scores_accessed':False},immutable=True)
print('SEALED8 development families for merger selection',flush=True)
