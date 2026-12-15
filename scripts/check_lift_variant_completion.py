"""Infrastructure recovery barrier: require all registered variant evaluations processed."""
import json
from pathlib import Path
from memory_study.core import write_json
root=Path(__file__).resolve().parents[1];states={i:json.loads((root/'reports/analysis_round1/variants'/f'lift-{i:03d}.json').read_text())['status'] for i in range(32)};ok=all(s in ['ok','completed_with_failures'] for s in states.values());write_json(root/'reports/analysis_round1/lift_variant_completion.json',{'status':'ok' if ok else 'incomplete','states':states});assert ok,states
