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
python_bin=.venvs/ga/bin/python
if [[ $2 == lift || $2 == pd ]]; then
    python_bin=.venvs/lift/bin/python
fi
if [[ $1 == cost ]]; then
    "$python_bin" -m memory_study.protocol48.benchmark72_cost base "$3"
    "$python_bin" -m memory_study.protocol48.benchmark72_cost "$2" "$3"
else
    "$python_bin" -m memory_study.protocol48.benchmark72_scale "$2" "$3"
fi
/apps/python/3.10/bin/python -m memory_study.protocol48.benchmark72_report
