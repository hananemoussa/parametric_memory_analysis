#!/bin/bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
unset OPENAI_API_KEY
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$PWD/.cache/protocol48_teacher_runtime:$PWD/src"
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
if [[ ${3:-} == graph ]]; then
    exec .venvs/lift/bin/python -m memory_study.protocol48.synthesis entigraph \
        --inventory "$2" --graph-shards "$SLURM_ARRAY_TASK_COUNT" \
        --graph-shard "$SLURM_ARRAY_TASK_ID" --batch-size 4 --hours 5.94
fi
teacher_args=()
if [[ $1 == lift ]]; then
    teacher_args=(--batch-size 4)
    if [[ ${3:-} == sentences ]]; then
        teacher_args+=(--split-sentences)
    fi
fi
exec .venvs/lift/bin/python -m memory_study.protocol48.synthesis "$1" \
    --inventory "$2" --shards "$SLURM_ARRAY_TASK_COUNT" --shard "$SLURM_ARRAY_TASK_ID" --hours 5.94 \
    "${teacher_args[@]}"
