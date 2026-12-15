#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-babilong-placement
#SBATCH --array=1-3%3
#SBATCH --cpus-per-task=8
#SBATCH --mem=30G
#SBATCH --time=08:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src:$ROOT/third_party/babilong" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 OMP_NUM_THREADS=8
"$ROOT/.venvs/d2l/bin/python" scripts/prepare_controlled_babilong.py --task "qa${SLURM_ARRAY_TASK_ID}"
