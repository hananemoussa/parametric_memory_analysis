# Parametric memory analysis

Stage 0 of the study in [PROJECT_PLAN.txt](PROJECT_PLAN.txt). Native GA compatibility checks through 16K have passed. The GA-only four-source 4K development component has completed 512 reads; the complete eight-episode, three-method pilot remains pending.

The cluster names are `/fs/ess/PAS2836` and `preemptible-quad` (the requested lowercase path and `preemptive-quad` do not exist).

Run from any working directory, substituting the absolute project path:

```bash
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
export PYTHONPATH="$ROOT/src:$ROOT/third_party/ga"
export PYTHONNOUSERSITE=1
"$ROOT/.venvs/ga/bin/python" -m memory_study.cli prepare --config "$ROOT/configs/stage0.json" --output-root "$ROOT"
"$ROOT/.venvs/ga/bin/python" -m memory_study.cli validate --config "$ROOT/configs/stage0.json" --output-root "$ROOT"
"$ROOT/.venvs/ga/bin/python" -m memory_study.cli dry-run --config "$ROOT/configs/stage0.json" --output-root "$ROOT"
"$ROOT/.venvs/ga/bin/python" -m pytest "$ROOT/tests" -q
```

The CLI also exposes `write`, `evaluate`, and `analyze`. `write/evaluate --method ga` currently run **only native short-source smoke checks**, including parity gates. D2L/LIFT evaluation returns an explicit unsupported status; EntiGraph writing returns not_applicable. Do not interpret these as full pilot commands.

Startup batch scripts are `slurm/prepare.sbatch` and `slurm/ga_smoke.sbatch`. Submit preparation first, then use `sbatch --dependency=afterok:JOBID` for GPU smoke. Both use account PAS2836 and preemptible-quad. The partition cancels preempted jobs: rerun explicitly, using exact configuration/source hashes. There is no automatic sweep or unlimited resubmission.

Read [reports/implementation_status.md](reports/implementation_status.md) for current progress and blockers, [reports/recipe_and_compatibility.md](reports/recipe_and_compatibility.md) for scientific qualifications, and [reports/exposure_ledger.md](reports/exposure_ledger.md) before selecting natural sources. Logs contain the actual job outcomes; a queued job is not a successful result.

Downloaded caches and Python environments are symlinked to PAS2836 scratch to avoid ESS's file quota. Scratch can be purged; rebuild from the lockfile. Persistent memory/result artifacts remain under this project. No teacher generation or paid external inference service is launched by startup scripts.

Current continuation commands and results are in `reports/resume_status.md`. The GA synthetic pilot uses `slurm/ga_synthetic_pilot.sbatch`; its separate analysis is `scripts/analyze_ga_pilot.py`. The original CLI smoke analysis intentionally excludes these development results.
