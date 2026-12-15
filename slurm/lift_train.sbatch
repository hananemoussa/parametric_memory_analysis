#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-lift-train
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:1
#SBATCH --mem=112G
#SBATCH --time=06:00:00
#SBATCH --array=0-7%2
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$ROOT/src:$ROOT/third_party/lift"
export OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/lift-${SLURM_ARRAY_JOB_ID}-${SLURM_ARRAY_TASK_ID}"
nvidia-smi
"$ROOT/.venvs/lift/bin/python" scripts/train_lift_source.py --source-index "$SLURM_ARRAY_TASK_ID"
