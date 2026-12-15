#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-preservation-eval
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-31%4
#SBATCH --time=12:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
METHOD="$1"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-${SLURM_JOB_ID}"
if [ "$METHOD" = d2l ]; then
 export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/gsm8k:$ROOT/third_party/ifeval:$ROOT/third_party/d2l/src"
else
 export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/gsm8k:$ROOT/third_party/ifeval:$ROOT/third_party/$METHOD"
fi
export NLTK_DATA="$ROOT/.cache/nltk_data"
nvidia-smi
"$ROOT/.venvs/$METHOD/bin/python" scripts/run_preservation_shard.py --method "$METHOD" --shard "$SLURM_ARRAY_TASK_ID"
"$ROOT/.venvs/ga/bin/python" scripts/analyze_preservation_shard.py --method "$METHOD" --shard "$SLURM_ARRAY_TASK_ID"
