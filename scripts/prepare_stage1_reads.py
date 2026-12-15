"""Freeze common reader inputs; no writer imports or writer calls."""
import json,random,collections
from pathlib import Path
from dataclasses import asdict
from transformers import AutoTokenizer
from memory_study.core import *
from memory_study.retrieval.bm25 import BM25,chunks,pack
root=Path(__file__).resolve().parents[1]
prep=json.loads((root/'reports/artifact_preparation.json').read_text())
tok=AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'],local_files_only=True)
sources={s.source_id:s for s in [SourceEpisode(**json.loads(l)) for l in (root/'manifests/stage1_sources.jsonl').read_text().splitlines()]}
evaluation=[json.loads(l) for l in (root/'manifests/stage1_evaluation.jsonl').read_text().splitlines()]
old=json.loads((root/'configs/ga_synthetic_pilot.json').read_text())
categories=sorted({q['gold'] for q in evaluation if q['dataset']=='synthetic' and q['answer_type']=='category'})
assert len(categories)==8
reads=[];choice_gold=[];retrieval=[];positions={}
for sid in sources:
    records=sorted({q['record_index'] for q in evaluation if q['source_id']==sid and q['dataset']=='synthetic'})
    pos=list(range(8));random.Random(digest(['positions',sid])).shuffle(pos)
    positions.update({(sid,r):p for r,p in zip(records,pos)})
for sid,s in sources.items():
    ids=tok.encode(s.text,add_special_tokens=False);index=BM25(chunks(ids,tok,512,64),k1=1.2,b=.75)
    for q in [x for x in evaluation if x['source_id']==sid]:
        evidence,meta=pack(index.search(q['question']),ids,tok,512-len(tok.encode('Evidence:\n',add_special_tokens=False))-2)
        assert len(tok.encode('Evidence:\n'+evidence,add_special_tokens=False))<=512
        retrieval.append({'question_id':q['question_id'],'evidence':evidence,'spans':meta})
        variants=[('generation',q['question']+'\n'+(old['output_instructions'][q['answer_type']] if q['dataset']=='synthetic' else 'Give a concise answer to the question.'),())]
        if q['dataset']=='synthetic':
            rng=random.Random(digest(['options',q['question_id']]))
            if q['answer_type']=='category':distractors=[v for v in categories if v!=q['gold']]
            else:
                category=q['gold'].split('-')[0];pool=set()
                while len(pool)<7:
                    v=f'{category}-{rng.randrange(1000000):06d}'
                    if v!=q['gold']:pool.add(v)
                distractors=sorted(pool)
            rng.shuffle(distractors);pos=positions[sid,q['record_index']];options=list(distractors);options.insert(pos,q['gold'])
            variants.append(('choice',q['question']+'\nChoose the correct option. Return only its letter (A–H).',tuple(options)))
            choice_gold.append({'question_id':q['question_id'],'correct_letter':chr(65+pos),'options':options})
        for variant,question,options in variants:
            for c in ['B','M0','P','W','C','O','R','H']:
                ev=s.text if c=='C' else q.get('evidence','') if c=='O' else evidence if c in ('R','H') else ''
                available=c!='O' or bool(ev)
                req=ReadRequest(q['question_id'],question,s.title,evidence=ev,options=options,max_new_tokens=q['max_new_tokens'])
                prompt=common_prompt(req);token_ids=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=True,add_generation_prompt=True)
                reads.append({'read_id':digest([q['question_id'],variant,c]),'source_id':sid,'family_id':s.family_id,'question_id':q['question_id'],'dataset':q['dataset'],'variant':variant,'condition':c,'request':asdict(req),'prompt_token_ids':token_ids,'status':'scheduled' if available else 'not_applicable','evidence_hash':digest(ev) if ev else None,'retrieval_spans':meta if c in ('R','H') else None})
for name,data in [('stage1_reads',reads),('stage1_choice_gold',choice_gold)]:
    path=root/'manifests'/f'{name}.jsonl';content=''.join(json.dumps(r,sort_keys=True)+'\n' for r in data)
    if path.exists():assert path.read_text()==content
    else:path.write_text(content)
write_json(root/'manifests/stage1_retrieval.json',retrieval,immutable=True)
write_json(root/'configs/stage1.json',{'scope':'stage1_matched_dev','source_count':8,'questions':len(evaluation),'synthetic_choice_questions':len(choice_gold),'conditions':['B','M0','P','W','C','O','R','H'],'retrieval_budget_tokens':512,'reader_precision':'bfloat16','do_sample':False,'gold_nll':'synthetic generation probes, all available conditions; mean answer-token negative log likelihood, no EOS','choice_scoring':'strict single letter A-H','natural_instruction':'Give a concise answer to the question.','format_instructions':old['output_instructions'],'source_manifest_hash':file_hash(root/'manifests/stage1_sources.jsonl'),'evaluation_manifest_hash':file_hash(root/'manifests/stage1_evaluation.jsonl'),'reads_manifest_hash':file_hash(root/'manifests/stage1_reads.jsonl'),'chat_template':tok.chat_template,'all_rows':len(reads),'scheduled_reads':sum(r['status']=='scheduled' for r in reads),'unavailable_reads':sum(r['status']=='not_applicable' for r in reads)},immutable=True)
print(json.dumps({'rows':len(reads),'scheduled':sum(r['status']=='scheduled' for r in reads),'conditions':dict(collections.Counter(r['condition'] for r in reads))}))
