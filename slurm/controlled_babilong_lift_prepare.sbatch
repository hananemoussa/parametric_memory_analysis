#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-controlled-babilong-lift-requests
#SBATCH --cpus-per-task=8
#SBATCH --mem=30G
#SBATCH --time=02:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/babilong:$ROOT/third_party/repoqa:$ROOT/third_party/lift" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1
"$ROOT/.venvs/lift/bin/python" scripts/prepare_controlled_babilong_lift_requests.py
