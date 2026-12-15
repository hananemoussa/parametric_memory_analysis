#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-lift-requests
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:30:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$ROOT/.cache/huggingface" UV_CACHE_DIR="$ROOT/.cache/uv"
export PYTHONPATH="$ROOT/src:$ROOT/third_party/lift"
"$ROOT/.venvs/lift/bin/python" - <<'PY'
import urllib.request
from pathlib import Path
from memory_study.core import file_hash,write_json
root=Path.cwd();url='https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl';path=root/'.cache/en_core_web_sm-3.8.0-py3-none-any.whl'
if not path.exists():
 temporary=path.with_suffix('.tmp');urllib.request.urlretrieve(url,temporary);temporary.replace(path)
write_json(root/'reports/lift_spacy_model.json',{'url':url,'sha256':file_hash(path),'version':'3.8.0'},immutable=True)
PY
uv pip install --python "$ROOT/.venvs/lift/bin/python" --no-deps "$ROOT/.cache/en_core_web_sm-3.8.0-py3-none-any.whl"
"$ROOT/.venvs/lift/bin/python" scripts/prepare_lift_requests.py
