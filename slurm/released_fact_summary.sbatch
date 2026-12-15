#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-released-facts-summary
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src" PYTHONNOUSERSITE=1
"$ROOT/.venvs/ga/bin/python" scripts/summarize_released_fact_evals.py
