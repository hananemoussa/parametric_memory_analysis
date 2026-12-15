## GSM8K response audit — November 23

The QASPER capability-preservation GSM8K evaluation used marker-required strict extraction, not format-independent mathematical accuracy. The offline audit in `reports/gsm8k_response_audit_20261123/audit_report.txt` reproduces all 36,864 baseline/adapted records and checks prompt identity, saved token decoding/stops, memory hashes and saved parity gates. Across 64 document attempts x 96 probes, strict -> official harness flexible accuracy is GA 0.81 -> 21.60%, D2L 0.065 -> 0.553%, LIFT 0.374 -> 6.120%. Rescore the baselines too: GA 30.21 -> 40.625%, D2L/LIFT 29.17 -> 38.542%. One LIFT teacher failure contributes 96 retained zero rows; successful-write-only flexible score is 6.217%. Flexible extraction is a final-number heuristic, not semantic judging. It can score incidental numbers and miss equivalent verbal/unit answers.

No prompt/stop/aggregation/memory-identity defect was found in the saved records. No fresh GPU reproduction was performed. D2L still uses nominal512 writer chunks, different from the authors main evaluation override8192; do not treat its severe degradation as a clean reproduction of that recipe. Future six-axis analysis preserves the old strict score and adds both official harness extraction diagnostics. Historical predictions and scores remain unchanged. Do not present near-zero strict GSM8K as complete loss of mathematical ability. New scorer tests and existing adapter invariants passed. The report includes actual inspected correct-but-unmarked answers and genuinely wrong calculations.

## Available results and resilient grading — November 20, noon

All six requested64-document sets are prepared. A frozen results snapshot with per-metric denominators is reports/priority_v2/results_snapshot.json. Generated-answer precision is graded for GA on QASPER/FictionalQA64 each and partial LIFT sets; content-based one-fact edit scoring currently covers14 QASPER documents for GA and its controls. More raw evaluations and supplementary lexical F1 results are available. Do not confuse incomplete grading with the planned sample size or present token F1 as update success.

Two grading edge cases interrupted the latest jobs: an inconsistent verdict when old/new answer lists shared words, and invalid JSON escaping. Graders now require structured JSON, perform one bounded recheck on inconsistent judgments, and record remaining unresolved rows without treating them as incorrect or aborting other documents. Existing scores remain intact. Current resumes: ready LIFT8695409; ready GA/D2L8695433; remaining LIFT8695435. Final and archive dependencies are restored in each pipeline.json. Pending teacher tasks wait for the GA/D2L grading attempt via afterany8695433 to prioritize results. Active jobs continue. Human review remains pending.

## Grading progress and cache repair — November 20

The corrected answer grader passed all11 calibration fixtures and saved900 graded outputs for100 LIFT precision-test documents before an asynchronous duplicate-request cache write collided. All saved grades remain intact; a partial document-paired summary is reports/priority_v2_ready/summary-partial-graded.json. The cache now serializes identical requests within and across processes and publishes records atomically. Scientific scoring definitions and model predictions are unchanged. Twenty-four CPU tests pass, including concurrent-cache tests. Resume job8691949 grades remaining LIFT seed42 predictions and then completed GA outputs; final LIFT grading8691950 replaces the cancelled dependency. Pending teacher tasks resume automatically after the early grading attempt, while active evaluations/training continue. Current counts: reports/priority_v2/latest_status.json. Human review remains pending.

## Priority evaluation progress — November 20, late morning

Annotation recovery succeeded: all six benchmark/experiment cells have64 documents, and both frozen-manifest validators passed (384 document experiments). Both ready and remaining waves now run. The early LIFT grading job failed calibration because an explicitly negated old answer was incorrectly flagged as asserted. No primary scores were published. Both active scorers now request explicit assertion-status categories, convert them to analysis flags, retain strict consistency checks and add calibration fixtures. CPU tests:21 passed. Replacement early grading8691209 and final grading8691210 are recorded in the ready pipeline. Pending teacher tasks were put behind the early grading attempt to prioritize usable results; they resume automatically via afterany dependencies. Active teacher/model/training jobs continue. See reports/priority_v2/latest_status.json and grading_priority.json; automatic annotations and grades remain provisional pending human review.

## Recovery of priority evaluations — November 20

The first priority_v2 annotation pass produced QASPER64/64, MultiFieldQA54/32 and FictionalQA64/27 valid documents (granularity/edits). The two failed annotation tasks caused all downstream model jobs to be cancelled. The edit reviewer sometimes rejected a deliberately changed value merely because it was absent from the original; repair corrects that instruction, preserves accepted annotations, and adds positive/negative counterfactual checks plus hard-validation feedback. It is bounded to three additional attempts per incomplete document.

The active pipelines are reports/priority_v2_ready/pipeline.json (QASPER both experiments and FictionalQA granularity), reports/priority_v2_repair/pipeline.json (annotation repair), and reports/priority_v2_remaining/pipeline.json (independent64-document gates for remaining cells). The ready wave passed actual manifest validation and is producing model outputs. Do not restart the superseded original dependency graph or the cancelled older analysis jobs. No sample-size gate or scientific recipe has been relaxed. Automatically validated questions and content scores remain provisional pending human review. See reports/priority_v2/latest_status.json.

## Priority: replacement Axis 1 and Axis 2 — November 20, 2026

The user authorized launching the revised precision and single-fact sensitivity experiments and cancelling older work that blocks them. The active job graph is reports/priority_v2/pipeline.json. All eleven superseded job groups, including the last preservation worker blocking a four-GPU node, were cancelled; completed outputs remain intact. Do not resume those old jobs automatically.

Each replacement targets 64 independently validated documents per benchmark (QASPER, MultiFieldQA, FictionalQA), with independent eligibility for each axis. Stop a benchmark if that target is not reached; do not silently report a tiny surviving sample. Selection uses original documents followed by deterministic released reserves, without evaluation predictions. Axis 1 scores one generated answer at nested coarse/fine precision and adds broad/close 4-choice recognition. Axis 2 changes one fact, keeps its target question fixed, and asks two unchanged questions; GA/D2L get identical-text rewrite controls and LIFT gets paired training seeds 42/43/44 with a fixed official teacher cache. Native model recipes remain unchanged. Data annotations and local content scores are automatic and provisional until human review. The original plan and previous results are preserved.

## Revised user scope — November 18, six axes

The active scope is information retention (no transfer analysis), memory sensitivity,
capacity/context scaling using native composition, composition-rule comparisons and
cross-LoRA reasoning, capability preservation, retrieval/efficiency. Main benchmarks:
QASPER, MultiFieldQA, FictionalQA; MuSiQue for composition only. User authorized
new question sets on existing documents, launching missing evaluations, and cancelling
superseded queue work to prioritize this matrix. Preserve the original plan and old
results. Use reports/six_axis/pipeline.json and the new six-axis report; do not resume
cancelled long/rank sweeps or transfer work automatically. Supplementary generation
judging and automatically constructed annotations require explicit provenance and
validation; they are not official scores or human-reviewed data.

## Active dataset policy — user instruction, November18

The user superseded the original identifier-based sweep design: retain exactly one original exact-value memorization diagnostic in the active report; replace all other identifier-dependent scientific comparisons with natural-language benchmarks. Preserve archived raw results. This includes adapters used for preservation and cost experiments, not only evaluation questions. Consult configs/natural_benchmark_migration.json and reports/natural_benchmark_audit.txt. Existing natural-data jobs remain authorized. Do not launch legacy identifier sweeps or claim old47/47 execution means active scientific coverage is complete.

# Project instructions

Read PROJECT_PLAN.txt and reports/implementation_status.md before changing experiments. The plan is the scientific authority; preserve the original file and its hash.

Keep Panel A and Panel B separate. Writers receive SourceEpisode only; downstream questions, golds and evidence annotations stay in evaluation files. Never silently replace the LIFT teacher, shorten sources, change official recipes, or use test scores to select settings. Record compatibility ports separately from interventions.

The actual eight-source Stage 1 dev pilot is launched: four synthetic4K, two QASPER, two MultiFieldQA, with generation/recognition/NLL probes and frozen common read tokens. GA run50fbf86560c75914897b completed1092 reads; D2L native GPU gates passed and its run is active. LIFT pinned72B teacher, eight fresh full-recipe training jobs, matched reads and scoring are dependency queued. Consult live reports and reports/stage1_pipeline.json before resubmitting. Preserve GA native sequential statistics and D2L native affixed balanced chunks/head-bias-once merge. The user has now authorized the 64-family all-axis analysis round, including all extensions; configs/analysis_round1.json supersedes the earlier pilot-only budget restrictions. Keep failed jobs, invalid predictions and unavailable O rows. Remaining native LIFT backbone and exposure gates are explicit in implementation_status.md.

Use preemptible-quad on this cluster (the user's requested preemptive-quad name does not exist). Keep batch limits explicit in configs/startup_budget.json. No unbounded resubmission loops. Persistent artifacts remain here; reconstructible caches/environments are linked to PAS2836 scratch because ESS reached its file quota.

Upstream repositories are pinned, read-only references. Put compatibility changes in local wrappers or save a minimal patch with hashes. Run the meaningful invariants in tests/ after relevant changes and record GPU checks separately from CPU checks.

Official implementations are mandatory where available. TIES must call the pinned authors code; optimized alternatives require an explicit equivalence audit. Preserve native checkpoints and recipes. All local construction, wrappers, scoring derivatives, and LIFT training must be identified in the implementation registry. User authorized extending long haystacks with disjoint official PG19 training books. Use preemptible-nextgen and preemptible-quad for one-GPU jobs, quad for the4GPU teacher.
