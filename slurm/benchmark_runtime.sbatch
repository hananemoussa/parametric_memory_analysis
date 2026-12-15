#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-nextgen,preemptible-quad
#SBATCH --job-name=pma-benchmark-runtime
#SBATCH --cpus-per-task=8
#SBATCH --mem=30G
#SBATCH --time=03:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/src" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_DISABLE_XET=1
export HF_TOKEN_PATH=/users/PAA0201/hananemoussa/.cache/huggingface/token
"$ROOT/.venvs/ga/bin/python" scripts/prepare_benchmark_runtime.py

/users/PAA0201/hananemoussa/.local/bin/uv pip install --python "$ROOT/.venvs/ga/bin/python" --target "$ROOT/.cache/benchmark_site" "tree-sitter==0.21.3" "tree-sitter-languages==1.10.2" "tempdir==0.7.1" "wget==3.2" "appdirs==1.4.4" "rich==13.9.4" "langdetect==1.0.9" "absl-py==2.1.0" "nltk==3.9.2"
