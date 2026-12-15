# Active continuation — November 18, 2026

Start with [current coverage](analysis_plan_coverage.md), [natural-axis jobs](natural_axes/pipeline.json), and [robust follow-up jobs](robust_evals/pipeline.json). All accepted new studies are submitted; do not relaunch legacy identifier or pilot sweeps. Check source-only LIFT teacher dependencies and completed shard reports before resubmitting. [Methodology review](methodology_review.txt) records excluded candidate edits and remaining design gaps.

The following entries are historical:

# Stage 1 continuation

The requested actual eight-source pilot is launched. GA completed 1,092 reads and scoring; D2L is running; LIFT teacher generation, eight fresh full-recipe trainings, matched reads and scoring are queued with dependencies. This is the planned development study, with natural QA and recognition/NLL diagnostics included.

Use [implementation_status.md](implementation_status.md) for scope, gates, commands and job IDs; [slurm_jobs.json](slurm_jobs.json) for all submission attempts; and live `stage1_ga.json`, `stage1_d2l.json`, `lift_teacher_generation.json`, `lift_training/*.json`, and `stage1_lift.json` for progress. A missing report means its stage has not started.

The complete matched comparison remains pending. Keep earlier smoke and four-source component results separate; no test sweep is enabled.
