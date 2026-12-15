"""Export research figures directly from frozen scored aggregates; never fill missing cells."""
import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from memory_study.core import file_hash
root=Path(__file__).resolve().parents[1];out=root/'reports/figures';out.mkdir(exist_ok=True);data=root/'reports/analysis_round1_writeup.json';r=json.loads(data.read_text());rows=[]
fig,axes=plt.subplots(1,3,figsize=(11,3.6),layout='constrained');colors={'ga':'#4477AA','d2l':'#CC6677','lift':'#228833'}
for ax,(dataset,kind,title) in zip(axes,[('synthetic','value','Exact value recall'),('qasper','natural','QASPER F1'),('multifieldqa','natural','MultiFieldQA F1')]):
 for i,m in enumerate(['ga','d2l','lift']):
  found=[c for c in r['paired_contrasts'] if c['scope']=='primary' and c['method']==m and c['dataset']==dataset and c['answer_type']==kind and c['probe_variant']=='generation' and c['contrast']=='P-M0']
  if not found:continue
  e=found[0]['estimate'];lo,hi=e['ci95'];mean=e['mean'];ax.errorbar(mean*100,i,xerr=[[max(0,(mean-lo)*100)],[max(0,(hi-mean)*100)]],fmt='o',color=colors[m],capsize=4);rows.append({'dataset':dataset,'method':m,'contrast':'P-M0','families':e['families'],'mean':mean,'ci95_low':lo,'ci95_high':hi});ax.text(.98,i,f"n={e['families']}",transform=ax.get_yaxis_transform(),ha='right',va='center',fontsize=8)
 ax.set_yticks(range(3),['GA','D2L','LIFT']);ax.invert_yaxis();ax.axvline(0,color='gray',linestyle='--',linewidth=1);ax.set_title(title);ax.set_xlabel('Memory-on minus memory-off (points)');ax.grid(axis='x',alpha=.2);ax.margins(x=.35,y=.3)
fig.suptitle('Primary evaluation: family-paired gains and 95% bootstrap intervals',fontsize=12)
fig.savefig(out/'primary_paired_gains.pdf');fig.savefig(out/'primary_paired_gains.png',dpi=180);plt.close(fig)
with (out/'primary_paired_gains.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
cov=json.loads((root/'reports/analysis_plan_coverage.json').read_text());rr=cov['records'];fig,ax=plt.subplots(figsize=(11,14),layout='constrained');y=range(len(rr));ax.barh(y,[v['completed']/v['expected'] for v in rr],color=['#4477AA' if v['panel']=='A' else '#228833' for v in rr]);ax.set_yticks(list(y),[v['axis']+' / '+v['method'] for v in rr],fontsize=7);ax.invert_yaxis();ax.set_xlim(0,1.18)
for i,v in enumerate(rr):ax.text(1.02,i,f"{v['completed']}/{v['expected']}",va='center',fontsize=7)
ax.set_xlabel('Fraction of registered execution units completed (including retained failures)');ax.set_title('Analysis-plan coverage — ongoing results; execution units differ by axis');ax.set_xticks([0,.25,.5,.75,1]);ax.grid(axis='x',alpha=.2);fig.savefig(out/'analysis_plan_coverage.pdf');fig.savefig(out/'analysis_plan_coverage.png',dpi=160);plt.close(fig)
(out/'provenance.json').write_text(json.dumps({'aggregate_sha256':file_hash(data),'coverage_sha256':file_hash(root/'reports/analysis_plan_coverage.json'),'matplotlib':matplotlib.__version__,'primary_caveat':'Recipe-level comparison, not causal writer-type attribution; retained LIFT writer failures count as incorrect. No pooled dataset score.','coverage_caveat':cov['interpretation']},indent=2)+'\n');print('Exported4figures and numeric CSV')
