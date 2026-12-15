#!/bin/bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
unset OPENAI_API_KEY
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$PWD/src:$PWD/third_party/ga:$PWD/.cache/protocol48_scoring_runtime:$PWD/.cache/benchmark_site"
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
if [[ ${1:-} == icl ]]; then
    exec .venvs/ga/bin/python -m memory_study.protocol48.rulearena_single_rule icl         --shard "$SLURM_ARRAY_TASK_ID" --shards "$SLURM_ARRAY_TASK_COUNT"
fi
methods=(base ga lift pd)
method=${methods[$SLURM_ARRAY_TASK_ID]}
venv=ga
if [[ $method == lift || $method == pd ]]; then
    venv=lift
fi
exec ".venvs/$venv/bin/python" -m memory_study.protocol48.rulearena_single_rule "$method"
