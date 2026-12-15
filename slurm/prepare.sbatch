#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-prepare
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
mkdir -p /fs/scratch/PAS2836/hananemoussa/parametric_memory_analysis/cache /fs/scratch/PAS2836/hananemoussa/parametric_memory_analysis/venvs
export PYTHONNOUSERSITE=1
export HF_TOKEN_PATH=/users/PAA0201/hananemoussa/.cache/huggingface/token
export PYTHONDONTWRITEBYTECODE=1
export UV_CACHE_DIR="$ROOT/.cache/uv"
export HF_HOME="$ROOT/.cache/huggingface"
export HF_HUB_DISABLE_XET=1
export OMP_NUM_THREADS=4
if [ ! -x "$ROOT/.venvs/ga/bin/python" ]; then
  uv venv --python /apps/python/3.10/bin/python3 "$ROOT/.venvs/ga"
fi
if [ ! -f environments/ga.lock ]; then
  uv pip compile environments/ga.in --output-file environments/ga.lock --generate-hashes
fi
uv pip sync --python "$ROOT/.venvs/ga/bin/python" environments/ga.lock
export PYTHONPATH="$ROOT/src:$ROOT/third_party/ga"
uv pip freeze --python "$ROOT/.venvs/ga/bin/python" > reports/ga_environment.freeze.txt
"$ROOT/.venvs/ga/bin/python" scripts/prepare_artifacts.py --config configs/stage0.json --output-root "$ROOT"
