#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-teacher-completion
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:10:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
cd /fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
.venvs/ga/bin/python scripts/check_primary_teacher_complete.py
