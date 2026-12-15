#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=quad
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:4
#SBATCH --mem=120G
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
unset OPENAI_API_KEY
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/.cache/protocol48_teacher_runtime:$PWD/src"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
exec .venvs/lift/bin/python -m memory_study.protocol48.detail generate
