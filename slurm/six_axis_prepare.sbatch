#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen
#SBATCH --job-name=pma-six-prepare
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/scripts:$ROOT/third_party/lift"
METHOD=ga
if [ "$1" = teacher_prepare ]; then METHOD=lift; fi
"$ROOT/.venvs/$METHOD/bin/python" scripts/six_axis_worker.py "$1" --method "$METHOD"

"$ROOT/.venvs/ga/bin/python" scripts/archive_six_axis_outputs.py --mode "$1" --method "$METHOD"
