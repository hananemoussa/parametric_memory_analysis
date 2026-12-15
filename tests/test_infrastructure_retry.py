"""Resource retries must not discard model failures or successful predictions."""
import json,runpy,shutil,sys,zipfile
from pathlib import Path

def test_only_oom_rows_are_retried_and_original_results_are_archived(tmp_path,monkeypatch):
 root=Path(__file__).resolve().parents[1];(tmp_path/'scripts').mkdir();script=tmp_path/'scripts/retry_controlled_lift.py';shutil.copyfile(root/'scripts/retry_controlled_lift.py',script)
 status=tmp_path/'reports/analysis_round1/controlled_babilong/lift-007.json';status.parent.mkdir(parents=True);status.write_text(json.dumps({'run_id':'fixture','status':'completed_with_failures','slurm_job_id':'old','hardware':'40GB'}))
 out=tmp_path/'results/analysis_round1/fixture';pred=out/'predictions';pred.mkdir(parents=True)
 for name,state in [('one','oom'),('two','writer_error'),('three','ok')]: (pred/(name+'.json')).write_text(json.dumps({'read_id':name,'resource_status':state,'raw_output':'unchanged'}))
 original={p.name:p.read_bytes() for p in pred.glob('*.json')};(out/'predictions.jsonl').write_text('original consolidated results\n')
 calls=[];monkeypatch.setattr('subprocess.run',lambda *args,**kwargs:calls.append(args));monkeypatch.setattr(sys,'argv',[str(script),'--shard','7']);monkeypatch.setenv('SLURM_JOB_ID','new');runpy.run_path(str(script),run_name='__main__')
 assert not (pred/'one.json').exists()
 assert (pred/'two.json').read_bytes()==original['two.json']
 assert (pred/'three.json').read_bytes()==original['three.json']
 archive=next((tmp_path/'reports/analysis_round1/incidents/controlled_lift_40gb').glob('*.zip'))
 with zipfile.ZipFile(archive) as z:
  assert z.read('results/analysis_round1/fixture/predictions/one.json')==original['one.json']
  assert z.read('results/analysis_round1/fixture/predictions.jsonl')==b'original consolidated results\n'
 assert json.loads(status.read_text())['status']=='infrastructure_retry_pending'
 assert len(calls)==2
