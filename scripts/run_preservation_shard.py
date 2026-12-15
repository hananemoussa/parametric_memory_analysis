"""Frozen analysis-round shard, reusing verified official writer wrappers."""
import argparse,json,os,time,traceback,zipfile,collections
from pathlib import Path
from dataclasses import asdict
import torch
from transformers import StoppingCriteria,StoppingCriteriaList
class StopAtStrings(StoppingCriteria):
    def __init__(self,tok,start,strings):self.tok=tok;self.start=start;self.strings=strings
    def __call__(self,input_ids,scores,**kwargs):return any(stop in self.tok.decode(input_ids[0,self.start:],skip_special_tokens=False) for stop in self.strings)
from memory_study.core import *
from memory_study.readers.loading import load_plain,attach_ga,zero_ga_weights
from memory_study.writers.ga import weights_hash
p=argparse.ArgumentParser();p.add_argument('--method',choices=['ga','d2l','lift'],required=True);p.add_argument('--shard',type=int,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];method=a.method
study=root/'manifests/analysis_round1/preservation/shards'/f'{a.shard:03d}';work=root/'work/analysis_round1'
cfg=json.loads((study/'config.json').read_text());lock=json.loads((root/'configs/artifacts.lock.json').read_text())
files=[Path(__file__),study/'config.json',root/'configs/artifacts.lock.json',root/'src/memory_study/core.py',root/'src/memory_study/readers/loading.py',root/'src/memory_study/writers/ga.py',root/f'src/memory_study/writers/{"ga_sequential" if method=="ga" else method}.py']
if method=='d2l':files.append(root/'src/memory_study/writers/d2l_cache_validation.py')
code={str(f.relative_to(root)):file_hash(f) for f in files}
run=digest({'method':method,'config':cfg,'code':code})[:20];out=root/'results/analysis_round1'/run;out.mkdir(parents=True,exist_ok=True)
pred_cache=work/'predictions'/run;pred_cache.mkdir(parents=True,exist_ok=True)
if not (out/'predictions').exists():(out/'predictions').symlink_to(pred_cache.resolve(),target_is_directory=True)
report={'run_id':run,'shard':a.shard,'method':method,'status':'running','phase':'writing','slurm_job_id':os.environ.get('SLURM_JOB_ID'),'completed_predictions':0,'planned_reads':cfg['scheduled_reads']}
def persist():write_json(root/f'reports/analysis_round1/preservation/{method}-{a.shard:03d}.json',report)
def seal(path,value):
    if path.exists():
        if json.loads(path.read_text())!=value:raise ValueError('Immutable conflict '+str(path))
    else:write_json(path,value)
def manifest_rows(name):return [json.loads(l) for l in (study/name).read_text().splitlines()]
for name,key in [('sources.jsonl','source_manifest_hash'),('evaluation.jsonl','evaluation_manifest_hash'),('reads.jsonl','reads_manifest_hash')]:
    if file_hash(study/name)!=cfg[key]:raise ValueError('Changed frozen manifest '+name)
seal(out/'run_manifest.json',{'run_id':run,'scope':cfg['scope'],'method':method,'config':cfg,'code_hashes':code,'environment_versions':{n:__import__('importlib.metadata',fromlist=['version']).version(n) for n in ['torch','transformers','peft']}})
archive=root/'artifacts/provenance'/run;archive.mkdir(parents=True,exist_ok=True)
if not (archive/'implementation.zip').exists():
    with zipfile.ZipFile(archive/'implementation.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in files+list(study.glob('*')):z.write(f,str(f.relative_to(root)))
sources={s.source_id:s for s in [SourceEpisode(**v) for v in manifest_rows('sources.jsonl')]}
assert len(sources)==cfg['source_count'] and all(s.split=='test' for s in sources.values())
wrong=json.loads((study/'wrong_sources.json').read_text())
handles={};failures={};gate={};weights={};zeros=None
try:
    persist();start=time.perf_counter()
    if method=='ga':
        from memory_study.writers.ga_sequential import GASequentialWriter,POLICY
        compat=json.loads((root/'reports/ga_long_compatibility.json').read_text())
        assert compat['status']=='ok' and compat['all_native_checks_passed']
        original,tok,prep=load_plain(root);model=attach_ga(original,prep);writer=GASequentialWriter(model,tok,work);zeros=zero_ga_weights(model)
        recipe=WriteRecipe('ga',lock['models']['reader']['revision'],lock['models']['ga']['revision'],lock['code']['ga']['revision'],json.dumps({'policy':POLICY,'max_window_size':1024,'dtype':'bfloat16','environment_hash':file_hash(root/'environments/ga.lock')},sort_keys=True),digest({str(f.relative_to(root)):file_hash(f) for f in [root/'src/memory_study/writers/ga.py',root/'src/memory_study/writers/ga_sequential.py',root/'src/memory_study/core.py']}),42)
        gate['native_long_validation_run']=compat['run_id']
    elif method=='d2l':
        from memory_study.writers.d2l import load_d2l,D2LWriter
        model,tok,ctx_tok,gate=load_d2l(root);writer=D2LWriter(model,ctx_tok,work)
        recipe=WriteRecipe('d2l',lock['models']['reader']['revision'],lock['models']['d2l']['revision'],lock['code']['d2l']['revision'],json.dumps({'policy':'native_affixed_balanced_512','use_base_input_as_ctx':False,'head_bias':'once','attention':'sdpa','environment':file_hash(root/'reports/d2l_environment.freeze.txt')},sort_keys=True),file_hash(root/'src/memory_study/writers/d2l.py'),42)
    else:
        from memory_study.writers.lift import load_lift_reader
        model,tok,writer,handles,gate=load_lift_reader(root,sources)
        failures.update(gate.get('writer_failures',{}))
        recipe=None
    if recipe:
        for sid,s in sources.items():
            try:
                handles[sid]=writer.write(s,recipe);seal(out/f'write-{sid}.json',{'status':'ok','handle':asdict(handles[sid])})
            except Exception as e:
                failures[sid]=str(e);seal(out/f'write-{sid}.json',{'status':'writer_error','exception':str(e),'traceback':traceback.format_exc()});torch.cuda.empty_cache()
            report.update(written_sources=len(handles),writer_failures=failures);persist()
    if not handles and a.method!='lift':raise ValueError('No memories written; inspect per-source failures')
    base,base_tok,_=load_plain(root,verify=False)
    assert base_tok.get_vocab()==tok.get_vocab()
    probe=tok.apply_chat_template([{'role':'user','content':'Please state the color of a clear daytime sky.'}],add_generation_prompt=True,return_tensors='pt').to(base.device)
    with torch.inference_mode():plain_logits=base(input_ids=probe).logits.float()
    if method=='ga':
        with torch.inference_mode():off_logits=model(input_ids=probe,attention_mask=torch.ones_like(probe),fastlora_weights=zeros).logits.float()
        weights={sid:torch.load(h.artifact_path,map_location=model.device,weights_only=True) for sid,h in handles.items()}
        before={sid:weights_hash(w) for sid,w in weights.items()}
    elif method=='d2l':
        # Match every pretrained tensor, excluding only freshly allocated disabled PEFT factors.
        actual={n.replace('.base_layer.','.'):v for n,v in model.base_model.get_base_model().named_parameters() if '.lora_' not in n}
        expected=dict(base.named_parameters());assert set(actual)==set(expected),(set(actual)-set(expected),set(expected)-set(actual))
        assert all(torch.equal(actual[n],v) and actual[n].dtype==v.dtype for n,v in expected.items())
        gate['all_reader_tensor_values_and_dtypes_equal']=True
        writer.restore_source_free_state()
        with torch.inference_mode():off_logits=writer.generation_model()(input_ids=probe).logits.float()
        from memory_study.writers.d2l_cache_validation import install
        cache_gate=json.loads((root/'reports/analysis_round1/d2l_cache_execution.json').read_text())
        assert cache_gate['status']=='ok' and cache_gate['port_sha256']==file_hash(root/'src/memory_study/writers/d2l_cache_validation.py')
        install()
        first=next(iter(handles));gate.update(writer.validate_native(sources[first],handles[first],probe[0].tolist()))
        writer.restore_source_free_state()
        with torch.inference_mode():reset_logits=writer.generation_model()(input_ids=probe).logits.float()
        assert torch.equal(off_logits,reset_logits)
        assert not gate['reader_quantized'] and gate['context_encoder_quantized']
        # Query reads must never invoke weight generation, even indirectly.
        def forbidden(*args,**kwargs):raise RuntimeError('Writer was invoked during a reader query')
        model.generate_weights=forbidden
    else:
        writer.activate(None)
        with torch.inference_mode():off_logits=model(input_ids=probe).logits.float()
    gate['source_free_logit_max_abs_vs_plain']=(off_logits-plain_logits).abs().max().item()
    assert gate['source_free_logit_max_abs_vs_plain']==0,gate
    del plain_logits,off_logits
    seal(out/'compatibility.json',gate)
    report.update(phase='reading',hardware=torch.cuda.get_device_name(),write_and_load_seconds=time.perf_counter()-start,compatibility_passed=True);persist()
    # Downstream prompts/options/evidence/golds become available only after all writes finish.
    reads=manifest_rows('reads.jsonl');evaluation={q['question_id']:q for q in manifest_rows('evaluation.jsonl')}
    choice_gold={q['question_id']:q for q in manifest_rows('choice_gold.jsonl')}
    rows=[];active='unset'
    # Group by condition and source to load a sealed update only when its identity changes.
    reads.sort(key=lambda r:(cfg['conditions'].index(r['condition']),r['source_id'],r['question_id'],r['variant']))
    for r in reads:
        c=r['condition'];sid=r['source_id'];mem_sid=wrong[sid] if c=='W' else sid
        h=handles.get(mem_sid) if c in ('P','W','H') else None
        dest=out/'predictions'/(r['read_id']+'.json')
        if dest.exists():rows.append(json.loads(dest.read_text()));continue
        row={k:r[k] for k in ['read_id','source_id','family_id','question_id','dataset','variant','condition','evidence_hash','retrieval_spans','retrieval_budget','retriever']}
        row['prompt_hash']=digest(r['prompt_token_ids']);row.update(run_id=run,method='base' if c in ('B','C','O','R') else method,memory_hash=h.artifact_hash if h else None,resource_status=r['status'],raw_output='')
        baseline_path=None
        if c in ('B','M0'):
            baseline_key=digest({'method':'common_base' if c=='B' else method,'condition':c,'prompt':r['prompt_token_ids'],'candidates':r.get('likelihood_candidates'),'max_new_tokens':r['request']['max_new_tokens'],'stops':r.get('stop_strings'),'reader_revision':lock['models']['reader']['revision'],'runner_sha256':file_hash(__file__),'hardware':torch.cuda.get_device_name(),'environment':{n:__import__('importlib.metadata',fromlist=['version']).version(n) for n in ['torch','transformers','peft']}})
            baseline_path=work/'preservation_baselines'/(baseline_key+'.json')
            if baseline_path.exists():
                cached=json.loads(baseline_path.read_text());row.update(cached['prediction'],baseline_cache_hit=True,baseline_origin=cached['origin'],seconds=0.,peak_allocated_bytes=None)
                seal(dest,row);rows.append(row);continue
        if r['status']=='scheduled':
            if c in ('P','W','H') and h is None:row.update(resource_status='writer_error',exception=failures.get(mem_sid,'Missing memory'))
            else:
                try:
                    wrapped=c in ('M0','P','W','H');kw={};reader=base
                    if wrapped:
                        if method=='ga':reader=model;kw={'fastlora_weights':zeros if c=='M0' else weights[mem_sid]}
                        else:
                            key=h.artifact_hash if h else None
                            if active!=key:writer.activate(h);active=key
                            reader=writer.generation_model()
                    ids=torch.tensor([r['prompt_token_ids']],device=reader.device)
                    maxnew=r['request']['max_new_tokens']
                    assert ids.shape[-1]+maxnew<=reader.config.max_position_embeddings
                    torch.cuda.synchronize();t=time.perf_counter();torch.cuda.reset_peak_memory_stats()
                    if r.get('likelihood_candidates'):
                        candidate_scores=[]
                        with torch.inference_mode():
                            for candidate in r['likelihood_candidates']:
                                full=torch.tensor([r['prompt_token_ids']+candidate['token_ids']],device=reader.device)
                                logits=reader(input_ids=full,attention_mask=torch.ones_like(full),**kw).logits[:,ids.shape[-1]-1:-1,:].float()
                                nll=torch.nn.functional.cross_entropy(logits.reshape(-1,logits.shape[-1]),full[:,ids.shape[-1]:].reshape(-1),reduction='sum').item()
                                candidate_scores.append({'label':candidate['label'],'joint_log_likelihood':-nll,'token_ids':candidate['token_ids']})
                                del logits,full
                        chosen=max(candidate_scores,key=lambda x:x['joint_log_likelihood'])['label'];torch.cuda.synchronize()
                        row.update(resource_status='ok',raw_output=chosen,generated_token_ids=[],prompt_tokens=ids.shape[-1],generated_tokens=0,seconds=time.perf_counter()-t,peak_allocated_bytes=torch.cuda.max_memory_allocated(),output_limit_hit=False,candidate_scores=candidate_scores)
                    else:
                        generation_extra={}
                        if r.get('stop_strings'):generation_extra['stopping_criteria']=StoppingCriteriaList([StopAtStrings(tok,ids.shape[-1],r['stop_strings'])])
                        with torch.inference_mode():generated=reader.generate(inputs=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=maxnew,pad_token_id=tok.eos_token_id,use_cache=True,**kw,**generation_extra)
                        torch.cuda.synchronize();new=generated[0,ids.shape[-1]:].tolist();raw=tok.decode(new,skip_special_tokens=True)
                        for stop in r.get('stop_strings',[]):raw=raw.split(stop)[0]
                        row.update(resource_status='ok',raw_output=raw,generated_token_ids=new,prompt_tokens=ids.shape[-1],generated_tokens=len(new),seconds=time.perf_counter()-t,peak_allocated_bytes=torch.cuda.max_memory_allocated(),output_limit_hit=len(new)>=maxnew)
                    q=evaluation[r['question_id']]
                    if q['dataset']=='synthetic' and r['variant']=='generation':
                        suffix=tok.encode(q['gold'],add_special_tokens=False);full=torch.tensor([r['prompt_token_ids']+suffix],device=reader.device)
                        with torch.inference_mode():
                            logits=reader(input_ids=full,attention_mask=torch.ones_like(full),**kw).logits[:,ids.shape[-1]-1:-1,:].float()
                            loss=torch.nn.functional.cross_entropy(logits.reshape(-1,logits.shape[-1]),full[:,ids.shape[-1]:].reshape(-1),reduction='sum').item()
                        row.update(gold_answer_nll_sum=loss,gold_answer_tokens=len(suffix),gold_answer_nll_mean=loss/len(suffix),gold_answer_token_ids=suffix)
                        del logits,full
                except Exception as e:
                    row.update(resource_status='oom' if 'out of memory' in str(e).lower() else 'reader_error',exception=str(e),traceback=traceback.format_exc());torch.cuda.empty_cache()
        if baseline_path is not None and row['resource_status']=='ok':
            cached_keys=['resource_status','raw_output','generated_token_ids','prompt_tokens','generated_tokens','output_limit_hit','candidate_scores']
            if not baseline_path.exists():write_json(baseline_path,{'prediction':{k:row[k] for k in cached_keys if k in row},'origin':{'run_id':run,'read_id':r['read_id']}})
        seal(dest,row);rows.append(row)
        report.update(completed_predictions=sum(v['resource_status']=='ok' for v in rows),processed_rows=len(rows));persist()
    for h in handles.values():h.verify()
    if method=='ga':assert before=={sid:weights_hash(w) for sid,w in weights.items()}
    (out/'predictions.jsonl').write_text(''.join(json.dumps(v,sort_keys=True)+'\n' for v in rows))
    report.update(status='ok' if all(r['resource_status'] in ('ok','not_applicable','unsupported') for r in rows) else 'completed_with_failures',phase='complete',completed_predictions=sum(r['resource_status']=='ok' for r in rows),processed_rows=len(rows),status_counts=dict(collections.Counter(r['resource_status'] for r in rows)),memory_hashes={sid:h.artifact_hash for sid,h in handles.items()},memories_verified_unchanged=True)
    persist();print(json.dumps(report,indent=2))
except Exception as e:
    report.update(status='failed',exception=str(e),traceback=traceback.format_exc());persist();raise
