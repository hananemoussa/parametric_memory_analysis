#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-entigraph-dev
#SBATCH --array=0-1%2
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:1
#SBATCH --time=01:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
cd /fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
export PYTHONPATH="$PWD/src:$PWD/third_party/entigraph" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export HF_HOME="$PWD/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8 VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_CACHE_ROOT="$PWD/.cache/vllm/entigraph-${SLURM_JOB_ID}"
ROLE=entigraph_base
if [ "$SLURM_ARRAY_TASK_ID" = 1 ]; then ROLE=entigraph; fi
.venvs/lift/bin/python scripts/run_entigraph_eval.py --role "$ROLE" --phase dev
if [ "${1:-all}" = all ]; then
 .venvs/lift/bin/python scripts/run_entigraph_eval.py --role "$ROLE" --phase native_dev
fi
