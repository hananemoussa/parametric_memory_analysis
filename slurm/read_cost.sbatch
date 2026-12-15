#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-read-cost
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --time=00:30:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
METHOD="$1"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-${SLURM_JOB_ID}"
if [ "$METHOD" = d2l ]; then
 export PYTHONPATH="$ROOT/src:$ROOT/third_party/d2l/src"
else
 export PYTHONPATH="$ROOT/src:$ROOT/third_party/$METHOD"
fi
nvidia-smi
ENV_METHOD="$METHOD"
if [ "$METHOD" = base ]; then ENV_METHOD=ga; fi
"$ROOT/.venvs/$ENV_METHOD/bin/python" scripts/profile_read_cost.py --method "$METHOD"
