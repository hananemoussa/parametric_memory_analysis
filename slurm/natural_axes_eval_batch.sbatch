#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-natural-axes-batch-eval
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-31%4
#SBATCH --time=24:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
METHOD="$1"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-${SLURM_JOB_ID}"
if [ "$METHOD" = d2l ]; then
 export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/babilong:$ROOT/third_party/repoqa:$ROOT/third_party/d2l/src"
else
 export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/babilong:$ROOT/third_party/repoqa:$ROOT/third_party/$METHOD"
fi
nvidia-smi
for (( SHARD=25+SLURM_ARRAY_TASK_ID; SHARD<265; SHARD+=32 )); do
"$ROOT/.venvs/$METHOD/bin/python" scripts/run_natural_axes_shard.py --method "$METHOD" --shard "$SHARD"
"$ROOT/.venvs/ga/bin/python" scripts/analyze_natural_axes_shard.py --method "$METHOD" --shard "$SHARD"
done
