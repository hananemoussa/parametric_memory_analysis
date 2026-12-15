#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-entigraph-extension-analysis
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
cd /fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
if [[ "$1" == gate ]]; then .venvs/ga/bin/python scripts/check_entigraph_extensions.py
elif [[ "$1" == seal ]]; then .venvs/ga/bin/python scripts/seal_entigraph_extensions.py
else .venvs/ga/bin/python scripts/summarize_entigraph_extensions.py; fi
