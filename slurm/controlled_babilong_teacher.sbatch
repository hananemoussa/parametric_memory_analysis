#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-controlled-babilong-teacher
#SBATCH --array=0-4%2
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:4
#SBATCH --mem=256G
#SBATCH --time=24:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%j.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/babilong:$ROOT/third_party/repoqa:$ROOT/third_party/lift"
export OMP_NUM_THREADS=8
export VLLM_WORKER_MULTIPROC_METHOD=spawn
TEACHER_PATH=$("$ROOT/.venvs/lift/bin/python" -c 'import json; print(json.load(open("reports/lift_teacher_preparation.json"))["local_path"])')
date -u +%FT%TZ > "logs/lift-teacher-start-${SLURM_JOB_ID}.txt"
nvidia-smi
"$ROOT/.venvs/lift/bin/python" -m vllm.entrypoints.openai.api_server --model "$TEACHER_PATH" --served-model-name pma-lift-teacher --host 127.0.0.1 --port 8123 --tensor-parallel-size 4 --dtype bfloat16 --max-model-len 32768 --gpu-memory-utilization 0.9 --generation-config "$TEACHER_PATH" > "logs/lift-server-${SLURM_JOB_ID}.log" 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT
"$ROOT/.venvs/lift/bin/python" - <<'PY'
import time,urllib.request
for _ in range(180):
 try:
  urllib.request.urlopen('http://127.0.0.1:8123/health',timeout=3);break
 except Exception:time.sleep(5)
else:raise RuntimeError('Teacher did not become healthy in 15 minutes; inspect server log')
PY
for (( BLOCK=0; BLOCK<8; BLOCK++ )); do
 "$ROOT/.venvs/lift/bin/python" scripts/generate_controlled_babilong_lift_qa.py --shard "$((SLURM_ARRAY_TASK_ID * 8 + BLOCK))"
done
date -u +%FT%TZ > "logs/lift-teacher-end-${SLURM_JOB_ID}.txt"
