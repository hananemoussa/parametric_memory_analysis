"""Resolve supplied pins, download only startup assets, record file hashes."""
import argparse, hashlib, json, os, subprocess, sys, time, traceback
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download, snapshot_download
p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output-root',required=True);a=p.parse_args()
root=Path(a.output_root).resolve();cfgpath=Path(a.config).resolve();cfg=json.loads(cfgpath.read_text());lock=json.loads((cfgpath.parent/cfg['artifact_lock']).read_text())
api=HfApi(); report={'models':{},'datasets':{},'files':[],'errors':[],'started':time.time()}
def save():
 t=root/'reports/artifact_preparation.json.tmp';t.write_text(json.dumps(report,indent=2)+'\n');t.replace(root/'reports/artifact_preparation.json')
def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
for role, spec in lock['models'].items():
 try:
  info=api.model_info(spec['repo_id'],revision=spec['revision'],files_metadata=True)
  assert info.sha==spec['revision']
  report['models'][role]={'resolved_revision':info.sha,'gated':info.gated,'files':[{'path':f.rfilename,'size':f.size} for f in info.siblings],'status':'metadata_ok'}
  print(role,'metadata_ok',flush=True)
 except Exception as e:
  report['models'][role]={'status':'unavailable','error':str(e)}
 save()
for name,repo in [('pg19','deepmind/pg19'),('qasper','allenai/qasper'),('longbench','THUDM/LongBench')]:
 try:
  info=api.dataset_info(repo);report['datasets'][name]={'repo_id':repo,'revision':info.sha,'status':'resolved_not_downloaded'}
 except Exception as e:report['datasets'][name]={'repo_id':repo,'status':'unavailable','error':str(e)}
 save()
for role in ['reader','ga','d2l']:
 spec=lock['models'][role]
 try:
  patterns=['*.json','*.model','*.safetensors'] if role!='d2l' else ['mistral_7b_d2l/args.yaml']
  path=Path(snapshot_download(**spec,allow_patterns=patterns,max_workers=4))
  for f in sorted(path.rglob('*')):
   if f.is_file():report['files'].append({'role':role,'file':str(f.relative_to(path)),'path':str(f),'sha256':sha(f),'bytes':f.stat().st_size})
  report['models'][role]['local_path']=str(path);report['models'][role]['status']='downloaded' if role!='d2l' else 'config_only'
 except Exception as e:
  report['errors'].append({'role':role,'error':str(e),'traceback':traceback.format_exc()})
 save()
# Check gated baseline access without downloading its multi-GB weights.
for role in ['entigraph_base']:
 try:
  f=hf_hub_download(**lock['models'][role],filename='config.json');report['models'][role]['config_access']='ok'
 except Exception as e:report['models'][role]['config_access']=str(e)
report['ended']=time.time();save()
required=all(report['models'][r].get('status')=='downloaded' for r in ['reader','ga'])
if not required:sys.exit('Required Mistral/GA download failed; inspect reports/artifact_preparation.json')
