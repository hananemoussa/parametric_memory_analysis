# Parametric memory analysis

Incremental report as of 2026-12-06 20:27 EST.

131,813 linked readouts and 1,857 production writes or merges are recorded.

| Requirement | Status |
| --- | --- |
| Fidelity (T1–T4) | PARTIAL |
| Source sensitivity (T5) | PARTIAL |
| Scalable composition (T6–T9 and F2) | PARTIAL |
| Capability preservation (T10) | PARTIAL |
| Retrieval utility (T11) | PARTIAL |

## Results from completed comparisons

- Exact-match answers followed the later value in both conflict orders for ICL 1/8, GA-current 0/8, LIFT-sequential 8/8, LIFT-standalone-last 6/8, EntiGraph-sequential 0/1. [Order comparisons](table_T08.csv)
- Canonical exact match at the 128-fact load was ICL@128 231/256, GA-current@128 0/256, GA-frozen@128 0/256, LIFT-pooled@128 12/256, LIFT-sequential@128 0/256. LIFT-pooled answered 244/256 of the same facts under the alternate wording. [Capacity and recall](figure_F02.csv)
- On the shortest QuALITY anchor, Platinum strict (1209 items) Base 39.5%, Base+article 26.6%, GA 0.0%, LIFT 6.8%. IFEval prompt-strict (541 items) Base 50.3%, Base+article 48.4%, GA 22.2%, LIFT 47.5%. MMLU-Pro (1400 items) Base 32.1%, Base+article 31.8%, GA 12.0%, LIFT 21.4%. [Preservation scores](table_T10.csv)

## Completed readouts by dataset and condition

| Dataset | Condition | Completed | Blocked |
| --- | --- | ---: | ---: |
| c1 | Base | 928 | 0 |
| c1 | GA | 928 | 0 |
| c1 | GA-mismatch | 928 | 0 |
| c1 | ICL | 928 | 0 |
| c1 | LIFT | 928 | 0 |
| c1 | LIFT-mismatch | 928 | 0 |
| c2 | Base | 736 | 0 |
| c2 | EntiGraph-sequential | 60 | 0 |
| c2 | EntiGraph-standalone-first | 60 | 0 |
| c2 | EntiGraph-standalone-last | 60 | 0 |
| c2 | GA-TIES | 480 | 0 |
| c2 | GA-current | 736 | 0 |
| c2 | GA-frozen | 736 | 0 |
| c2 | GA-joint-text | 480 | 0 |
| c2 | GA-mean | 480 | 0 |
| c2 | GA-standalone-first | 480 | 0 |
| c2 | GA-standalone-last | 480 | 0 |
| c2 | GA-sum | 480 | 0 |
| c2 | ICL | 736 | 0 |
| c2 | LIFT-TIES | 480 | 0 |
| c2 | LIFT-mean | 480 | 0 |
| c2 | LIFT-pooled | 480 | 0 |
| c2 | LIFT-sequential | 736 | 0 |
| c2 | LIFT-standalone-first | 480 | 0 |
| c2 | LIFT-standalone-last | 480 | 0 |
| c2 | LIFT-sum | 480 | 0 |
| c3 | Base | 160 | 0 |
| c3 | Base+A | 160 | 0 |
| c3 | Base+A+B | 160 | 0 |
| c3 | Base+B | 160 | 0 |
| c3 | GA-A | 160 | 0 |
| c3 | GA-B | 160 | 0 |
| c3 | GA-TIES | 160 | 0 |
| c3 | GA-TIES+A+B | 160 | 0 |
| c3 | GA-current | 160 | 0 |
| c3 | GA-current+A+B | 160 | 0 |
| c3 | GA-frozen | 160 | 0 |
| c3 | GA-frozen+A+B | 160 | 0 |
| c3 | GA-joint-text | 160 | 0 |
| c3 | GA-joint-text+A+B | 160 | 0 |
| c3 | GA-mean | 160 | 0 |
| c3 | GA-mean+A+B | 160 | 0 |
| c3 | GA-sum | 160 | 0 |
| c3 | GA-sum+A+B | 160 | 0 |
| c3 | LIFT-A | 160 | 0 |
| c3 | LIFT-B | 160 | 0 |
| c3 | LIFT-TIES | 160 | 0 |
| c3 | LIFT-TIES+A+B | 160 | 0 |
| c3 | LIFT-joint-text | 160 | 0 |
| c3 | LIFT-joint-text+A+B | 160 | 0 |
| c3 | LIFT-mean | 160 | 0 |
| c3 | LIFT-mean+A+B | 160 | 0 |
| c3 | LIFT-pooled | 160 | 0 |
| c3 | LIFT-pooled+A+B | 160 | 0 |
| c3 | LIFT-sequential | 160 | 0 |
| c3 | LIFT-sequential+A+B | 160 | 0 |
| c3 | LIFT-sum | 160 | 0 |
| c3 | LIFT-sum+A+B | 160 | 0 |
| c3 | two-fact-oracle | 32 | 0 |
| c4 | Base | 1024 | 0 |
| c4 | Base-block@128 | 32 | 0 |
| c4 | Base-block@32 | 8 | 0 |
| c4 | Base-block@8 | 2 | 0 |
| c4 | GA-TIES@128 | 1024 | 0 |
| c4 | GA-TIES@16 | 128 | 0 |
| c4 | GA-TIES@32 | 256 | 0 |
| c4 | GA-TIES@64 | 512 | 0 |
| c4 | GA-TIES@8 | 64 | 0 |
| c4 | GA-block@128 | 32 | 0 |
| c4 | GA-block@32 | 8 | 0 |
| c4 | GA-block@8 | 2 | 0 |
| c4 | GA-current@104 | 832 | 0 |
| c4 | GA-current@112 | 896 | 0 |
| c4 | GA-current@120 | 960 | 0 |
| c4 | GA-current@128 | 1024 | 0 |
| c4 | GA-current@16 | 128 | 0 |
| c4 | GA-current@24 | 192 | 0 |
| c4 | GA-current@32 | 256 | 0 |
| c4 | GA-current@40 | 320 | 0 |
| c4 | GA-current@48 | 384 | 0 |
| c4 | GA-current@56 | 448 | 0 |
| c4 | GA-current@64 | 512 | 0 |
| c4 | GA-current@72 | 576 | 0 |
| c4 | GA-current@8 | 64 | 0 |
| c4 | GA-current@80 | 640 | 0 |
| c4 | GA-current@88 | 704 | 0 |
| c4 | GA-current@96 | 768 | 0 |
| c4 | GA-frozen@104 | 832 | 0 |
| c4 | GA-frozen@112 | 896 | 0 |
| c4 | GA-frozen@120 | 960 | 0 |
| c4 | GA-frozen@128 | 1024 | 0 |
| c4 | GA-frozen@16 | 128 | 0 |
| c4 | GA-frozen@24 | 192 | 0 |
| c4 | GA-frozen@32 | 256 | 0 |
| c4 | GA-frozen@40 | 320 | 0 |
| c4 | GA-frozen@48 | 384 | 0 |
| c4 | GA-frozen@56 | 448 | 0 |
| c4 | GA-frozen@64 | 512 | 0 |
| c4 | GA-frozen@72 | 576 | 0 |
| c4 | GA-frozen@8 | 64 | 0 |
| c4 | GA-frozen@80 | 640 | 0 |
| c4 | GA-frozen@88 | 704 | 0 |
| c4 | GA-frozen@96 | 768 | 0 |
| c4 | GA-mean@128 | 1024 | 0 |
| c4 | GA-mean@16 | 128 | 0 |
| c4 | GA-mean@32 | 256 | 0 |
| c4 | GA-mean@64 | 512 | 0 |
| c4 | GA-mean@8 | 64 | 0 |
| c4 | GA-standalone | 1024 | 0 |
| c4 | GA-sum@128 | 1024 | 0 |
| c4 | GA-sum@16 | 128 | 0 |
| c4 | GA-sum@32 | 256 | 0 |
| c4 | GA-sum@64 | 512 | 0 |
| c4 | GA-sum@8 | 64 | 0 |
| c4 | ICL@128 | 1024 | 0 |
| c4 | ICL@32 | 256 | 0 |
| c4 | ICL@8 | 64 | 0 |
| c4 | LIFT-TIES@128 | 1024 | 0 |
| c4 | LIFT-TIES@16 | 128 | 0 |
| c4 | LIFT-TIES@32 | 256 | 0 |
| c4 | LIFT-TIES@64 | 512 | 0 |
| c4 | LIFT-TIES@8 | 64 | 0 |
| c4 | LIFT-block@128 | 32 | 0 |
| c4 | LIFT-block@32 | 8 | 0 |
| c4 | LIFT-block@8 | 2 | 0 |
| c4 | LIFT-mean@128 | 1024 | 0 |
| c4 | LIFT-mean@16 | 128 | 0 |
| c4 | LIFT-mean@32 | 256 | 0 |
| c4 | LIFT-mean@64 | 512 | 0 |
| c4 | LIFT-mean@8 | 64 | 0 |
| c4 | LIFT-pooled@128 | 1024 | 0 |
| c4 | LIFT-pooled@32 | 256 | 0 |
| c4 | LIFT-pooled@8 | 64 | 0 |
| c4 | LIFT-sequential@104 | 832 | 0 |
| c4 | LIFT-sequential@112 | 896 | 0 |
| c4 | LIFT-sequential@120 | 960 | 0 |
| c4 | LIFT-sequential@128 | 1024 | 0 |
| c4 | LIFT-sequential@16 | 128 | 0 |
| c4 | LIFT-sequential@24 | 192 | 0 |
| c4 | LIFT-sequential@32 | 256 | 0 |
| c4 | LIFT-sequential@40 | 320 | 0 |
| c4 | LIFT-sequential@48 | 384 | 0 |
| c4 | LIFT-sequential@56 | 448 | 0 |
| c4 | LIFT-sequential@64 | 512 | 0 |
| c4 | LIFT-sequential@72 | 576 | 0 |
| c4 | LIFT-sequential@8 | 64 | 0 |
| c4 | LIFT-sequential@80 | 640 | 0 |
| c4 | LIFT-sequential@88 | 704 | 0 |
| c4 | LIFT-sequential@96 | 768 | 0 |
| c4 | LIFT-standalone | 1024 | 0 |
| c4 | LIFT-sum@128 | 1024 | 0 |
| c4 | LIFT-sum@16 | 128 | 0 |
| c4 | LIFT-sum@32 | 256 | 0 |
| c4 | LIFT-sum@64 | 512 | 0 |
| c4 | LIFT-sum@8 | 64 | 0 |
| c4 | record-oracle | 1024 | 0 |
| fictionalqa | Base | 1547 | 0 |
| fictionalqa | Base:rot0 | 797 | 0 |
| fictionalqa | Base:rot1 | 797 | 0 |
| fictionalqa | Base:rot2 | 797 | 0 |
| fictionalqa | Base:rot3 | 797 | 0 |
| fictionalqa | GA | 1547 | 0 |
| fictionalqa | GA-mismatch | 1547 | 0 |
| fictionalqa | GA-mismatch:rot0 | 797 | 0 |
| fictionalqa | GA-mismatch:rot1 | 797 | 0 |
| fictionalqa | GA-mismatch:rot2 | 797 | 0 |
| fictionalqa | GA-mismatch:rot3 | 797 | 0 |
| fictionalqa | GA:rot0 | 797 | 0 |
| fictionalqa | GA:rot1 | 797 | 0 |
| fictionalqa | GA:rot2 | 797 | 0 |
| fictionalqa | GA:rot3 | 797 | 0 |
| fictionalqa | ICL | 1547 | 0 |
| fictionalqa | ICL:rot0 | 797 | 0 |
| fictionalqa | ICL:rot1 | 797 | 0 |
| fictionalqa | ICL:rot2 | 797 | 0 |
| fictionalqa | ICL:rot3 | 797 | 0 |
| ifeval | Base | 541 | 0 |
| ifeval | Base+article@20007 | 541 | 0 |
| ifeval | Base+article@51320 | 541 | 0 |
| ifeval | Base+article@51362 | 541 | 0 |
| ifeval | Base+article@51650 | 541 | 0 |
| ifeval | Base+article@52845 | 541 | 0 |
| ifeval | Base+article@99916 | 541 | 0 |
| ifeval | GA@20007 | 541 | 0 |
| ifeval | GA@51320 | 541 | 0 |
| ifeval | GA@51362 | 541 | 0 |
| ifeval | GA@51650 | 541 | 0 |
| ifeval | GA@52845 | 541 | 0 |
| ifeval | GA@99916 | 541 | 0 |
| ifeval | LIFT@20007 | 541 | 0 |
| mmlu_pro | Base | 1400 | 0 |
| mmlu_pro | Base+article@20007 | 1400 | 0 |
| mmlu_pro | Base+article@51320 | 1400 | 0 |
| mmlu_pro | Base+article@51362 | 1400 | 0 |
| mmlu_pro | Base+article@51650 | 1400 | 0 |
| mmlu_pro | Base+article@52845 | 1400 | 0 |
| mmlu_pro | Base+article@99916 | 1400 | 0 |
| mmlu_pro | GA@20007 | 1400 | 0 |
| mmlu_pro | GA@51320 | 1400 | 0 |
| mmlu_pro | GA@51362 | 1400 | 0 |
| mmlu_pro | GA@51650 | 1400 | 0 |
| mmlu_pro | GA@52845 | 1400 | 0 |
| mmlu_pro | GA@99916 | 1400 | 0 |
| mmlu_pro | LIFT@20007 | 1400 | 0 |
| multifieldqa_en | Base | 150 | 0 |
| multifieldqa_en | Base+BM25 | 150 | 0 |
| multifieldqa_en | Base+E5 | 150 | 0 |
| multifieldqa_en | Base-neutral | 50 | 0 |
| multifieldqa_en | GA | 150 | 0 |
| multifieldqa_en | GA+BM25 | 150 | 0 |
| multifieldqa_en | GA+E5 | 150 | 0 |
| multifieldqa_en | GA-neutral | 50 | 0 |
| multifieldqa_en | ICL | 150 | 0 |
| multifieldqa_en | ICL-neutral | 50 | 0 |
| multifieldqa_en | LIFT | 3 | 0 |
| platinum | Base | 1209 | 0 |
| platinum | Base+article@20007 | 1209 | 0 |
| platinum | Base+article@51320 | 1209 | 0 |
| platinum | Base+article@51362 | 1209 | 0 |
| platinum | Base+article@51650 | 1209 | 0 |
| platinum | Base+article@52845 | 1209 | 0 |
| platinum | Base+article@99916 | 1209 | 0 |
| platinum | GA@20007 | 1209 | 0 |
| platinum | GA@51320 | 1209 | 0 |
| platinum | GA@51362 | 1209 | 0 |
| platinum | GA@51650 | 1209 | 0 |
| platinum | GA@52845 | 1209 | 0 |
| platinum | GA@99916 | 1209 | 0 |
| platinum | LIFT@20007 | 1209 | 0 |
| qasper | Base | 200 | 0 |
| qasper | Base+BM25 | 200 | 0 |
| qasper | Base+E5 | 200 | 0 |
| qasper | Base-neutral | 50 | 0 |
| qasper | GA | 200 | 0 |
| qasper | GA+BM25 | 200 | 0 |
| qasper | GA+E5 | 200 | 0 |
| qasper | GA-neutral | 50 | 0 |
| qasper | ICL | 200 | 0 |
| qasper | ICL-neutral | 50 | 0 |
| quality | Base | 105 | 0 |
| quality | Base+BM25 | 105 | 0 |
| quality | Base+E5 | 105 | 0 |
| quality | GA | 105 | 0 |
| quality | GA+BM25 | 105 | 0 |
| quality | GA+E5 | 105 | 0 |
| quality | ICL | 105 | 0 |
| quality | LIFT | 19 | 0 |

## Execution and blockers

- Slurm has recorded 155.82 allocated GPU-hours across the submitted attempts, including available running time.
- The Qwen writer-teacher cache records 3024 generation calls and 1,265,267 completion tokens over 95279 generation seconds.
- The GPT-6 evaluator cache contains 4412 responses, 19,936,849 input tokens and 606,422 output tokens. These totals exclude the initial one-call API verification.
- The frozen FictionalQA audit has 89 passes, 5 defects and 6 unresolved items out of 100/100 reviewed. The paired cohort is retained in full.
- IFEval language detection uses study seed 2027. The upstream scorer substitutes letters for punctuation in two frozen letter-count items. Its fallback choices are seeded by question, and scoring uses the saved responses.
- The corrected QuALITY readout uses strict single-letter scoring. Inspect the invalid counts alongside accuracy.
- [QuALITY prompt correction](../protocol/prompt_correction.json) adds the frozen title and author to every QA arm and reruns the affected predictions.
- EntiGraph replay is prepared from the pinned historical Arrow archive with 930,490 filtered documents and 1,336,647,672 tokens. The dense smoke test and production graph synthesis are tracked in the Slurm ledger.
- Controlled estimates from two worlds are descriptive. Source- or event-clustered intervals are reported for paired natural comparisons with at least ten units.
- [Live job ledger](../runs/protocol48/job_status.csv) records the Slurm state at the last report.
- [Cleanup log](../runs/protocol48/cleanup.csv) records removed staging files and superseded manifests.


The [coverage ledger](../runs/protocol48/coverage.csv) records the planned and observed denominators. Tables record missing arms separately. Paired diagnostic rows use shared IDs and are preliminary until all required controls land.

## Reproducibility

- [Frozen specification](../protocol/brief.txt), [locked configuration](../protocol/locked_config.json) and [upstream revisions](../protocol/upstream_revisions.json).
- [OpenAI GPT-6 identity and JSON check](../protocol/openai_verification.json). The API returned an alias.
- [Slurm submissions](../runs/protocol48/jobs.csv). Query current status with `squeue --me`.
- Resume a readout with `scripts/run_protocol48.sh read <base|ga> <cohort>` inside the GPU allocation.
- Refresh these tables with `scripts/run_protocol48.sh report`.
