#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-stage1
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:1
#SBATCH --mem=112G
#SBATCH --time=02:00:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
METHOD="$1"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_TOKEN_PATH=/users/PAA0201/hananemoussa/.cache/huggingface/token
export OMP_NUM_THREADS=8
if [ "$METHOD" = d2l ]; then
 export PYTHONPATH="$ROOT/src:$ROOT/third_party/d2l/src"
else
 export PYTHONPATH="$ROOT/src:$ROOT/third_party/$METHOD"
fi
nvidia-smi
"$ROOT/.venvs/$METHOD/bin/python" scripts/run_stage1.py --method "$METHOD"
