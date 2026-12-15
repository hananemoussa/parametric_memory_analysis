#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-shard-recovery
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --time=24:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
cd /fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
METHOD="$1"
export PYTHONPATH="$PWD/.cache/benchmark_site:$PWD/src:$PWD/third_party/babilong:$PWD/third_party/repoqa:$PWD/third_party/gsm8k:$PWD/third_party/ifeval:$PWD/third_party/d2l/src:$PWD/third_party/ga"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$PWD/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8 NLTK_DATA="$PWD/.cache/nltk_data"
export TRITON_CACHE_DIR="$PWD/.cache/triton/recovery-${SLURM_JOB_ID}"
COUNT=$(".venvs/ga/bin/python" -c 'import json,sys;print(len(json.load(open(sys.argv[1]))["tasks"]))' "$2")
for (( OFFSET=0; OFFSET<4; OFFSET++ )); do
 INDEX=$((SLURM_ARRAY_TASK_ID * 4 + OFFSET))
 if (( INDEX >= COUNT )); then break; fi
 ".venvs/$METHOD/bin/python" scripts/run_shard_recovery.py --manifest "$2" --index "$INDEX"
done
