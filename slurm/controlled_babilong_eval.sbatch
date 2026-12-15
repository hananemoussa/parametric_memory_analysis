#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-controlled-babilong-eval
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-4%3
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
for (( BLOCK=0; BLOCK<8; BLOCK++ )); do
 SHARD=$((SLURM_ARRAY_TASK_ID * 8 + BLOCK))
"$ROOT/.venvs/$METHOD/bin/python" scripts/run_controlled_babilong_shard.py --method "$METHOD" --shard "$SHARD"
"$ROOT/.venvs/ga/bin/python" scripts/analyze_controlled_babilong_shard.py --method "$METHOD" --shard "$SHARD"

done
