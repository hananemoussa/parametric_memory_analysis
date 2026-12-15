#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-d2l-prepare
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
export UV_CACHE_DIR="$ROOT/.cache/uv"
export UV_PROJECT_ENVIRONMENT="$ROOT/.venvs/d2l"
export HF_HOME="$ROOT/.cache/huggingface"
export HF_TOKEN_PATH=/users/PAA0201/hananemoussa/.cache/huggingface/token
export HF_HUB_DISABLE_XET=1
export DS_BUILD_OPS=0
export OMP_NUM_THREADS=4
export MAX_JOBS=4
if [ ! -x "$ROOT/.venvs/d2l/bin/python" ]; then
  uv venv --python /apps/python/3.10/bin/python3 --seed "$ROOT/.venvs/d2l"
fi
uv pip install --python "$ROOT/.venvs/d2l/bin/python" torch==2.6.0 torchvision==0.21.0 torchaudio==2.6.0 --torch-backend=cu124
uv sync --frozen --no-dev --no-install-project --project "$ROOT/third_party/d2l" --no-build-isolation-package deepspeed
# Exact post-sync overrides from the pinned upstream install.sh.
uv pip install --python "$ROOT/.venvs/d2l/bin/python" tokenizers==0.21.0
uv pip install --python "$ROOT/.venvs/d2l/bin/python" --no-deps https://github.com/Dao-AILab/flash-attention/releases/download/v2.7.4.post1/flash_attn-2.7.4.post1+cu12torch2.6cxx11abiFALSE-cp310-cp310-linux_x86_64.whl
uv pip install --python "$ROOT/.venvs/d2l/bin/python" --no-deps flashinfer-python==0.2.2 --index-url https://flashinfer.ai/whl/cu124/torch2.6
uv pip freeze --python "$ROOT/.venvs/d2l/bin/python" > reports/d2l_environment.freeze.txt
export PYTHONPATH="$ROOT/src:$ROOT/third_party/d2l/src"
"$ROOT/.venvs/d2l/bin/python" scripts/prepare_d2l_artifacts.py --output-root "$ROOT"
