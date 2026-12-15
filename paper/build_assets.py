"""Build paper tables and vector figures from a frozen report plus sealed scored rows.
No model execution, test-set selection, or modifications to evaluation artifacts.
"""
import json,csv,collections,hashlib,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'paper';sys.path.insert(0,str(ROOT/'src'))
from memory_study.evaluation.metrics import paired_cluster_interval
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
D=json.loads((P/'data/results_snapshot.json').read_text());T=D['table'];C=D['paired_contrasts'];A=D['axis_details']
COL={'ga':'#438EDB','d2l':'#16B3A8','lift':'#EF3B79'};LABEL={'ga':'GA','d2l':'D2L','lift':'LIFT'};METHODS=list(COL)
plt.rcParams.update({'font.family':'serif','font.serif':['STIXGeneral','DejaVu Serif'],'mathtext.fontset':'stix','font.size':9,'axes.titlesize':10,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'grid.color':'#dddddd','grid.linewidth':.5,'pdf.fonttype':42,'ps.fonttype':42,'savefig.bbox':'tight'})
provenance={};numeric={}
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(fig,name,data):
 fig.savefig(P/f'figures/{name}.pdf');fig.savefig(P/f'figures/{name}.png',dpi=190);plt.close(fig);numeric[name]=data

def one(**kw):
 rows=[r for r in T if all(r.get(k)==v for k,v in kw.items())];assert len(rows)==1,(kw,len(rows));return rows[0]
def primary(m,ds,c,kind='natural',probe='generation',budget=None):return one(scope='primary',method=m,dataset=ds,condition=c,answer_type=kind,probe_variant=probe,retrieval_budget=budget)
def mean(rows,key='score'):
 g=collections.defaultdict(list)
 for r in rows:
  if r.get(key) is not None:g[r['family_id']].append(r[key])
 return sum(sum(v)/len(v) for v in g.values())/len(g) if g else None

def rows(scope,m,pred=False):
 folder=ROOT/'reports/analysis_round1'/('' if scope=='primary' else scope);rr=[]
 for p in sorted(folder.glob(m+'-*.json')):
  report=json.loads(p.read_text())
  if report['status'] not in ['ok','completed_with_failures']:continue
  f=ROOT/'results/analysis_round1'/report['run_id']/('predictions.jsonl' if pred else 'scores.jsonl')
  provenance[str(f.relative_to(ROOT))]=h(f)
  with f.open() as stream:rr.extend(json.loads(l) for l in stream)
 return rr
Q={}
for scope in ['','variants']:
 p=ROOT/'manifests/analysis_round1'/scope/'evaluation.jsonl';provenance[str(p.relative_to(ROOT))]=h(p)
 with p.open() as f:Q.update({q['question_id']:q for q in map(json.loads,f)})
construction={r['source_id']:r for r in map(json.loads,(ROOT/'manifests/analysis_round1/variants/construction.jsonl').read_text().splitlines())}
raw={m:rows('primary',m) for m in METHODS};var={m:rows('variants',m) for m in METHODS}
# Primary natural-memory figure: each comparison uses the method's own controls.
fig,axes=plt.subplots(1,2,figsize=(3.3,2.05),sharey=True,layout='constrained');values=[]
for ax,ds,title in zip(axes,['qasper','multifieldqa'],['QASPER','MultiFieldQA']):
 for i,m in enumerate(METHODS):
  pp,ww,off=[primary(m,ds,c)['mean_over_families']*100 for c in ['P','W','M0']]
  ax.plot([ww,pp],[i,i],c=COL[m],lw=1.4);ax.scatter(ww,i,facecolor='white',edgecolor=COL[m],s=29,zorder=3);ax.scatter(pp,i,c=COL[m],s=29,zorder=4);ax.scatter(off,i,c='#666666',marker='x',s=20,zorder=3);values.append(dict(method=m,dataset=ds,P=pp,W=ww,M0=off))
 ax.set_title(title);ax.set_xlabel('F1 (0–100)');ax.set_xlim(-1,40);ax.grid(axis='x');ax.set_yticks(range(3),[LABEL[m] for m in METHODS]);ax.invert_yaxis()
axes[0].text(0,-.42,'● correct   ○ wrong   × disabled',transform=axes[0].transAxes,fontsize=8)
save(fig,'specificity',values)
# Detailed diagnostics: raw metric values, invalid outputs, and teacher coverage.
diag=[];coverage=[];strata=[]
cv={r['question_id']:r for r in map(json.loads,(ROOT/'reports/analysis_round1/lift_supervision_coverage.jsonl').read_text().splitlines()) if r['split']=='test'}
for m,rr in raw.items():
 for c in ['M0','P','W','C','O']:
  for kind in ['category','value']:
   for probe in ['generation','choice']:
    ss=[r for r in rr if r['dataset']=='synthetic' and r['condition']==c and r['answer_type']==kind and r['variant']==probe and r['score'] is not None]
    diag.append({'method':m,'condition':c,'answer_type':kind,'probe':probe,'families':len({r['family_id'] for r in ss}),'rows':len(ss),'accuracy':mean(ss),'suffix_accuracy':mean(ss,'suffix_accuracy') if kind=='value' and probe=='generation' else None,'answer_nll_valid':mean([r for r in ss if r['resource_status']=='ok'],'gold_answer_nll_mean'),'invalid_fraction':sum(r.get('parsing_status')=='invalid_output' for r in ss)/len(ss) if ss else None})
 for group in ['extractive_only','abstractive_only','mixed_or_other']:
  def label(r):
   tt=set(Q[r['question_id']].get('annotation_types',[]));return 'extractive_only' if tt=={'extractive'} else 'abstractive_only' if tt=={'abstractive'} else 'mixed_or_other'
  for c in ['M0','P','W']:
   ss=[r for r in rr if r['dataset']=='qasper' and r['condition']==c and r['variant']=='generation' and label(r)==group]
   strata.append({'method':m,'group':group,'condition':c,'families':len({r['family_id'] for r in ss}),'questions':len(ss),'family_f1':mean(ss)})
for covered in [True,False]:
 ss=[r for r in raw['lift'] if r['dataset']=='synthetic' and r['condition']=='P' and r['answer_type']=='value' and r['variant']=='generation' and r['question_id'] in cv and cv[r['question_id']]['covered_in_answer']==covered]
 coverage.append({'covered':covered,'facts':len(ss),'families':len({r['family_id'] for r in ss}),'correct':sum(r['score'] for r in ss),'fact_micro_accuracy':sum(r['score'] for r in ss)/len(ss) if ss else None})
# Curves explicitly use fixed anchor questions. Position uses only the moved record.
curves=[]
for m in METHODS:
 for axis,variants in [('length',['original','length16384','length32000','length64000','length128000']),('load',['length32000','load128','load512']),('position',['position10','position50','position90'])]:
  for v in variants:
   rr=raw[m] if v=='original' else var[m]
   ss=[r for r in rr if r['condition']=='P' and r['variant']=='generation' and r['answer_type']=='value' and r['dataset']=='synthetic' and (v=='original' or r['source_id'].endswith('--'+v)) and Q[r['question_id']].get('probe_role','anchor')=='anchor']
   if axis=='position':ss=[r for r in ss if Q[r['question_id']]['record_index']==construction[r['source_id']]['moved_record_index']]
   g=collections.defaultdict(list)
   for r in ss:g[r['family_id']].append(r['score'])
   curves.append({'method':m,'axis':axis,'variant':v,**paired_cluster_interval(g)})
fig,axes=plt.subplots(1,3,figsize=(6.8,2.1),layout='constrained');xs={'length':[4.096,16.384,32,64,128],'load':[32,128,512],'position':[10,50,90]}
for ax,axis,title,xlab in zip(axes,['length','load','position'],['(a) Context length','(b) Number of facts','(c) Fact position'],['Context tokens (thousands)','Facts in a 32K-token context','Position in 16K-token context (%)']):
 for m in METHODS:
  rr=[r for r in curves if r['method']==m and r['axis']==axis];xx=xs[axis];yy=[100*r['mean'] for r in rr]
  ax.plot(xx,yy,marker={'ga':'s','d2l':'D','lift':'o'}[m],ms=3.5,lw=1.3,color=COL[m],label=LABEL[m]);ax.fill_between(xx,[100*r['ci95'][0] for r in rr],[100*r['ci95'][1] for r in rr],color=COL[m],alpha=.12,lw=0)
 ax.set_title(title);ax.set_xlabel(xlab);ax.set_ylim(-1,65 if axis=='position' else 28);ax.grid();ax.set_xticks(xs[axis])
 if axis in ['length','load']:ax.set_xscale('log',base=2);ax.set_xticks(xs[axis]);ax.set_xticklabels(['4','16','32','64','128'] if axis=='length' else ['32','128','512'])
axes[0].set_ylabel('Exact-value accuracy (%)');axes[0].legend(frameon=False,fontsize=7)
save(fig,'scaling',curves)
# Hybrid effect, paired family intervals, fixed BM25 budget; no post-test best budget.
fig,axes=plt.subplots(1,2,figsize=(3.3,2.05),sharey=True,layout='constrained');values=[]
for ax,ds,title in zip(axes,['qasper','multifieldqa'],['QASPER','MultiFieldQA']):
 for i,m in enumerate(METHODS):
  r=next(r for r in C if r['scope']=='primary' and r['method']==m and r['dataset']==ds and r['contrast']=='H-R' and r['retrieval_budget']==1024);e=r['estimate'];x=e['mean']*100;lo,hi=[v*100 for v in e['ci95']];ax.errorbar(x,i,xerr=[[x-lo],[hi-x]],fmt='o',ms=4,c=COL[m],capsize=2);values.append(r)
 ax.axvline(0,c='#888888',ls='--',lw=.7);ax.set_title(title);ax.set_xlim(-35,30);ax.set_yticks(range(3),[LABEL[m] for m in METHODS]);ax.invert_yaxis();ax.grid(axis='x');ax.set_xlabel('Adapter + retrieval − retrieval (F1)')
save(fig,'retrieval',values)
# Preservation effects: negative values are worse.
fig,axes=plt.subplots(1,3,figsize=(6.8,1.95),sharey=True,layout='constrained');values=[]
for ax,ds,title in zip(axes,['gsm8k','ifeval','mmlu_pro'],['GSM8K','IFEval (strict)','MMLU-Pro (98 questions)']):
 for i,m in enumerate(METHODS):
  r=next(r for r in C if r['scope']=='preservation' and r['method']==m and r['dataset']==ds);e=r['estimate'];x=100*e['mean'];lo,hi=[100*v for v in e['ci95']];ax.errorbar(x,i,xerr=[[x-lo],[hi-x]],fmt='o',c=COL[m],ms=5,capsize=3);values.append(r)
 ax.axvline(0,c='#888888',ls='--',lw=.7);ax.axvline(-3,c='#aaaaaa',ls=':',lw=.7);ax.set_title(title);ax.set_xlim(-62,3);ax.set_yticks(range(3),[LABEL[m] for m in METHODS]);ax.invert_yaxis();ax.grid(axis='x');ax.set_xlabel('With adapter − without adapter (pp)')
save(fig,'preservation',values)
# Complete LIFT merger sweep; exact value retention versus isolated singleton.
fig,axes=plt.subplots(1,2,figsize=(3.3,2.3),sharey=True,layout='constrained');values=[];rulecolors={'sum':'#438EDB','mean':'#E9A227','svd_sum':'#16B3A8','ties':'#EF3B79'}
for ax,rank,title in zip(axes,[8,128],['Rank 8','Rank 128']):
 for rule in rulecolors:
  rr=[r for r in A['composition'] if r['method']=='lift' and r['config']['rank']==rank and r['config']['rule']==rule];rr.sort(key=lambda r:r['config']['blocks']);xx=[r['config']['blocks'] for r in rr];yy=[100*r['estimate']['mean'] for r in rr];ax.plot(xx,yy,marker='o',ms=3,color=rulecolors[rule],label={'sum':'Sum','mean':'Mean','svd_sum':'SVD-sum','ties':'TIES'}[rule],lw=1.2);values+=rr
 ax.axhline(0,c='#777777',ls='--',lw=.7);ax.set_xticks([1,2,4]);ax.set_xlabel('Adapters combined');ax.set_title(title);ax.grid();ax.set_ylim(-27,4)
axes[0].set_ylabel('Change from separate adapters (pp)');axes[1].legend(frameon=False,fontsize=7,loc='lower left')
save(fig,'composition',values)
# Measured memory footprint and writing phases, not fictitious end-to-end costs.
mem=[]
for m in METHODS:
 for scope in ['primary','variants']:
  folder=ROOT/'reports/analysis_round1'/('' if scope=='primary' else scope)
  for report_path in sorted(folder.glob(m+'-*.json')):
   status=json.loads(report_path.read_text())
   if status['status'] not in ['ok','completed_with_failures']:continue
   out=ROOT/'results/analysis_round1'/status['run_id']
   if m=='lift':
    sources=[json.loads(l) for l in (ROOT/'manifests/analysis_round1'/('' if scope=='primary' else scope)/'shards'/f"{status['shard']:03d}"/'sources.jsonl').read_text().splitlines()]
    candidates=[ROOT/'artifacts/lift_handles'/f"{s['source_id']}.json" for s in sources if s['source_id'].startswith('round1-synthetic-')]
   else:candidates=list(out.glob('write-round1-synthetic-*.json'))
   for f in candidates:
    if not f.exists():continue
    w=json.loads(f.read_text());handle=w.get('handle')
    if not handle:continue
    sid=handle['source_id'];variant=sid.split('--')[1] if '--' in sid else 'original'
    if variant not in ['original','length16384','length32000','length64000','length128000']:continue
    record=w if m=='lift' else json.loads((Path(handle['artifact_path']).parent/'record.json').read_text())
    mem.append({'method':m,'source_id':sid,'variant':variant,'bytes':record['serialized_bytes'],'writer_phase_seconds':record.get('training_seconds_cached_qa') if m=='lift' else record.get('write_inference_seconds'),'teacher_generation_seconds':record.get('teacher_generation_seconds'),'statistics_bytes':record.get('statistics_bytes',0),'memory_hash':handle['artifact_hash']})
mem=list({(x['method'],x['source_id']):x for x in mem}.values());fig,axes=plt.subplots(1,2,figsize=(6.8,2.2),layout='constrained');summ=[]
for m in METHODS:
 yy=[];tt=[]
 for v in ['original','length16384','length32000','length64000','length128000']:
  rr=[r for r in mem if r['method']==m and r['variant']==v];yy.append(statistics.median(r['bytes']/2**20 for r in rr));tt.append(statistics.median(r['writer_phase_seconds'] for r in rr));summ.append({'method':m,'variant':v,'sources':len(rr),'median_mib':yy[-1],'median_writer_phase_s':tt[-1]})
 for ax,vals in zip(axes,[yy,tt]):ax.plot(xs['length'],vals,marker='o',ms=4,color=COL[m],label=LABEL[m])
for ax,title,ylab in zip(axes,['(a) Stored adapter','(b) Adapter creation time'],['Adapter size (MiB)','Time (seconds)']):
 ax.set_xscale('log',base=2);ax.set_yscale('log');ax.set_xticks(xs['length']);ax.set_xticklabels(['4','16','32','64','128']);ax.set_xlabel('Context tokens (thousands)');ax.set_ylabel(ylab);ax.set_title(title);ax.grid()
axes[0].legend(frameon=False);save(fig,'storage_writing',summ)
# Standalone PanelB figure, not a cross-backbone ranking.
b=A['panel_b_entigraph_extensions'];fig,axes=plt.subplots(1,2,figsize=(6.8,2.2),layout='constrained')
for role,label,color in [('entigraph_base','Llama base','#438EDB'),('entigraph','EntiGraph','#EF3B79')]:
 closed=next(r['unconditional_accuracy'] for r in A['panel_b_entigraph']['table'] if r['role']==role and r['variant']=='original')
 for retr,ls,marker in [('bm25','-','o'),('dense','--','s')]:
  rr=sorted([r for r in b['retrieval_table'] if r['role']==role and r['retriever']==retr],key=lambda r:r['budget']);xx=[r['budget'] for r in rr]
  axes[0].plot(xx,[r['accuracy']*100 for r in rr],c=color,ls=ls,marker=marker,ms=4,label=label+' / '+retr.upper());axes[1].plot(xx,[r['invalid']/r['eligible_completed']*100 for r in rr],c=color,ls=ls,marker=marker,ms=4)
 axes[0].axhline(closed*100,c=color,lw=.8,ls=':')
for ax,title,ylab in zip(axes,['(a) Answer accuracy','(b) Invalid answers'],['Accuracy (%)','Invalid outputs (%)']):ax.set_title(title);ax.set_xlabel('Retrieved tokens');ax.set_xticks([512,1024,2048]);ax.set_ylabel(ylab);ax.grid()
axes[0].legend(frameon=False,fontsize=7,ncol=2,loc='lower right');save(fig,'entigraph',b['retrieval_table'])
# Stale answers use exact frozen original/new values for each edited source.
stale=[]
for m in METHODS:
 rr=rows('variants',m,pred=True);ss=[r for r in rr if r['condition']=='P' and r['variant']=='generation' and r['source_id'].endswith('--factual_edit') and Q[r['question_id']]['answer_type']=='value' and Q[r['question_id']]['record_index']==construction[r['source_id']]['changed_record_index']]
 assert len(ss)==64
 old=[float(r['resource_status']=='ok' and r['raw_output'].strip()==construction[r['source_id']]['old_value']) for r in ss];new=[float(r['resource_status']=='ok' and r['raw_output'].strip()==construction[r['source_id']]['new_value']) for r in ss]
 stale.append({'method':m,'families':64,'stale_answer_rate':sum(old)/64,'new_answer_rate':sum(new)/64})
# Machine-readable diagnostics and chart data provide an audit trail.
for name,obj in [('diagnostics',diag),('qasper_strata',strata),('teacher_coverage_primary',coverage),('stale_answers',stale),('memory_records',mem),('figure_values',numeric)]:
 (P/f'data/{name}.json').write_text(json.dumps(obj,indent=2)+'\n')
# TeX tables: numbers come only from the frozen snapshot.
def tex_table(name,header,rows):
 (P/f'generated/{name}.tex').write_text('\\begin{tabular}{'+('l'+'r'*(len(header)-1))+'}\n\\toprule\n'+' & '.join(header)+' \\\\\n\\midrule\n'+'\n'.join(' & '.join(row)+' \\\\' for row in rows)+'\n\\bottomrule\n\\end{tabular}\n')
fmt=lambda x:'--' if x is None else f'{100*x:.1f}'
tex_table('primary',['Method','Category',r'\shortstack{Exact\\value}',r'\shortstack{Multiple\\choice}','QASPER','MFQA'],[[LABEL[m],fmt(primary(m,'synthetic','P','category')['mean_over_families']),fmt(primary(m,'synthetic','P','value')['mean_over_families']),fmt(primary(m,'synthetic','P','value','choice')['mean_over_families']),fmt(primary(m,'qasper','P')['mean_over_families']),fmt(primary(m,'multifieldqa','P')['mean_over_families'])] for m in METHODS])
tex_table('preservation',['Method','GSM8K','IFEval','MMLU-Pro'],[[LABEL[m]]+[fmt(one(scope='preservation',method=m,dataset=ds,condition='M0')['mean_over_families'])+' $\\to$ '+fmt(one(scope='preservation',method=m,dataset=ds,condition='P')['mean_over_families']) for ds in ['gsm8k','ifeval','mmlu_pro']] for m in METHODS])
tex_table('sensitivity',['Method',r'\shortstack{Both\\correct}',r'\shortstack{Unchanged\\facts $\Delta$}',r'\shortstack{Old\\answer}',r'\shortstack{New\\answer}'],[[LABEL[m]]+[fmt(next(x['estimate']['mean'] for x in A['cross_axis_contrasts'] if x['method']==m and x['contrast']==c)) for c in ['joint_original_and_new_value_success','unchanged_anchor_accuracy_change']]+[fmt(next(x[k] for x in stale if x['method']==m)) for k in ['stale_answer_rate','new_answer_rate']] for m in METHODS])
tex_table('babilong',['Method','qa1','qa2','qa3'],[[LABEL[m]]+[fmt(one(scope='benchmarks',method=m,dataset='babilong/'+task,condition='P')['mean_over_families']) for task in ['qa1','qa2','qa3']] for m in METHODS])
tex_table('granularity',['Method','Probe','Acc.','Invalid','NLL'],[[LABEL[x['method']],x['answer_type']+'/'+('gen' if x['probe']=='generation' else 'choice'),fmt(x['accuracy']),fmt(x['invalid_fraction']),'--' if x['answer_nll_valid'] is None else f"{x['answer_nll_valid']:.2f}"] for x in diag if x['condition']=='P'])
tex_table('natural_strata',['Method','Stratum','$n$ sources','P F1'],[[LABEL[x['method']],x['group'].replace('_',' '),str(x['families']),fmt(x['family_f1'])] for x in strata if x['condition']=='P'])
# Read cost table does not include writing/indexing or compare different output lengths.
tex_table('read_cost',['Reader','Condition','Seconds'],[[LABEL.get(m,m.title()),x['condition'],f"{x['median_seconds']:.3f}"] for m,v in A['cost_measurements'].items() for x in v['summary'] if x['batch_size']==1 and not x['prefix_cache'] and x['condition']!='M0'])
# provenance for all displayed figures plus consumed raw scores/predictions.
(P/'data/asset_provenance.json').write_text(json.dumps({'snapshot_sha256':h(P/'data/results_snapshot.json'),'script_sha256':h(__file__),'sources':provenance,'figures':{p.name:h(p) for p in sorted((P/'figures').glob('*.pdf'))},'statistics':'Existing family-paired intervals; additional descriptive curves use 10,000 source-family bootstrap draws. Teacher-coverage strata are fact-micro descriptive, not causal.'},indent=2)+'\n')
print('Paper assets complete:',len(numeric),'figures; diagnostics, tables, and provenance exported.')
