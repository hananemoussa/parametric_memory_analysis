"""Seal31/64/64 controlled families; qa1 exclusions explicitly approved by user."""
import json,subprocess,os
from pathlib import Path
from memory_study.core import *
root=Path(__file__).resolve().parents[1];out=root/'manifests/analysis_round1/controlled_babilong';allrows={n:[] for n in ['sources','evaluation','construction']};reads=[]
def freeze(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
 if path.exists():assert path.read_text()==text
 else:path.write_text(text)
for task,n in [('qa1',31),('qa2',64),('qa3',64)]:
 selection=json.loads((out/task/'selection.json').read_text());assert selection['families']==n
 for name in allrows:allrows[name].extend(map(json.loads,(out/task/(name+'.jsonl')).read_text().splitlines()))
 for file in sorted((out/task/'shards').glob('*/reads.jsonl')):reads.extend(map(json.loads,file.read_text().splitlines()))
for name,rows in allrows.items():freeze(out/(name+'.jsonl'),rows)
for i in range(0,len(allrows['sources']),8):
 selected=allrows['sources'][i:i+8];ids={s['source_id'] for s in selected};dest=out/'shards'/f'{i//8:03d}';rr=[r for r in reads if r['source_id'] in ids]
 for name,rows in [('sources',selected),('evaluation',[q for q in allrows['evaluation'] if q['source_id'] in ids]),('reads',rr),('choice_gold',[])]:freeze(dest/(name+'.jsonl'),rows)
 write_json(dest/'wrong_sources.json',{},immutable=True);write_json(dest/'config.json',{'scope':'analysis_round1_controlled_babilong','shard':i//8,'source_count':len(selected),'conditions':['M0','P','C','O'],'source_manifest_hash':file_hash(dest/'sources.jsonl'),'evaluation_manifest_hash':file_hash(dest/'evaluation.jsonl'),'reads_manifest_hash':file_hash(dest/'reads.jsonl'),'scheduled_reads':len(rr),'all_rows':len(rr)},immutable=True)
write_json(out/'selection.json',{'families_per_task':{'qa1':31,'qa2':64,'qa3':64},'families':159,'sources':318,'shards':40,'qa1_change':'User approved31shared structurally valid instances; all61search exclusions retained; unchanged officialqa1evaluation remains64','all_task_selections':{task:file_hash(out/task/'selection.json') for task in ['qa1','qa2','qa3']}},immutable=True)
subprocess.run([str(root/'.venvs/d2l/bin/python'),str(root/'scripts/check_controlled_babilong.py')],env=dict(os.environ,PYTHONPATH=str(root/'src')+':'+str(root/'third_party/d2l/src')),check=True)
print('SEALED318 controlled BABILong sources')
