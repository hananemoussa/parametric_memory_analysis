#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-round-dense-index
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --time=01:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src:$ROOT/third_party/flagembedding:$ROOT/third_party/d2l/src" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
"$ROOT/.venvs/d2l/bin/python" scripts/encode_round_dense.py
