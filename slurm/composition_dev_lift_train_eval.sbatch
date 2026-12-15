#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-merger-dev-lift
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-7%2
#SBATCH --time=12:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src:$ROOT/third_party/lift" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-lift-${SLURM_JOB_ID}"
FIRST=$((SLURM_ARRAY_TASK_ID * 6))
for OFFSET in 0 1 2 3 4 5; do
 "$ROOT/.venvs/lift/bin/python" scripts/train_composition_dev_lift_source.py --source-index "$((FIRST + OFFSET))"
done
"$ROOT/.venvs/lift/bin/python" scripts/run_composition_dev_shard.py --method lift --shard "$SLURM_ARRAY_TASK_ID"
"$ROOT/.venvs/ga/bin/python" scripts/analyze_composition_dev_shard.py --method lift --shard "$SLURM_ARRAY_TASK_ID"
