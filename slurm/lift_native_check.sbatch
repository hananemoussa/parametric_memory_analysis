#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-lift-native-check
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --time=00:20:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src:$ROOT/third_party/lift" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-lift-${SLURM_JOB_ID}"
"$ROOT/.venvs/lift/bin/python" scripts/check_lift_native_backbone.py --source-index 0
