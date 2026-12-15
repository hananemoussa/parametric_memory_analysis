#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-ga-analysis
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
export PYTHONNOUSERSITE=1
export PYTHONPATH="$ROOT/src"
"$ROOT/.venvs/ga/bin/python" "$ROOT/scripts/analyze_ga_pilot.py" --output-root "$ROOT" --run-id 4b70c3bb4bebcc1fa89a
