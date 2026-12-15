#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-ga-dev4k
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:1
#SBATCH --mem=96G
#SBATCH --time=01:00:00
#SBATCH --output=/fs/ess/PAS2836/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
cd "$ROOT"
mkdir -p /fs/scratch/PAS2836/hananemoussa/parametric_memory_analysis/cache /fs/scratch/PAS2836/hananemoussa/parametric_memory_analysis/venvs
export PYTHONNOUSERSITE=1
export HF_TOKEN_PATH=/users/PAA0201/hananemoussa/.cache/huggingface/token
export PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$ROOT/.cache/huggingface"
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS=8
export PYTHONPATH="$ROOT/src:$ROOT/third_party/ga"
"$ROOT/.venvs/ga/bin/python" -c "from fastlora.model import FastLoraModelForCausalLM"
nvidia-smi
"$ROOT/.venvs/ga/bin/python" scripts/ga_synthetic_pilot.py --config configs/ga_synthetic_pilot.json --output-root "$ROOT"
