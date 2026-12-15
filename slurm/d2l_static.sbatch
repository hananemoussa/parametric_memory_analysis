#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-d2l-static
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:1
#SBATCH --mem=96G
#SBATCH --time=00:45:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src:$ROOT/third_party/d2l/src" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
"$ROOT/.venvs/d2l/bin/python" scripts/d2l_static_control.py
"$ROOT/.venvs/d2l/bin/python" scripts/analyze_stage1.py --method d2l_static
