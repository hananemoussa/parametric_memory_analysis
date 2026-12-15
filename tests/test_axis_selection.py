"""Regressions for scientific probe selection, independent of model execution."""
import json
from memory_study.analysis import round_axes

def test_counterbalanced_edits_and_fixed_anchor_load(tmp_path,monkeypatch):
    root=tmp_path;folder=root/'manifests/analysis_round1/variants';folder.mkdir(parents=True)
    questions=[];primary=[];variants=[];construction=[]
    for family,changed in [('family-a',5),('family-b',9)]:
        construction.append({'family_id':family,'variant':'factual_edit','changed_record_index':changed})
        for variant in ['original','factual_edit','length32000','load512']:
            for index,role in [(1,'anchor'),(changed,'anchor'),(20,'uniform')]:
                if variant in ['original','factual_edit'] and role=='uniform':continue
                qid=f'{family}-{variant}-{index}'
                questions.append({'question_id':qid,'paired_question_id':f'{family}-{index}','record_index':index,'probe_role':role})
                # Record1 always correct; the edited record becomes wrong.
                score=int(index==1 or variant=='original')
                if variant in ['length32000','load512']:
                    score=int((role=='anchor')==(variant=='load512'))
                row={'family_id':family,'source_id':family if variant=='original' else family+'--'+variant,'question_id':qid,'condition':'P','variant':'generation','answer_type':'value','score':score}
                (primary if variant=='original' else variants).append(row)
    (folder/'evaluation.jsonl').write_text(''.join(json.dumps(q)+'\n' for q in questions))
    (folder/'construction.jsonl').write_text(''.join(json.dumps(q)+'\n' for q in construction))
    monkeypatch.setattr(round_axes,'completed_rows',lambda root,scope,method,filename='scores.jsonl': (primary if scope=='primary' else variants if scope=='variants' else []) if method=='ga' else [])
    results=round_axes.collect_axes(root)['cross_axis_contrasts']
    def estimate(axis,contrast):return next(r['estimate'] for r in results if r['method']=='ga' and r['axis']==axis and r['contrast']==contrast)
    joint=estimate('sensitivity','joint_original_and_new_value_success')
    assert joint['families']==2 and joint['mean']==0
    assert estimate('sensitivity','unchanged_anchor_accuracy_change')['mean']==0
    assert estimate('fact_load','load512 - length32000')['mean']==1
