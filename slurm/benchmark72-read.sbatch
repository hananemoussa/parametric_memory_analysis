#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --cpus-per-task=4
#SBATCH --gres=gpu:1
#SBATCH --mem=72G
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
python_bin="$venv/bin/python"
report_python=/apps/python/3.10/bin/python
if [[ -n ${PMA72_PYTHON_HOME:-} ]]; then
    export PYTHONHOME="$PMA72_PYTHON_HOME"
    export PYTHONPATH="$PYTHONPATH:$PWD/$venv/lib/python3.10/site-packages"
    export LD_LIBRARY_PATH="$PYTHONHOME/lib/compat${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    python_bin="$PYTHONHOME/bin/python3.10"
    report_python="$python_bin"
fi
status=0
"$python_bin" -m memory_study.protocol48.benchmark72_run "$@" \
    --shard "${SLURM_ARRAY_TASK_ID:-0}" --shards "${PMA72_TOTAL_SHARDS:-${SLURM_ARRAY_TASK_COUNT:-1}}" || status=$?
"$report_python" -m memory_study.protocol48.benchmark72_report || exit 1
exit "$status"
