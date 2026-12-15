#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-lift-seed-repeats
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-31%4
#SBATCH --time=24:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src:$ROOT/third_party/lift" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-lift-${SLURM_JOB_ID}"
FIRST=$((SLURM_ARRAY_TASK_ID * 8))
for STUDY_SEED in 43 44; do
 for OFFSET in 0 1 2 3 4 5 6 7; do
  "$ROOT/.venvs/lift/bin/python" scripts/train_seed_lift_source.py --source-index "$((FIRST + OFFSET))" --seed "$STUDY_SEED"
 done
 "$ROOT/.venvs/lift/bin/python" scripts/run_seed_shard.py --method lift --shard "$SLURM_ARRAY_TASK_ID" --seed "$STUDY_SEED"
 "$ROOT/.venvs/ga/bin/python" scripts/analyze_seed_shard.py --method lift --shard "$SLURM_ARRAY_TASK_ID" --seed "$STUDY_SEED"
done
