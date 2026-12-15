"""Fetch exact released PanelB checkpoint revisions; hash all root inference files."""
import json,datetime
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download,snapshot_download
from memory_study.core import file_hash,write_json
root=Path(__file__).resolve().parents[1];lock=json.loads((root/'configs/artifacts.lock.json').read_text());report={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'models':{}}
config=hf_hub_download(**lock['models']['entigraph_base'],filename='config.json')
write_json(root/'reports/entigraph_base_access.json',{'status':'available','checked_utc':report['checked_utc'],'config_path':config,'revision':lock['models']['entigraph_base']['revision']})
for role in ['entigraph_base','entigraph']:
 spec=lock['models'][role];assert HfApi().model_info(**spec).sha==spec['revision']
 path=Path(snapshot_download(**spec,allow_patterns=['*.json','*.safetensors','*.model','*.txt'],ignore_patterns=['original/*'],max_workers=4))
 files=[{'name':f.name,'bytes':f.stat().st_size,'sha256':file_hash(f)} for f in sorted(path.glob('*')) if f.is_file()]
 index=json.loads((path/'model.safetensors.index.json').read_text());assert all((path/name).is_file() for name in set(index['weight_map'].values()))
 report['models'][role]={'local_path':str(path),**spec,'files':files,'status':'ready'}
 write_json(root/'reports/entigraph_artifact_preparation.json',report)
write_json(root/'configs/entigraph_weights.lock.json',report['models'],immutable=True)
