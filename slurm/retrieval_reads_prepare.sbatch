#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-retrieval-reads
#SBATCH --cpus-per-task=4
#SBATCH --mem=14G
#SBATCH --array=0-23%8
#SBATCH --time=02:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface"
"$ROOT/.venvs/ga/bin/python" scripts/prepare_retrieval_reads.py --shard "$SLURM_ARRAY_TASK_ID"
