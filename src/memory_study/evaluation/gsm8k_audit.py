"""Offline GSM8K diagnostics using the pinned upstream extraction implementations.

Keep the original OpenAI marker-required score. Also report both extraction
variants already specified by the pinned lm-eval GSM8K task. Flexible extraction
selects the last numeric expression; it is not a semantic correctness judge.
"""
import ast
import hashlib
import re
import string
import subprocess
from pathlib import Path

import numpy as np
import yaml


def _source(repo, path):
    """Read sparse-checkout omissions from the same local Git commit, offline."""
    target = repo / path
    if target.exists():
        return target.read_text()
    return subprocess.check_output(
        ['git', '-C', str(repo), 'show', 'HEAD:' + path], text=True)


def _definitions(source, names, namespace):
    # Execute the original selected definitions, without importing GPU libraries
    # or the entire harness. Registration is a no-op; function bodies are intact.
    tree = ast.parse(source)
    nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))
             and n.name in names]
    assert {n.name for n in nodes} == set(names)
    future = ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0)
    module = ast.fix_missing_locations(ast.Module(body=[future] + nodes, type_ignores=[]))
    exec(compile(module, '<pinned upstream definitions>', 'exec'), namespace)


class OfficialGSM8KScorers:
    def __init__(self, root):
        root = Path(root)
        harness = root / 'third_party/lm_eval'
        gsm = root / 'third_party/gsm8k'
        extraction = _source(harness, 'lm_eval/filters/extraction.py')
        metrics = _source(harness, 'lm_eval/api/metrics.py')
        original = _source(gsm, 'grade_school_math/dataset.py')
        config = _source(harness, 'lm_eval/tasks/gsm8k/gsm8k.yaml')
        namespace = {'re': re, 'string': string, 'np': np, 'Filter': object,
                     'register_filter': lambda *a, **k: lambda cls: cls}
        _definitions(extraction, ['RegexFilter'], namespace)
        _definitions(metrics, ['exact_match_hf_evaluate'], namespace)
        original_ns = {'re': re}
        # Read the actual upstream constants instead of duplicating its regex.
        for node in ast.parse(original).body:
            if isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id in {'ANS_RE', 'INVALID_ANS'}
                    for t in node.targets):
                exec(compile(ast.Module(body=[node], type_ignores=[]), '<upstream constants>', 'exec'), original_ns)
        _definitions(original, ['extract_answer'], original_ns)
        self.original_extract = original_ns['extract_answer']
        self.invalid = original_ns['INVALID_ANS']
        task = yaml.safe_load(config)
        self.filters = {}
        for spec in task['filter_list']:
            regex = spec['filter'][0]
            assert regex['function'] == 'regex'
            self.filters[spec['name']] = namespace['RegexFilter'](
                **{k: v for k, v in regex.items() if k != 'function'})
        self.metric = namespace['exact_match_hf_evaluate']
        self.metric_kwargs = {k: v for k, v in task['metric_list'][0].items()
                              if k not in {'metric', 'aggregation', 'higher_is_better'}}
        self.provenance = {
            'lm_eval_revision': subprocess.check_output(['git', '-C', str(harness), 'rev-parse', 'HEAD'], text=True).strip(),
            'gsm8k_revision': subprocess.check_output(['git', '-C', str(gsm), 'rev-parse', 'HEAD'], text=True).strip(),
            'source_sha256': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in
                              {'extraction.py': extraction, 'metrics.py': metrics,
                               'dataset.py': original, 'gsm8k.yaml': config}.items()},
            'loading': 'Original upstream definition bodies; no-op registration and Filter base shim; sparse files read from local Git HEAD.',
            'flexible_limit': 'Last numeric expression can be incidental, an unfinished calculation, or a wrong unit. Not semantic grading.',
        }

    def score(self, response, reference, resource_status='ok'):
        gold = self.original_extract(reference)
        assert gold != self.invalid, 'Malformed GSM8K reference must never match an invalid prediction'
        extracted = self.original_extract(response)
        result = {'gold': gold, 'original_extracted': extracted,
                  'marker_parseable': extracted != self.invalid,
                  'original_strict': resource_status == 'ok' and extracted == gold}
        for name, filt in self.filters.items():
            answer = list(filt.apply([[response]], [{}]))[0][0]
            value = self.metric(predictions=[answer], references=[reference], **self.metric_kwargs)['exact_match']
            key = name.replace('-', '_')
            result[key + '_extracted'] = answer
            result[key] = resource_status == 'ok' and bool(value)
        return result
