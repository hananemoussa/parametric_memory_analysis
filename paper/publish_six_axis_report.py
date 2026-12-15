"""Validate and publish the built report and its frozen, reproducible source bundle."""
from pathlib import Path
import json,hashlib,subprocess,re,shutil,zipfile,datetime
P=Path(__file__).resolve().parent
pdf=P/'build_six_axis/parametric_memory_six_axis_report.pdf'
log=(P/'build_six_axis/parametric_memory_six_axis_report.log').read_text()
assert 'Overfull' not in log
text=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
assert 'Disabled' not in text and not re.search(r'\bM0\b',text)
for term in ['Still missing.','New: November 19 results.','Native single','PEFT single','Same-text control','64-token match','extrapolated from 30']:
 assert term in text,term
assert 'No completed cross-LoRA MuSiQue comparison' not in text
for section in ['Information retention','Memory sensitivity','Capacity and context scaling','Compositionality','Capability preservation','Retrieval complementarity and efficiency']:assert section in text
snapshot=json.loads((P/'six_axis_update_snapshot.json').read_text());d=P/snapshot['directory'];validation=json.loads((d/'report_validation.json').read_text());assert validation['status']=='ok'
info=subprocess.check_output(['pdfinfo',str(pdf)],text=True);pages=int(re.search(r'Pages:\s+(\d+)',info)[1])
validation.update(pages=pages,pdf_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),published_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),layout='no overfull boxes; composition page visually reviewed',old_reports_preserved=True)
(P/'six_axis_pdf_validation.json').write_text(json.dumps(validation,indent=2)+'\n')
shutil.copy2(pdf,P/pdf.name)
with zipfile.ZipFile(P/'parametric_memory_six_axis_source.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ['parametric_memory_six_axis_report.tex','build_six_axis_report.py','collect_six_axis_update.py','render_six_axis_update.py','publish_six_axis_report.py','refresh_six_axis_report_inputs.py','six_axis_inputs.tex','six_axis_latest_snapshot.json','six_axis_update_snapshot.json','six_axis_report_provenance.json','six_axis_pdf_validation.json','data/results_snapshot.json']:
  z.write(P/name,name)
 for folder in [d,P/json.loads((P/'six_axis_latest_snapshot.json').read_text())['directory']]:
  for f in sorted(folder.rglob('*')):
   if f.is_file():z.write(f,str(f.relative_to(P)))
with zipfile.ZipFile(P/'parametric_memory_six_axis_source.zip') as z:assert z.testzip() is None
print('Published',pages,'pages; snapshot',snapshot['created_utc'],';',snapshot['score_rows'],'scored reads')
