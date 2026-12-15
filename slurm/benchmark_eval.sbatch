#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-benchmark-eval
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-35%4
#SBATCH --time=06:00:00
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
"$ROOT/.venvs/$METHOD/bin/python" scripts/run_benchmark_shard.py --method "$METHOD" --shard "$SLURM_ARRAY_TASK_ID"
"$ROOT/.venvs/ga/bin/python" scripts/analyze_benchmark_shard.py --method "$METHOD" --shard "$SLURM_ARRAY_TASK_ID"
