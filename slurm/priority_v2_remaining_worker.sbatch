#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-priority-v2
#SBATCH --cpus-per-task=16
#SBATCH --mem=110G
#SBATCH --gres=gpu:1
#SBATCH --time=24:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
METHOD="${2:-ga}"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/scripts:$ROOT/third_party/$METHOD:$ROOT/third_party/d2l/src:$ROOT/third_party/lift:$ROOT/third_party/babilong:$ROOT/third_party/repoqa"
export NLTK_DATA="$ROOT/.cache/nltk_data" TRITON_CACHE_DIR="$ROOT/.cache/triton/priority-${SLURM_JOB_ID}"
trap '"$ROOT/.venvs/ga/bin/python" scripts/archive_priority_v2_remaining.py' EXIT
"$ROOT/.venvs/$METHOD/bin/python" scripts/priority_v2_remaining_worker.py "$1" --method "$METHOD"
