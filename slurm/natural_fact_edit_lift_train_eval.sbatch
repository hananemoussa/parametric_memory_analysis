#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-natural-edits-lift
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-31%6
#SBATCH --time=12:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/babilong:$ROOT/third_party/repoqa:$ROOT/third_party/lift" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-lift-${SLURM_JOB_ID}"
TRAINING_SEED="${1:-42}"
FIRST=$((SLURM_ARRAY_TASK_ID * 8))
for OFFSET in 0 1 2 3 4 5 6 7; do
 "$ROOT/.venvs/lift/bin/python" scripts/train_natural_fact_edit_lift_source.py --source-index "$((FIRST + OFFSET))" --seed "$TRAINING_SEED"
done
"$ROOT/.venvs/lift/bin/python" scripts/run_natural_fact_edit_shard.py --method lift --shard "$SLURM_ARRAY_TASK_ID" --seed "$TRAINING_SEED"
"$ROOT/.venvs/ga/bin/python" scripts/analyze_natural_fact_edit_shard.py --method lift --shard "$SLURM_ARRAY_TASK_ID" --seed "$TRAINING_SEED"
