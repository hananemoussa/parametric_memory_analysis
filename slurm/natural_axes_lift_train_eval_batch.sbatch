#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-natural-axes-batch-lift
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-31%6
#SBATCH --time=24:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/babilong:$ROOT/third_party/repoqa:$ROOT/third_party/lift" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-lift-${SLURM_JOB_ID}"
for (( SHARD=25+SLURM_ARRAY_TASK_ID; SHARD<265; SHARD+=32 )); do
FIRST=$((SHARD * 4))
for OFFSET in 0 1 2 3; do
 "$ROOT/.venvs/lift/bin/python" scripts/train_natural_axes_lift_source.py --source-index "$((FIRST + OFFSET))"
done
"$ROOT/.venvs/lift/bin/python" scripts/run_natural_axes_shard.py --method lift --shard "$SHARD"
"$ROOT/.venvs/ga/bin/python" scripts/analyze_natural_axes_shard.py --method lift --shard "$SHARD"
done
