#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-entigraph-extension-analysis
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=04:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
cd /fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
export PYTHONPATH="$PWD/src:$PWD/third_party/entigraph" TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1
.venvs/ga/bin/python scripts/pack_entigraph_extensions.py --part "$SLURM_ARRAY_TASK_ID"
