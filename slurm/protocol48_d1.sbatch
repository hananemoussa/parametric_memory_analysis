#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --cpus-per-task=4
#SBATCH --gres=gpu:1
#SBATCH --mem=72G
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
unset OPENAI_API_KEY
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src:$PWD/third_party/ga"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
exec .venvs/ga/bin/python -m memory_study.protocol48.diagnostics "$@"
