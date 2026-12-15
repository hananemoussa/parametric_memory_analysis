# Implementation status — 12 November 2026

The project is initialized in `/fs/ess/PAS2836/parametric_memory_analysis`. `PROJECT_PLAN.txt` is an exact copy of the attached plan, verified by SHA-256. Native GA compatibility through 16K is now validated, and the GA-only four-source synthetic component of Stage 1 has completed all 512 reads. See [resume_status.md](resume_status.md) for the current jobs and results. GPU job **8559676 completed successfully**, saving 48 predictions across B/C/O/M0/P/W (eight each). All 26 CPU tests pass. The complete eight-episode, three-method Stage 1 pilot remains pending.

## Completed

- Pinned checkouts of GA, D2L, LIFT, and EntiGraph; metadata verification of all six specified model revisions; hashes of downloaded reader/writer files.
- Isolated GA environment with a resolved hash lockfile. D2L environment/checkpoint preparation and native imports have completed separately from GA; LIFT/EntiGraph runtime environments remain pending.
- Source-only writer/request types; sealed memory handles; cache keys incorporating source, recipe, revisions, implementation hash and seed; separate inference and scoring records.
- CLI commands `prepare`, `validate`, `dry-run`, `write`, `evaluate`, `analyze`. Writing/evaluation currently support GA **short native smoke only**. Unsupported methods fail explicitly; EntiGraph writing is not_applicable.
- GA native source encoding, persisted factor exports, explicit-weights reads, effective-update metadata, and source-free reset. Two tiny source fixtures, eight questions, B/C/O and GA M0/P/W conditions. The separate GASequentialWriter now validates the pinned native sequential path through 16K and persists native sufficient statistics; it is used by the synthetic development job.
- GPU checks passed on NVIDIA A100-SXM4-80GB: every original reader tensor unchanged after writer loading; tokenizer vocabulary/special-token equality; exact source-free logits versus plain reader and native single-segment path on two saved probes; exact seeded A→B→A factor repeatability; native/export/reload text parity; question-order stability; unchanged sealed files/tensors after reads.
- Deterministic wrong-source mapping, BM25 indexing/packing with offset deduplication and common R/H evidence, exact low-rank sum/compression algebra, structured scoring, source-family paired-bootstrap utility. These utilities are not yet a completed natural benchmark pipeline.
- EntiGraph native mapping: 266 metadata entries, 265 unique text families, 932 development questions and 3,677 test questions. The two title variants of one identical text remain one family. Mapping and parsing records are saved separately from model results.
- Actual-tokenizer LIFT Mistral folding/masking check passed; source system text is preserved.
- CPU scientific-invariant tests and immutable manifest checks. See test output and validation JSON.

## Jobs and infrastructure

Use `preemptible-quad`, the actual partition name. Startup scripts use PAS2836, a two-hour CPU preparation limit, and a one-GPU/one-hour smoke limit. Full sweeps are disabled. `reports/slurm_jobs.json` preserves all submission attempts, including file-quota failure, dependency cancellation, missing runtime dependency and the repaired native generate-call mismatch. `scripts/status.py` queries current accounting.

ESS reached its 500,000-file quota. Only this project's reconstructible download caches and environments were moved to `/fs/scratch/PAS2836/hananemoussa/parametric_memory_analysis`, linked through `.cache` and `.venvs`. Plan, source, manifests, memory artifacts, logs and results remain in the project folder. No existing projects were modified. Scratch assets can be rebuilt; preserve persistent artifacts separately when expanding the study.

## Reproduce the current smoke release

```bash
ROOT=/fs/ess/PAS2836/parametric_memory_analysis
export PYTHONPATH="$ROOT/src:$ROOT/third_party/ga"
export PYTHONNOUSERSITE=1
"$ROOT/.venvs/ga/bin/python" -m pytest "$ROOT/tests" -q
"$ROOT/.venvs/ga/bin/python" -m memory_study.cli validate --config "$ROOT/configs/stage0.json" --output-root "$ROOT"
"$ROOT/.venvs/ga/bin/python" -m memory_study.cli dry-run --config "$ROOT/configs/stage0.json" --output-root "$ROOT"
# Preparation is resumable; submit it again only if assets need reconstruction.
sbatch "$ROOT/slurm/prepare.sbatch"
# Replace PREP_JOB_ID with that submission ID, or omit the dependency after preparation is complete.
sbatch --dependency=afterok:PREP_JOB_ID "$ROOT/slurm/ga_smoke.sbatch"
"$ROOT/.venvs/ga/bin/python" -m memory_study.cli analyze --config "$ROOT/configs/stage0.json" --output-root "$ROOT"
python3 "$ROOT/scripts/status.py" --output-root "$ROOT"
```

## Next work, in order

1. Inspect the completed four-source GA synthetic results and run forced-choice/NLL diagnostics for the observed precision/formatting failures. Native sequential coverage, export/reload and statistics replay have passed through 16K.
2. D2L's pinned environment and checkpoint are ready; build its source-only wrapper around the audited preprocessing/collator/generated-weight/combiner path. Verify 512-token policy, one head bias, context-only quantization, source-free logits and export/reset parity.
3. Build LIFT's native environment and Qwen2.5-72B teacher serving configuration. Preserve complete teacher requests/responses and source-only immutable caches; validate native trainer masking, callback, padding and effective batch. No smaller teacher or reduced recipe has been substituted.
4. Eight PG-19-backed exact-4K development families are prepared. Build the natural source adapters. Resolve the published dataset/scorer code and hashes, perform source exposure checks, and freeze the eight-episode development manifest. The original tiny fixtures remain smoke-only. PG-19 development books are downloaded and hashed; QASPER/MultiFieldQA preparation remains pending.
5. Finish EntiGraph duplicate/overlap checks and fixed-model prompt parity. The existing Hugging Face login was tested but lacks access to the gated Meta-Llama-3-8B baseline; enable that model access before its paired GPU evaluation. Do not substitute an instruct checkpoint.
6. Run the planned Stage 1 conditions and one R/H budget, profile teacher/training plus a longer source, then produce measured workload estimates. The forecast deliberately leaves device-hours, teacher requests and training tokens unknown until measurement. Do not launch Stage 2–4 first.

Native smoke timings include integrity-check overhead and are not the planned steady-state latency measurements. No test performance conclusions, paper numbers, or complete Stage 1 results are claimed.
