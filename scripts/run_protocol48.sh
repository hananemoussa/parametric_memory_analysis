#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src:$PWD/third_party/ga:$PWD/.cache/protocol48_scoring_runtime:$PWD/.cache/benchmark_site"
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-4}"

if [[ ${1:-} == report ]]; then
    unset PYTHONNOUSERSITE
    exec flock -w 45 runs/protocol48/report.lock /apps/python/3.10/bin/python -m memory_study.protocol48.run "$@"
fi

python_bin=.venvs/ga/bin/python
if [[ ${1:-} == read && ${2:-} == lift ]]; then
    python_bin=.venvs/lift/bin/python
fi

if [[ -n ${SLURM_JOB_ID:-} && ${1:-} == read ]]; then
    status=0
    "$python_bin" -m memory_study.protocol48.run "$@" || status=$?
    if [[ $status == 0 ]]; then
        unset PYTHONNOUSERSITE
        flock -n runs/protocol48/report.lock /apps/python/3.10/bin/python -m memory_study.protocol48.run report || true
    fi
    exit "$status"
fi

exec "$python_bin" -m memory_study.protocol48.run "$@"
