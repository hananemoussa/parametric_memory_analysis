"""All64 paired edit families, optimizer seeds43/44, frozen teacher QA reused."""
import json,collections
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import *
root=Path(__file__).resolve().parents[1];base=root/'manifests/analysis_round1';out=base/'seeds';prep=json.loads((root/'reports/artifact_preparation.json').read_text());tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True);instructions=json.loads((root/'configs/ga_synthetic_pilot.json').read_text())['output_instructions']
sources={s['source_id']:s for p in [base/'sources.jsonl',base/'variants/sources.jsonl'] for s in map(json.loads,p.read_text().splitlines())};questions=collections.defaultdict(list)
for path in [base/'evaluation.jsonl',base/'variants/evaluation.jsonl']:
 for q in map(json.loads,path.read_text().splitlines()):questions[q['source_id']].append(q)
ss=[];all_qs=[]
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==content
 else:path.write_text(content)
for shard in range(32):
 families=[f'round1-synthetic-{i:03d}' for i in [2*shard,2*shard+1]];ids=[f+suffix for f in families for suffix in ['', '--factual_edit','--irrelevant_edit','--identical_reencoding']];selected=[sources[sid] for sid in ids];qs=[q for sid in ids for q in questions[sid]];reads=[];path=out/'shards'/f'{shard:03d}'
 for q in qs:
  source=sources[q['source_id']];req=ReadRequest(q['question_id'],q['question']+'\n'+instructions[q['answer_type']],source['title'],max_new_tokens=64);tokens=tok.apply_chat_template([{'role':'user','content':common_prompt(req)}],tokenize=True,add_generation_prompt=True)
  reads.append({'read_id':digest([q['question_id'],'optimizer_repeat','P']),'source_id':q['source_id'],'family_id':q['family_id'],'question_id':q['question_id'],'dataset':'synthetic','variant':'generation','condition':'P','request':asdict(req),'prompt_token_ids':tokens,'status':'scheduled','evidence_hash':None,'retrieval_spans':None,'retrieval_budget':None,'retriever':None})
 for name,rows in [('sources',selected),('evaluation',qs),('reads',reads),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
 write_json(path/'wrong_sources.json',{sid:sid.replace(families[0],families[1]) if sid.startswith(families[0]) else sid.replace(families[1],families[0]) for sid in ids},immutable=True)
 write_json(path/'config.json',{'scope':'analysis_round1_optimizer_seeds','shard':shard,'source_count':len(selected),'conditions':['P'],'source_manifest_hash':file_hash(path/'sources.jsonl'),'evaluation_manifest_hash':file_hash(path/'evaluation.jsonl'),'reads_manifest_hash':file_hash(path/'reads.jsonl'),'scheduled_reads':len(reads),'all_rows':len(reads),'seeds':[43,44],'seed42_baseline':'Existing primary/variant generation P rows on identical source/question/prompt; no teacher regeneration'},immutable=True);ss.extend(selected);all_qs.extend(qs)
freeze(out/'sources.jsonl',ss);freeze(out/'evaluation.jsonl',all_qs);write_json(out/'selection.json',{'families':64,'sources':256,'additional_training_runs':512,'optimizer_seeds':[43,44],'reference_seed':42,'teacher_variation':'held fixed using each source exact native QA cache','paired_variants':['original','factual_edit','irrelevant_edit','identical_reencoding']},immutable=True)
print('SEALED64 paired families;512 full-recipe optimizer repetitions',flush=True)
