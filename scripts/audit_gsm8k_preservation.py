"""Read-only response audit; write separate diagnostics, never replace old results."""
import argparse
import collections
import datetime
import hashlib
import json
import statistics
from pathlib import Path

from memory_study.core import digest, file_hash
from memory_study.evaluation.gsm8k_audit import OfficialGSM8KScorers


def rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    scorer = OfficialGSM8KScorers(root)
    from transformers import AutoTokenizer
    prep = json.loads((root / 'reports/artifact_preparation.json').read_text())
    tok = AutoTokenizer.from_pretrained(prep['models']['reader']['local_path'], local_files_only=True)
    probes = {r['probe_id']: r for r in rows(root / 'manifests/six_axis/preservation/probes.jsonl') if r['dataset'] == 'gsm8k'}
    assert len(probes) == 96
    checks = collections.Counter()
    audited = {}
    inputs = []
    manifests = {}
    for status_path in sorted((root / 'reports/six_axis/preservation').glob('*.json')):
        status = json.loads(status_path.read_text())
        method, run = status.get('method'), status.get('run_id')
        if method not in ['ga', 'd2l', 'lift'] or not run:
            continue
        study = root / 'manifests/six_axis/preservation/shards' / f"{status['shard']:04d}"
        if status['shard'] not in manifests:
            sources = rows(study / 'sources.jsonl')
            if not any(s['source_id'].startswith('qasper-') for s in sources):
                continue
            manifests[status['shard']] = {r['read_id']: r for r in rows(study / 'reads.jsonl') if r['dataset'] == 'gsm8k'}
        read_manifest = manifests[status['shard']]
        result = root / 'results/six_axis/preservation' / run
        predictions = result / 'predictions.jsonl'
        if not predictions.exists():
            continue
        selected = [r for r in rows(predictions) if r['dataset'] == 'gsm8k' and r['source_id'].startswith('qasper-')]
        if not selected:
            continue
        scores = {r['read_id']: r for r in rows(result / 'scores.jsonl') if r['dataset'] == 'gsm8k'}
        compat = json.loads((result / 'compatibility.json').read_text())
        assert compat['source_free_logit_max_abs_vs_plain'] == 0
        assert status['compatibility_passed'] and status['memories_verified_unchanged']
        checks['completed_runs_with_source_free_parity_and_unchanged_memory'] += 1
        if method == 'd2l':
            assert compat['all_reader_tensor_values_and_dtypes_equal']
            assert compat['native_cache_tokens_equal']
            checks['d2l_runs_with_saved_tensor_and_native_cache_parity'] += 1
        inputs.append({'status': str(status_path.relative_to(root)), 'status_sha256': file_hash(status_path),
                       'predictions': str(predictions.relative_to(root)), 'predictions_sha256': file_hash(predictions),
                       'compatibility_sha256': file_hash(result / 'compatibility.json')})
        for r in selected:
            qid = r['question_id'].split('::')[-1]
            q = probes[qid]
            request = read_manifest[r['read_id']]
            assert r['prompt_hash'] == digest(request['prompt_token_ids'])
            expected = tok.apply_chat_template([{'role': 'user', 'content': q['question']}], tokenize=True, add_generation_prompt=True)
            assert request['prompt_token_ids'] == expected
            assert request['request']['max_new_tokens'] == 1024
            assert request['stop_strings'] == q['stop_strings']
            assert request['evidence_hash'] is None
            checks['frozen_prompt_and_budget_matches'] += 1
            if r['condition'] == 'B':
                assert r['memory_hash'] is None and r['method'] == 'base'
            elif r['resource_status'] == 'ok':
                assert r['memory_hash'] == status['memory_hashes'][r['source_id']]
                assert r['method'] == method
                checks['adapted_memory_hash_matches'] += 1
            if r['resource_status'] == 'ok':
                decoded = tok.decode(r['generated_token_ids'], skip_special_tokens=True)
                raw = decoded
                for stop in q['stop_strings']:
                    raw = raw.split(stop)[0]
                assert raw == r['raw_output']
                assert r['generated_tokens'] == len(r['generated_token_ids'])
                assert r['output_limit_hit'] == (r['generated_tokens'] >= 1024)
                checks['saved_token_decode_and_stop_matches'] += 1
            else:
                decoded = ''
            metrics = scorer.score(r['raw_output'], q['answers'][0], r['resource_status'])
            assert float(metrics['original_strict']) == scores[r['read_id']]['score']
            checks['original_scores_reproduced'] += 1
            record = {k: r[k] for k in ['run_id', 'read_id', 'source_id', 'question_id', 'condition', 'resource_status', 'prompt_hash', 'memory_hash']}
            record.update(method=method, probe_id=qid, **metrics,
                          generated_tokens=r.get('generated_tokens'), output_limit_hit=r.get('output_limit_hit', False),
                          empty_output=not r['raw_output'].strip(),
                          stopped_at_question=('Question:' in decoded),
                          response_sha256=hashlib.sha256(r['raw_output'].encode()).hexdigest(),
                          raw_output=r['raw_output'], question=q['question'].rsplit('Question:', 1)[-1].removesuffix('\nAnswer:').strip())
            key = (method, r['source_id'], qid, r['condition'])
            assert key not in audited
            audited[key] = record
    for (method, source, probe, condition), record in audited.items():
        other = audited[(method, source, probe, 'P' if condition == 'B' else 'B')]
        assert record['prompt_hash'] == other['prompt_hash']
        checks['paired_identical_prompts'] += 1
    groups = collections.defaultdict(list)
    for r in audited.values():
        groups[r['method'], r['condition']].append(r)
    summary = {}
    for (method, condition), rr in sorted(groups.items()):
        n = len(rr)
        ok = [r for r in rr if r['resource_status'] == 'ok']
        per_document = collections.Counter(r['source_id'] for r in rr)
        assert set(per_document.values()) == {96}
        summary[method + '/' + condition] = {
            'documents': len(per_document), 'unique_probes': len({r['probe_id'] for r in rr}), 'responses': n,
            'resource_status': dict(collections.Counter(r['resource_status'] for r in rr)),
            **{metric + '_pct': 100 * sum(r[metric] for r in rr) / n for metric in ['original_strict', 'strict_match', 'flexible_extract']},
            'successful_writes_flexible_pct': 100 * sum(r['flexible_extract'] for r in ok) / len(ok),
            'parseable_marker_count': sum(r['marker_parseable'] for r in ok),
            'empty_count_successful_reads': sum(r['empty_output'] for r in ok),
            'output_limit_count': sum(r['output_limit_hit'] for r in ok),
            'stopped_at_question_count': sum(r['stopped_at_question'] for r in ok),
            'median_generated_tokens': statistics.median(r['generated_tokens'] for r in ok),
            'flexible_correct_without_parseable_marker': sum(r['flexible_extract'] and not r['marker_parseable'] for r in ok),
            'strict_correct_but_flexible_incorrect': sum(r['original_strict'] and not r['flexible_extract'] for r in ok),
        }
    examples = []
    for method in ['ga', 'd2l', 'lift']:
        candidates = groups[method, 'P']
        for category, predicate in [
            ('recovered_numeric_answer_without_marker', lambda r: r['flexible_extract'] and not r['original_strict'] and len(r['raw_output']) < 350),
            ('incorrect_numeric_or_unfinished_answer', lambda r: not r['flexible_extract'] and not r['original_strict'] and r['resource_status'] == 'ok' and 0 < len(r['raw_output']) < 350),
            ('empty', lambda r: r['empty_output'] and r['resource_status'] == 'ok'),
            ('output_limit', lambda r: r['output_limit_hit']),
        ]:
            chosen = sorted([r for r in candidates if predicate(r)], key=lambda r: digest([method, category, r['read_id']]))[:8]
            examples.extend({'category': category, **r} for r in chosen)
    (out / 'response_audit.jsonl').write_text(''.join(json.dumps({k: v for k, v in r.items() if k not in ['raw_output', 'question']}, sort_keys=True) + '\n' for r in audited.values()))
    (out / 'examples.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in examples))
    report = {'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'scope': 'Completed six-axis QASPER document adapters; original 96 fixed GSM8K probes',
              'raw_predictions_unchanged': True, 'statistical_unit': '96 questions repeated across document adapters, not independent thousands of questions',
              'scorers': scorer.provenance, 'checks': dict(checks), 'summary': summary, 'inputs': inputs,
              'limitations': ['No new GPU inference performed; saved compatibility gates and code inspection do not prove absence of every runtime defect.',
                              'D2L used nominal 512-token writing chunks, unlike the authors main evaluation override of 8192.',
                              'Flexible extraction is a published final-number heuristic, not semantic verification of reasoning or units.'],
              'implementation_sha256': {str(p.relative_to(root)): file_hash(p) for p in [Path(__file__), root / 'src/memory_study/evaluation/gsm8k_audit.py']}}
    (out / 'summary.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'checks': dict(checks), 'summary': summary}, indent=2))


if __name__ == '__main__':
    main()
