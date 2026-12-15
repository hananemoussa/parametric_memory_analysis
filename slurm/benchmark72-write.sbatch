#!/bin/bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
unset OPENAI_API_KEY
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$PWD/src:$PWD/third_party/ga"
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
if [[ $1 == entigraph ]]; then
    exec .venvs/lift/bin/python -m torch.distributed.run --standalone --nproc_per_node=4 \
        -m memory_study.protocol48.benchmark72_write "$2"
fi
exec .venvs/lift/bin/python -m memory_study.protocol48.benchmark72_write "$2"
