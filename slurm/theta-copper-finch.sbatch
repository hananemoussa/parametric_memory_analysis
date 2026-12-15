#!/bin/bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
cache=/fs/scratch/PAA0201/hananemoussa/pma-theta
story=/fs/scratch/PAA0201/hananemoussa/harp-review-20261020/harp-repository-memory/experiments/weight_memory_story_astra_20261107
unset OPENAI_API_KEY
export PYTHONPATH="$story:$cache/theta/src:$cache/deps${PYTHONPATH:+:$PYTHONPATH}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4
export VLLM_PLUGINS=harp_weight_text VLLM_WORKER_MULTIPROC_METHOD=spawn TOKENIZERS_PARALLELISM=false
export FLASHINFER_WORKSPACE_BASE="$cache/flashinfer" VLLM_CACHE_ROOT="$cache/vllm" TRITON_CACHE_DIR="$cache/triton"
export CC=/usr/bin/gcc CXX=/usr/bin/g++ CUDAHOSTCXX=/usr/bin/g++ NVCC_CCBIN=/usr/bin/gcc
test "$(git -C "$cache/theta" rev-parse HEAD)" = 7953fb4206bb00522661e397c56a4da22c9bd74d
test "$(cat "$cache/theta-200m.revision")" = 1ca50ef01360affdefa2f704371f9d51ba7291d8
arms=(direct theta)
arm=${arms[${SLURM_ARRAY_TASK_ID:-0}]}
out="$cache/$1/$arm"
python="$story/.venv/bin/python"
if [[ ! -f "$out/training.json" ]]; then
    "$python" -u scripts/theta_copper_finch.py "$arm" --story "$story" --theta "$cache/theta-200m" --out "$out" --steps "$2"
fi
if [[ $1 != smoke && ! -f "$out/generations.jsonl" ]]; then
    "$python" -u scripts/theta_copper_finch.py eval --story "$story" --out "$out" --checkpoint-scratch "$cache"
fi
