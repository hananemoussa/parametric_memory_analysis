import json
from pathlib import Path
from memory_study.core import *
root=Path(__file__).resolve().parents[1];base=root/'manifests/analysis_round1/variants';out=root/'manifests/analysis_round1/partitions'
for shard in range(32):
 source=base/'shards'/f'{shard:03d}';dest=out/'shards'/f'{shard:03d}';dest.mkdir(parents=True,exist_ok=True);sources=[s for s in map(json.loads,(source/'sources.jsonl').read_text().splitlines()) if s['source_id'].endswith('--length16384')];ids={s['source_id'] for s in sources};qs=[q for q in map(json.loads,(source/'evaluation.jsonl').read_text().splitlines()) if q['source_id'] in ids];reads=[r for r in map(json.loads,(source/'reads.jsonl').read_text().splitlines()) if r['source_id'] in ids and r['condition']=='P']
 for name,rows in [('sources',sources),('evaluation',qs),('reads',reads),('choice_gold',[])]:
  text=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows);p=dest/(name+'.jsonl')
  if p.exists():assert p.read_text()==text
  else:p.write_text(text)
 write_json(dest/'wrong_sources.json',{},immutable=True);write_json(dest/'config.json',{'scope':'analysis_round1_writer_partitions','shard':shard,'source_count':2,'conditions':['P'],'source_manifest_hash':file_hash(dest/'sources.jsonl'),'evaluation_manifest_hash':file_hash(dest/'evaluation.jsonl'),'reads_manifest_hash':file_hash(dest/'reads.jsonl'),'scheduled_reads':len(reads),'all_rows':len(reads),'intervention':'Move writing boundaries by half the native balanced width; source tokens unchanged; native neural calls/affixes retained; partial edge blocks and changed count/storage explicitly measured','supported_methods':['ga','d2l'],'lift_status':'not_applicable: native full-source LIFT has no externally supplied writing-block boundary; its sentence/context policy remains fixed'},immutable=True)
print('SEALED64 identical-source partition interventions',flush=True)
