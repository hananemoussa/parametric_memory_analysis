#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-stage1-score
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
"$ROOT/.venvs/ga/bin/python" scripts/analyze_stage1.py --method "$1"
