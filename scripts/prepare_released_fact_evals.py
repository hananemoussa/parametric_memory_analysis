"""Select unchanged author-released contexts and QA; never synthesize data."""
import collections, json, subprocess
from pathlib import Path
from dataclasses import asdict
import pyarrow.parquet as pq
from transformers import AutoTokenizer
from memory_study.core import SourceEpisode, ReadRequest, common_prompt, digest, file_hash, write_json
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'manifests/released_fact_evals'
SEED = 20261117
CONDITIONS = ['B', 'M0', 'P', 'W', 'C']

def freeze(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = ''.join(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n' for r in rows)
    if path.exists():
        assert path.read_text() == text, path
    else:
        path.write_text(text)

def main():
    specs = json.loads((ROOT/'configs/released_fact_evals.datasets.lock.json').read_text())
    for spec in specs.values():
        for name, sha in spec['files'].items():
            assert file_hash(Path(spec['local_path'])/name) == sha
    prep = json.loads((ROOT/'reports/artifact_preparation.json').read_text())
    tok = AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'], local_files_only=True)
    sources, questions, provenance = [], [], []
    bio = Path(specs['biocite']['local_path'])
    docs = {r['url']: r for r in map(json.loads, (bio/'pretrain/train.jsonl').open())}
    grouped = collections.defaultdict(list)
    for i, q in enumerate(map(json.loads, (bio/'qa/qa_eval_out_of_domain.jsonl').open())):
        assert len(q['url']) == len(q['metadata']) == 1
        grouped[q['url'][0]].append((i,q))
    selected = sorted(grouped, key=lambda x:digest([SEED,'biocite',x]))[:64]
    for url in selected:
        d = docs[url]; sid = 'rf-biocite-' + digest(url)[:16]
        s = SourceEpisode(sid,sid,'test','Biographical facts',d['text']); sources.append(asdict(s))
        for index, q in grouped[url]:
            assert q['metadata'][0]['doc_text'] == s.text and q['text'] in d['qa']
            question, answer = q['text'].split('\n')
            assert answer in s.text
            questions.append(dict(source_id=sid,family_id=sid,question_id=f'{sid}-q{index}',split='test',dataset='biocite',question=question,gold=answer,answers=[answer],answer_type='biographical_fact',evidence='',max_new_tokens=64,official_row=index,official_url=url))
        provenance.append(dict(source_id=sid,dataset='biocite',official_url=url,source_sha256=s.source_hash,source_tokens=len(tok.encode(s.text,add_special_tokens=False)),question_count=len(grouped[url])))
    fp = Path(specs['fictionalqa']['local_path'])
    fdocs = pq.read_table(fp/'fictions/train-00000-of-00001.parquet').to_pylist()
    fqa = {q['question_id']:q for q in pq.read_table(fp/'fict_qa/train-00000-of-00001.parquet').to_pylist()}
    mc = pq.read_table(fp/'gend_mcq_w_grades_03-01-26/train-00000-of-00001.parquet').to_pylist()
    by_doc = collections.defaultdict(list)
    for q in mc: by_doc[q['fiction_id']].append(q)
    events = sorted({d['event_id'] for d in fdocs},key=lambda x:digest([SEED,'fictionalqa',x]))[:64]
    styles = ['blog','corporate','encyclopedia','news','social']
    seen = set()
    for i, event in enumerate(events):
        style = styles[i%5]
        d = min((d for d in fdocs if d['event_id']==event and d['style']==style),key=lambda x:digest([SEED,x['fiction_id']]))
        sid='rf-fictionalqa-'+d['fiction_id']; s=SourceEpisode(sid,'rf-fictionalqa-'+event,'test','Fictional document',d['fiction']); sources.append(asdict(s))
        linked=sorted(by_doc[d['fiction_id']],key=lambda q:q['question_id']); assert len(linked)==5
        for q in linked:
            original=fqa[q['question_id']]
            assert original['fiction_id']==d['fiction_id'] and original['event_id']==event
            assert q['target']==q['topk_choices'][q['target_idx']] and q['target']==original['natural_answer']
            assert len(q['topk_choices'])==4 and len(set(q['topk_choices']))==4
            blind=q['blind_grade_avg']<=.25 and q['input'] not in seen
            if q['blind_grade_avg']<=.25:seen.add(q['input'])
            questions.append(dict(source_id=sid,family_id=s.family_id,question_id='rf-'+q['question_id'],split='test',dataset='fictionalqa',question=original['question'],gold=q['target'],answers=[q['target']],answer_type='fictional_fact',evidence='',max_new_tokens=64,official_question_id=q['question_id'],official_fiction_id=d['fiction_id'],event_id=event,style=style,mc_input=q['input'],options=q['topk_choices'],target_idx=q['target_idx'],blind_grade_avg=q['blind_grade_avg'],informed_grade_avg=q['informed_grade_avg'],blind_sub_thresh_ex_dedup=blind))
        provenance.append(dict(source_id=sid,dataset='fictionalqa',official_fiction_id=d['fiction_id'],event_id=event,style=style,source_sha256=s.source_hash,source_tokens=len(tok.encode(s.text,add_special_tokens=False)),question_count=5))
    reads=[]; smap={s['source_id']:s for s in sources}
    for q in questions:
        s=smap[q['source_id']]
        for condition in CONDITIONS:
            evidence=s['text'] if condition=='C' else ''
            for variant in (['generation','multiple_choice'] if q['dataset']=='fictionalqa' else ['generation']):
                req=ReadRequest(q['question_id'],q['question'],s['title'],evidence=evidence,max_new_tokens=64)
                # MC retains official input and choices. Chat framing is the explicit Mistral port.
                prompt=common_prompt(req) if variant=='generation' else (('Evidence:\n'+evidence+'\n\n') if evidence else '')+q['mc_input']
                rendered=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=False,add_generation_prompt=True)
                ids=tok.encode(rendered,add_special_tokens=False)
                candidates=q['options'] if variant=='multiple_choice' else [q['gold']]
                continuations=[]
                for answer in candidates:
                    full=tok.encode(rendered+answer,add_special_tokens=False)
                    assert full[:len(ids)]==ids, 'Answer changes prompt tokenization'
                    suffix=full[len(ids):]; assert suffix
                    continuations.append(suffix)
                assert len(ids)+max(64,max(map(len,continuations)))<=32768
                reads.append(dict(read_id=digest(['released_fact_evals_v1',q['question_id'],condition,variant]),source_id=s['source_id'],family_id=s['family_id'],question_id=q['question_id'],dataset=q['dataset'],variant=variant,condition=condition,request=asdict(req),prompt_token_ids=ids,continuation_token_ids=continuations,status='scheduled',evidence_hash=digest(evidence) if evidence else None,retrieval_spans=None,retrieval_budget=None,retriever=None))
    for name,rows in [('sources',sources),('evaluation',questions),('provenance',provenance)]:freeze(OUT/(name+'.jsonl'),rows)
    for offset in range(0,len(sources),8):
        chosen=sources[offset:offset+8]; ids={s['source_id'] for s in chosen}; path=OUT/'shards'/f'{offset//8:03d}'
        rr=[r for r in reads if r['source_id'] in ids]
        for name,rows in [('sources',chosen),('evaluation',[q for q in questions if q['source_id'] in ids]),('reads',rr),('choice_gold',[])]:freeze(path/(name+'.jsonl'),rows)
        # Pair contexts of similar length within dataset; all eight memories remain in this job.
        ordered=sorted(chosen,key=lambda s:len(tok.encode(s['text'],add_special_tokens=False)))
        wrong={s['source_id']:ordered[j^1]['source_id'] for j,s in enumerate(ordered)}
        assert all(s['family_id']!=smap[wrong[s['source_id']]]['family_id'] for s in chosen)
        write_json(path/'wrong_sources.json',wrong,immutable=True)
        write_json(path/'config.json',dict(scope='released_fact_evals',shard=offset//8,split='test',source_count=8,conditions=CONDITIONS,source_manifest_hash=file_hash(path/'sources.jsonl'),evaluation_manifest_hash=file_hash(path/'evaluation.jsonl'),reads_manifest_hash=file_hash(path/'reads.jsonl'),wrong_sources_hash=file_hash(path/'wrong_sources.json'),scheduled_reads=len(rr),all_rows=len(rr)),immutable=True)
    summary=dict(seed=SEED,source_count=len(sources),question_count=len(questions),contexts_by_dataset=dict(collections.Counter(p['dataset'] for p in provenance)),questions_by_dataset=dict(collections.Counter(q['dataset'] for q in questions)),fictionalqa_styles=dict(collections.Counter(p.get('style') for p in provenance if p['dataset']=='fictionalqa')),fictionalqa_blind_subset_questions=sum(q.get('blind_sub_thresh_ex_dedup',False) for q in questions),read_rows_per_method=len(reads),shards=16,conditions=CONDITIONS,source_manifest_hash=file_hash(OUT/'sources.jsonl'),evaluation_manifest_hash=file_hash(OUT/'evaluation.jsonl'),dataset_lock_hash=file_hash(ROOT/'configs/released_fact_evals.datasets.lock.json'),selection='Hash order fixed before model execution; BioCite out-of-domain QA contexts; 64 distinct FictionalQA events, styles round-robin, one released document per event; every linked question retained.',data_modifications='None: released source text, question text, gold answers, and MC choices unchanged. No new contexts, distractors, biographies or evaluation questions generated.',protocol='Our source-only memory experiment on released benchmarks; not reproduction of their training or citation experiments. BioCite contexts mix facts about several people. FictionalQA March2026 improved MCQ release, not the original paper MCQ results.',metrics='BioCite official normalized EM/F1; FictionalQA official harness acc/character-normalized acc_norm; supplementary generation EM/F1 and gold NLL. All rows plus separately labelled released blind_grade_avg<=0.25 exact-question-deduplicated subset.',source_token_range={dataset:[min(p['source_tokens'] for p in provenance if p['dataset']==dataset),max(p['source_tokens'] for p in provenance if p['dataset']==dataset)] for dataset in ['biocite','fictionalqa']})
    write_json(OUT/'selection.json',summary,immutable=True)
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
