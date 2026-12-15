#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-robust-summary
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:45:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
flock "$ROOT/reports/robust-summary.lock" "$ROOT/.venvs/ga/bin/python" scripts/summarize_robust_evals.py
flock "$ROOT/reports/composition-audit.lock" "$ROOT/.venvs/ga/bin/python" scripts/audit_natural_composition.py
