#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --cpus-per-task=4
#SBATCH --gres=gpu:1
#SBATCH --mem=72G
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
# Only this workload's explicit launcher determines its environment.
unset OPENAI_API_KEY
exec scripts/run_protocol48.sh "$@"
