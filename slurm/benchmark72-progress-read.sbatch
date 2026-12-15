#!/bin/bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
unset OPENAI_API_KEY
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$PWD/src:$PWD/third_party/ga:$PWD/.cache/protocol48_scoring_runtime:$PWD/.cache/benchmark_site"
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
venv=.venvs/ga
if [[ $1 == lift || $1 == pd ]]; then
    venv=.venvs/lift
fi
reader="$venv/bin/python"
if [[ -n ${PMA72_PYTHON_HOME:-} ]]; then
    export PYTHONHOME="$PMA72_PYTHON_HOME"
    export PYTHONPATH="$PYTHONPATH:$PWD/$venv/lib/python3.10/site-packages"
    export LD_LIBRARY_PATH="$PYTHONHOME/lib/compat${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    reader="$PYTHONHOME/bin/python3.10"
fi
if [[ $2 == timing ]]; then
    exec "$reader" -m memory_study.protocol48.benchmark72_cost "$1" "$3" --count 100 --measure-decoding
fi
if [[ $2 == counterfactual-mc ]]; then
    exec "$reader" -m memory_study.protocol48.progress16_mcq read "$3" --method "$1" \
        --shard "${SLURM_ARRAY_TASK_ID:-0}" --shards "${PMA72_TOTAL_SHARDS:-${SLURM_ARRAY_TASK_COUNT:-1}}"
fi
exec "$reader" -m memory_study.protocol48.benchmark72_run "$@" \
    --shard "${SLURM_ARRAY_TASK_ID:-0}" --shards "${PMA72_TOTAL_SHARDS:-${SLURM_ARRAY_TASK_COUNT:-1}}"
