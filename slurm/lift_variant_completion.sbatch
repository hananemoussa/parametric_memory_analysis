#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-lift-variant-completion
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:05:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
cd /fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
.venvs/ga/bin/python scripts/check_lift_variant_completion.py
