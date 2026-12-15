#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-entigraph-extensions
#SBATCH --cpus-per-task=16
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --time=04:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
cd /fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
export PYTHONPATH="$PWD/.cache/benchmark_site:$PWD/src:$PWD/third_party/flagembedding:$PWD/third_party/d2l/src:$PWD/third_party/entigraph:$PWD/third_party/gsm8k:$PWD/third_party/ifeval"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$PWD/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8 NLTK_DATA="$PWD/.cache/nltk_data" VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_CACHE_ROOT="$PWD/.cache/vllm/entigraph-extensions-${SLURM_JOB_ID}"
export TRITON_CACHE_DIR="$PWD/.cache/triton/entigraph-extensions-${SLURM_JOB_ID}"
MODE="$1"
TASK=${SLURM_ARRAY_TASK_ID:-0}
ROLE=entigraph_base
if [[ "$MODE" == retrieval_test ]]; then
 if (( TASK >= 8 )); then ROLE=entigraph; fi
 .venvs/lift/bin/python scripts/run_entigraph_retrieval.py --role "$ROLE" --split test --shard "$((TASK % 8))"
elif [[ "$MODE" == retrieval_dev ]]; then
 if (( TASK == 1 )); then ROLE=entigraph; fi
 .venvs/lift/bin/python scripts/run_entigraph_retrieval.py --role "$ROLE" --split dev
elif [[ "$MODE" == prepare ]]; then
 .venvs/d2l/bin/python scripts/prepare_entigraph_extensions.py
else
 if (( TASK == 1 )); then ROLE=entigraph; fi
 if [[ "$MODE" == preservation ]]; then .venvs/ga/bin/python scripts/run_entigraph_preservation.py --role "$ROLE"
 elif [[ "$MODE" == cost ]]; then .venvs/ga/bin/python scripts/profile_entigraph_cost.py --role "$ROLE"
 else exit 2; fi
fi
