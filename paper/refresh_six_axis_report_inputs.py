"""Freeze current relevant summaries; derive table inputs without changing the older report."""
from pathlib import Path
import json,shutil,datetime,hashlib
P=Path(__file__).resolve().parent;root=P.parent
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');D=P/'data'/('six_axis_'+stamp);D.mkdir()
for name,source in [('natural','reports/natural_replacement_summary.json'),('robust','reports/robust_evals/summary.json'),('composition','reports/natural_axes/composition_audit.json'),('boundary_cost','reports/natural_partition_cost_summary.json'),('edits','paper/data/update_20261118_1857/edits.json')]:shutil.copyfile(root/source,D/(name+'.json'))
s=(P/'build_desiderata_report.py').read_text()
s=s.replace("D=P/'data/update_20261118_1857'", "D=P/"+repr(str(D.relative_to(P))))
s=s.replace("'parametric_memory_desiderata_report.tex'", "'six_axis_inputs.tex'").replace("'desiderata_report_provenance.json'", "'six_axis_inputs_provenance.json'")
s=s.replace('GA/D2L have all 64 adapters scored; LIFT has 48/64 in this frozen snapshot.', 'All three methods have all 64 adapters scored in this snapshot.').replace(' LIFT remains partial.','')
s=s.replace('partial records for 12 4K contexts', 'partial 4K-context records (counts are given in the table)')
exec(compile(s,str(P/'build_desiderata_report.py'),'exec'),{'__file__':str(P/'build_desiderata_report.py')})
manifest=dict(created_utc=stamp,directory=str(D.relative_to(P)),files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in D.glob('*.json')},original_report_unchanged=True)
(P/'six_axis_latest_snapshot.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Six-axis report input snapshot:',D)
