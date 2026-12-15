#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-natural-maintenance
#SBATCH --array=0-7%2
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --time=24:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
METHOD="$1"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export PYTHONPATH="$ROOT/src:$ROOT/third_party/ga:$ROOT/third_party/d2l/src"
for (( OFFSET=0; OFFSET<8; OFFSET++ )); do
 "$ROOT/.venvs/$METHOD/bin/python" scripts/run_natural_maintenance.py --method "$METHOD" --family "$((SLURM_ARRAY_TASK_ID * 8 + OFFSET))"
done
