#!/bin/bash
#SBATCH --account=PAS2836
#SBATCH --partition=preemptible-quad
#SBATCH --job-name=pma-controlled-babilong-lift
#SBATCH --cpus-per-task=24
#SBATCH --mem=90G
#SBATCH --gres=gpu:1
#SBATCH --array=0-4%3
#SBATCH --time=24:00:00
#SBATCH --output=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis/logs/%x-%A_%a.log
set -euo pipefail
ROOT=/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis
cd "$ROOT"
export PYTHONPATH="$ROOT/.cache/benchmark_site:$ROOT/src:$ROOT/third_party/babilong:$ROOT/third_party/repoqa:$ROOT/third_party/lift" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME="$ROOT/.cache/huggingface" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8
export TRITON_CACHE_DIR="$ROOT/.cache/triton/round-lift-${SLURM_JOB_ID}"
for (( BLOCK=0; BLOCK<8; BLOCK++ )); do
SHARD=$((SLURM_ARRAY_TASK_ID * 8 + BLOCK))
# Bounded continuation reuses sealed memories and completed scored shards.
if "$ROOT/.venvs/ga/bin/python" - "$SHARD" <<'PYDONE'
import json,sys
from pathlib import Path
p=Path('reports/analysis_round1/controlled_babilong')/f'lift-{int(sys.argv[1]):03d}.json'
if not p.exists(): raise SystemExit(1)
d=json.loads(p.read_text())
raise SystemExit(0 if d.get('status') in ('ok','completed_with_failures') and not d.get('status_counts',{}).get('oom',0) and (Path('results/analysis_round1')/d['run_id']/'scores.jsonl').exists() else 1)
PYDONE
then
 continue
fi
FIRST=$((SHARD * 8))
for OFFSET in 0 1 2 3 4 5 6 7; do
 "$ROOT/.venvs/lift/bin/python" scripts/train_controlled_babilong_lift_source.py --source-index "$((FIRST + OFFSET))"
done
"$ROOT/.venvs/ga/bin/python" scripts/retry_controlled_lift.py --shard "$SHARD"

done
