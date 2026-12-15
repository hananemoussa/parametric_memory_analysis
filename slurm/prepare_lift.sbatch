#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-lift-prepare
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=03:00:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$ROOT/src:$ROOT/third_party/lift"
export UV_CACHE_DIR="$ROOT/.cache/uv"
export HF_HOME="$ROOT/.cache/huggingface"
export HF_TOKEN_PATH=/users/PAA0201/hananemoussa/.cache/huggingface/token
export HF_HUB_DISABLE_XET=1
export MAX_JOBS=8
"$ROOT/.venvs/ga/bin/python" scripts/prepare_lift_teacher.py --output-root "$ROOT"
if [ ! -x "$ROOT/.venvs/lift/bin/python" ]; then
 uv venv --python /apps/python/3.10/bin/python3 "$ROOT/.venvs/lift"
fi
if [ ! -f environments/lift_runtime.lock ]; then
 uv pip compile environments/lift_runtime.in --output-file environments/lift_runtime.lock --generate-hashes
fi
uv pip sync --python "$ROOT/.venvs/lift/bin/python" environments/lift_runtime.lock
uv pip freeze --python "$ROOT/.venvs/lift/bin/python" > reports/lift_environment.freeze.txt
"$ROOT/.venvs/lift/bin/python" -c 'import torch, transformers, peft, vllm; from lift.synqa import EverySentenceDataset, EverySentenceStopCallback; print("LIFT native imports OK", torch.__version__,transformers.__version__,peft.__version__,vllm.__version__)'
