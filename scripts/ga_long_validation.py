"""Native sequential compatibility checks; no benchmark accuracy claims."""
import argparse,gc,json,os,time,traceback
from pathlib import Path
from dataclasses import asdict
import torch
from memory_study.core import *
from memory_study.readers.loading import load_plain,attach_ga
from memory_study.writers.ga import weights_hash,generate
from memory_study.writers.ga_sequential import GASequentialWriter,replay_statistics,POLICY
from fastlora.eval_utils import fastlora_generate_adaptor
p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output-root',required=True);a=p.parse_args();root=Path(a.output_root).resolve();cfg=json.loads(Path(a.config).read_text());lock=json.loads((root/'configs/artifacts.lock.json').read_text())
code_hash=digest({str(f.relative_to(root)):file_hash(f) for f in [Path(__file__).resolve(),root/'src/memory_study/writers/ga_sequential.py',root/'src/memory_study/writers/ga.py',root/'src/memory_study/readers/loading.py',root/'src/memory_study/core.py']})
run=digest({'config':cfg,'code_hash':code_hash,'artifact_lock':lock})[:20];out=root/'results'/run;out.mkdir(parents=True,exist_ok=True)
report={'run_id':run,'status':'running','scope':'native_long_source_validation_only','fixtures':[],'native_path':'sequential','config_hash':digest(cfg),'code_hash':code_hash,'scheduled_source_lengths':cfg['source_lengths_without_special_tokens']}
write_json(out/'run_manifest.json',{'run_id':run,'config':cfg,'code_hash':code_hash,'native_recipe':'pinned GA sequential branch with max_window_size 1024','compatibility_port':'persist native outer products and pre-normalization RNG state','experimental_intervention':None,'benchmark_scores':False},immutable=True)
def persist():
    write_json(out/'compatibility.json',report);write_json(root/'reports/ga_long_compatibility.json',report)
def make_fixture(tok,target):
    # Deliberately artificial text, used only to exercise native shapes/masks.
    # The complete registry sentence is never truncated. These are NOT PG-19 study sources.
    head='The registry entry for ABCD1234WXYZ has the assigned value amber-123456.\n'
    text=head+('A neutral sentence describes a quiet room and a wooden desk.\n'* (target//8+100))
    ids=tok.encode(text,add_special_tokens=False);text=tok.decode(ids[:target],skip_special_tokens=False)
    if not text.startswith(head) or len(tok.encode(text,add_special_tokens=False))!=target:raise ValueError('Fixture token round-trip failed')
    return SourceEpisode(f'ga-shape-{target}',f'ga-shape-{target}','smoke',f'Native shape fixture {target}',text)
def delta(a,b):return max((a[k][n].float()-b[k][n].float()).abs().max().item() for k in a for n in a[k])
try:
    base,tok,prep=load_plain(root);model=attach_ga(base,prep);writer=GASequentialWriter(model,tok,root)
    recipe=WriteRecipe('ga',lock['models']['reader']['revision'],lock['models']['ga']['revision'],lock['code']['ga']['revision'],json.dumps({'policy':POLICY,'max_window_size':1024,'dtype':'bfloat16','environment_hash':file_hash(root/'environments/ga.lock')},sort_keys=True),code_hash,42)
    report['hardware']=torch.cuda.get_device_name();persist()
    for length in cfg['source_lengths_without_special_tokens']:
        source=make_fixture(tok,length);write_json(out/f'source-{length}.json',asdict(source),immutable=True)
        h=writer.write(source,recipe);r=json.loads((Path(h.artifact_path).parent/'record.json').read_text());loaded=writer.load(h)
        writer.restore_source_free_state();torch.manual_seed(42);torch.cuda.manual_seed_all(42)
        with torch.inference_mode():native=fastlora_generate_adaptor(model,tok,source.text,merge_strategy='sequential',max_window_size=1024)
        native_hash=weights_hash(native);native_delta=delta(native,loaded)
        # Independent fixed-seed repeat is the numerical-repeatability reference.
        writer.restore_source_free_state();torch.manual_seed(42);torch.cuda.manual_seed_all(42)
        with torch.inference_mode():repeat=fastlora_generate_adaptor(model,tok,source.text,merge_strategy='sequential',max_window_size=1024)
        repeat_delta=delta(native,repeat);del repeat
        snapshot=torch.load(r['statistics_path'],map_location='cpu',weights_only=True)
        replay=replay_statistics(model,snapshot['statistics'],snapshot['rng']);replay_delta=delta(replay,loaded)
        req=ReadRequest(f'probe-{length}','What category is assigned to registry entry ABCD1234WXYZ?',source.title,max_new_tokens=16)
        prompt_ids=tok.apply_chat_template([{'role':'user','content':common_prompt(req)}],return_tensors='pt',add_generation_prompt=True).cuda()
        with torch.inference_mode():
            native_logits=model(input_ids=prompt_ids,attention_mask=torch.ones_like(prompt_ids),fastlora_weights=native).logits.float().cpu()
            reload_logits=model(input_ids=prompt_ids,attention_mask=torch.ones_like(prompt_ids),fastlora_weights=loaded).logits.float().cpu()
            replay_logits=model(input_ids=prompt_ids,attention_mask=torch.ones_like(prompt_ids),fastlora_weights=replay).logits.float().cpu()
        before=weights_hash(loaded);first=generate(model,tok,req,loaded)
        generate(model,tok,ReadRequest('unrelated','Say hello.',source.title,max_new_tokens=8),loaded)
        second=generate(model,tok,req,loaded)
        checks={'native_export_factors_equal':native_hash==weights_hash(loaded),'native_repeatability_max_abs':repeat_delta,'native_wrapper_max_abs':native_delta,'statistics_replay_max_abs':replay_delta,'native_reload_logit_max_abs':(native_logits-reload_logits).abs().max().item(),'statistics_replay_logit_max_abs':(native_logits-replay_logits).abs().max().item(),'question_order_equal':first.generated_token_ids==second.generated_token_ids,'read_tensors_unchanged':before==weights_hash(loaded)}
        h.verify();assert file_hash(r['statistics_path'])==r['statistics_hash']
        ok=checks['native_export_factors_equal'] and checks['question_order_equal'] and checks['read_tensors_unchanged'] and all(checks[k]==0 for k in ['native_repeatability_max_abs','native_wrapper_max_abs','statistics_replay_max_abs','native_reload_logit_max_abs','statistics_replay_logit_max_abs'])
        item={'source_id':source.source_id,'source_length_without_special':length,'writer_tokens':r['coverage']['writer_tokens_including_special'],'num_chunks':r['coverage']['num_chunks'],'chunk_width':r['coverage']['window_size'],'pad_tokens':r['coverage']['pad_tokens'],'memory_hash':h.artifact_hash,'memory_record':str(Path(h.artifact_path).parent/'record.json'),'write_inference_seconds':r['write_inference_seconds'],'write_total_seconds':r['write_total_seconds'],'factor_bytes':r['serialized_bytes'],'statistics_bytes':r['statistics_bytes'],'checks':checks,'status':'ok' if ok else 'writer_error','prompt_token_ids':prompt_ids[0].tolist(),'output':first.raw_output}
        report['fixtures'].append(item);persist()
        if not ok:raise ValueError('Native/reload/statistics parity gate failed')
        writer.restore_source_free_state();del native,loaded,replay,snapshot;gc.collect();torch.cuda.empty_cache()
    report['status']='ok';report['all_native_checks_passed']=True;persist();append_jsonl(out/'status.jsonl',{'status':'ok','run_id':run,'slurm_job_id':os.environ.get('SLURM_JOB_ID')});print(json.dumps(report,indent=2))
except Exception as e:
    report.update(status='oom' if 'out of memory' in str(e).lower() else 'writer_error',exception=str(e),traceback=traceback.format_exc());persist();append_jsonl(out/'status.jsonl',{'status':report['status'],'run_id':run,'slurm_job_id':os.environ.get('SLURM_JOB_ID'),'exception':str(e)});raise
