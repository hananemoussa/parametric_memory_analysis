"""Recover public supporting-fact annotations using the official bAbI parser only."""
import json,re,zipfile,collections
from pathlib import Path
from babilong.babilong_utils import get_dataset_df
from memory_study.core import *
root=Path(__file__).resolve().parents[1];cache=root/'.cache/study_data/babi';cache.mkdir(parents=True,exist_ok=True);archive=root/'third_party/babilong/data/tasks_1-20_v1-2.zip';assets=json.loads((root/'reports/analysis_assets.json').read_text());report={'archive_sha256':file_hash(archive),'tasks':{}};normalized=lambda text:' '.join(text.split())
with zipfile.ZipFile(archive) as z:
 for task in ['qa1','qa2','qa3']:
  name=next(n for n in z.namelist() if '/en-10k/'+task+'_' in n and n.endswith('_test.txt'));p=cache/Path(name).name
  if not p.exists():p.write_bytes(z.read(name))
  frame=get_dataset_df(p,max_n_facts=(16000-300)//8);pool=collections.defaultdict(list);max_index=frame.sample_num.max()
  # Grouping materializes exactly the rows used by native TaskDataset.__getitem__.
  for sample_index,slc in frame.groupby('sample_num',sort=True):
   if sample_index==max_index:continue # native TaskDataset.__len__ returns max index
   facts=list(slc.text.values[:-1]);question=slc.text.values[-1];answer=slc.answer.values[-1];numbers=list(slc.phrase_num.values[:-1]);refs=list(slc.reference_num.values[-1]);pool[normalized(question),normalized(answer)].append({'sample_index':int(sample_index),'facts':facts,'support_indices':[numbers.index(i) for i in refs]})
  asset=next(f for f in assets['babilong']['files'] if '/'+task+'/' in f['file']);rows=json.loads(Path(asset['path']).read_text());mapped=[]
  for index,row in enumerate(rows):
   context=normalized(row['input']);matches={}
   for candidate in pool[normalized(row['question']),normalized(row['target'])]:
    cursor=0;valid=True
    for fact in candidate['facts']:
     start=context.find(normalized(fact),cursor)
     if start<0:valid=False;break
     cursor=start+len(normalized(fact))
    if valid:matches[digest([candidate['facts'],candidate['support_indices']])]=candidate
   if not matches:mapped.append({'official_index':index,'status':'unmatched'});continue
   longest=max(len(c['facts']) for c in matches.values());best=[c for c in matches.values() if len(c['facts'])==longest]
   if len(best)!=1:mapped.append({'official_index':index,'status':'ambiguous','maximal_candidates':len(best)});continue
   candidate=best[0];spans=[];cursor=0
   for fact in candidate['facts']:
    pattern=r'\s+'.join(re.escape(w) for w in fact.split());match=re.compile(pattern).search(row['input'],cursor);assert match is not None;spans.append([match.start(),match.end()]);cursor=match.end()
   mapped.append({'official_index':index,'status':'ok','question':row['question'],'answer':row['target'],'facts':candidate['facts'],'support_indices':candidate['support_indices'],'fact_char_spans':spans,'babi_sample_index':candidate['sample_index'],'source_sha256':digest(row['input'])})
  destination=root/'manifests/analysis_round1/babilong_support_test'/f'{task}.json';write_json(destination,{'task':task,'official_asset_sha256':asset['sha256'],'babi_file_sha256':file_hash(p),'instances':mapped},immutable=True);report['tasks'][task]={'counts':dict(collections.Counter(x['status'] for x in mapped)),'path':str(destination),'sha256':file_hash(destination)};write_json(root/'reports/analysis_round1/babilong_support_test_mapping.json',report);print(task,report['tasks'][task]['counts'],flush=True)
