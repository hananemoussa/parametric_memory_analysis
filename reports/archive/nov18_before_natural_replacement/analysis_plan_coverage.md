> November18 addition: natural-language sensitivity with **0/1/2/3 facts changed**, using64 released BioCite contexts and384 fixed questions per version. GA/D2L/LIFT jobs submitted; full results pending. Explicit local edits, frozen before evaluation. [Setup](natural_fact_edits/setup.txt) · [Status](natural_fact_edits/summary.txt).

> November 17 extension: BioCite (64 contexts / 259 questions) and FictionalQA (64 documents / 320 questions) have been submitted for GA, D2L and LIFT. GA/D2L jobs are running and LIFT is queued; these additional retention evaluations are **in progress**, separately from the earlier 47/47 registered cells. [Setup](released_fact_evals/setup.txt) · [Live status](released_fact_evals/summary.txt) · [Jobs](released_fact_evals/pipeline.json).

# Coverage of the complete analysis plan

Updated 2026-11-17T09:02:01.504300-05:00 (America/New_York).

**47/47 method/axis cells have processed every registered unit; 0 more have partial results.** Processed does not mean every memory or read succeeded. The table distinguishes fully successful units and unresolved resource failures.


**Execution coverage is not completion of every plan deliverable.** See the [deliverable audit](plan_deliverable_audit.json) and the outstanding analysis below.

## Start here for the November 16 review

- [axis-by-axis report](../paper/parametric_memory_analysis_report.pdf); [editable LaTeX](../paper/main.tex); [frozen figure data and diagnostics](../paper/data/figure_values.json).
- [Scientific write-up and paired intervals](analysis_round1_writeup.md); [all machine-readable results](analysis_round1_writeup.json).
- [Primary absolute scores](review_tables/primary.csv), [primary paired contrasts](review_tables/primary_paired.csv), and [primary paired-gain figure](figures/primary_paired_gains.pdf).
- [Scaling/edits/position results](review_tables/variants.csv), [cross-axis paired effects](review_tables/cross_axis_contrasts.csv), and [capability preservation](review_tables/preservation_paired.csv).
- [Merger absolute scores](review_tables/composition_absolute.csv), [merger singleton contrasts](review_tables/composition.csv), [native-maintenance absolute scores](review_tables/maintenance_absolute.csv), and [native-maintenance contrasts](review_tables/native_maintenance.csv).
- [Official benchmark scores](review_tables/benchmarks.csv), [controlled integration](review_tables/controlled_babilong.csv), and [joint accuracy conditional on atomic recall](review_tables/atomic_conditional_integration.csv).
- [Retrieval/hybrid scores](review_tables/retrieval.csv), [read-task extensions](review_tables/read_extensions.csv), and [all CSV exports with hashes](review_tables/inventory.json).
- Separate Llama panel: [EntiGraph closed-book/option-transfer](review_tables/entigraph_closed_book_table.csv), [whole-corpus retrieval/full-context](review_tables/entigraph_extensions_retrieval_table.csv), [paired retrieval contrasts](review_tables/entigraph_extensions_retrieval_paired_contrasts.csv), [preservation](review_tables/entigraph_extensions_preservation_table.csv), and [paired preservation intervals](review_tables/entigraph_extensions_preservation_paired_contrasts.csv).

## How to read the results

Panel A primary uses 64 families per dataset. Controlled qa1 uses the approved 31 shared families; qa2/qa3 each use 64. Panel B uses 3,677 test questions per variant and the full 265-article retrieval corpus. Shards are batching units, not sample sizes; the result tables report actual source-family and question denominators.

Missing or zero-family contrasts are unavailable, not zero effects. Partial merger/scaling results are not full-family comparisons. Native teacher failures remain in end-to-end denominators; infrastructure OOM records remain archived after successful hardware recovery. Full-context EntiGraph reading is available for only 2,247 questions; its 1,430 unsupported questions must not be silently compared with the full closed-book denominator.

EntiGraph retrieval includes substantial invalid/length-limited output rates, exposed in the CSV; interpret hybrid gains alongside those diagnostics. Its preservation probes do not establish the predeclared no-material-harm margin. Two of 12 development KV-cache timing comparisons changed greedy output: see [cost validation](entigraph/cost_validation.json), and do not attach uncached accuracy to those timing conditions as an exact quality-preserving optimization.

The GA readable SFT audit found no exact/sampled long-shingle matches to the 128 natural primary sources; pretraining, tokenized auxiliary data and D2L exposure remain unverified. No unseen-source generalization claim follows.

## Current coverage

| Panel | Axis | Method | Processed / registered | Fully successful | Units with resource failures | Unit | Reported states |
|---|---|---|---:|---:|---:|---|---|
|A|Retention and natural transfer|ga|24/24|24|0|shards|{'ok': 24}|
|A|Retention and natural transfer|d2l|24/24|24|0|shards|{'ok': 24}|
|A|Retention and natural transfer|lift|24/24|22|0|shards|{'ok': 22, 'completed_with_failures': 2}|
|A|Edits, scaling, position and block sources|ga|32/32|32|0|shards|{'ok': 32}|
|A|Edits, scaling, position and block sources|d2l|32/32|32|0|shards|{'ok': 32}|
|A|Edits, scaling, position and block sources|lift|32/32|27|0|shards|{'ok': 27, 'completed_with_failures': 5}|
|A|Official BABILong and RepoQA|ga|36/36|36|0|shards|{'ok': 36}|
|A|Official BABILong and RepoQA|d2l|36/36|36|0|shards|{'ok': 36}|
|A|Official BABILong and RepoQA|lift|36/36|33|0|shards|{'ok': 33, 'completed_with_failures': 3}|
|A|Dense/library retrieval and hybrids|ga|24/24|24|0|shards|{'ok': 24}|
|A|Dense/library retrieval and hybrids|d2l|24/24|24|0|shards|{'ok': 24}|
|A|Dense/library retrieval and hybrids|lift|24/24|22|0|shards|{'ok': 22, 'completed_with_failures': 2}|
|A|Two-fact transfer and abstention|ga|16/16|16|0|shards|{'ok': 16}|
|A|Two-fact transfer and abstention|d2l|16/16|16|0|shards|{'ok': 16}|
|A|Two-fact transfer and abstention|lift|16/16|15|0|shards|{'ok': 15, 'completed_with_failures': 1}|
|A|Capability preservation|ga|32/32|32|0|shards|{'ok': 32}|
|A|Capability preservation|d2l|32/32|32|0|shards|{'ok': 32}|
|A|Capability preservation|lift|32/32|32|0|shards|{'ok': 32}|
|A|Writing-boundary robustness|ga|32/32|32|0|shards|{'ok': 32}|
|A|Writing-boundary robustness|d2l|32/32|32|0|shards|{'ok': 32}|
|A|Append/edit full recomputation|ga|32/32|32|0|shards|{'ok': 32}|
|A|Append/edit full recomputation|d2l|32/32|32|0|shards|{'ok': 32}|
|A|Append/edit full recomputation|lift|32/32|32|0|shards|{'ok': 32}|
|A|Controlled evidence integration|ga|40/40|40|0|shards|{'ok': 40}|
|A|Controlled evidence integration|d2l|40/40|40|0|shards|{'ok': 40}|
|A|Controlled evidence integration|lift|40/40|39|0|shards|{'ok': 39, 'completed_with_failures': 1}|
|A|Merger development selection|ga|8/8|8|0|families|{'ok': 8}|
|A|Merger test (sum/mean/SVD/TIES)|ga|64/64|64|0|families|{'ok': 64}|
|A|Native online/offline append/replace|ga|64/64|64|0|families|{'ok': 64}|
|A|Dedicated read cost|ga|1/1|1|0|profiles|{'ok': 1}|
|A|Merger development selection|d2l|8/8|8|0|families|{'ok': 8}|
|A|Merger test (sum/mean/SVD/TIES)|d2l|64/64|64|0|families|{'ok': 64}|
|A|Native online/offline append/replace|d2l|64/64|64|0|families|{'ok': 64}|
|A|Dedicated read cost|d2l|1/1|1|0|profiles|{'ok': 1}|
|A|Merger development selection|lift|8/8|8|0|families|{'ok': 8}|
|A|Merger test (sum/mean/SVD/TIES)|lift|64/64|64|0|families|{'ok': 64}|
|A|Dedicated read cost|lift|1/1|1|0|profiles|{'ok': 1}|
|A|Optimizer seed 43|lift|32/32|32|0|shards|{'ok': 32}|
|A|Optimizer seed 44|lift|32/32|32|0|shards|{'ok': 32}|
|B|Closed-book and option-order transfer|entigraph_base|4/4|4|0|shards (3677questions/variant)|{'ok': 4}|
|B|Whole-corpus retrieval and full-context control|entigraph_base|8/8|8|0|shards (3677questions/budget/retriever)|{'ok': 8}|
|B|Capability preservation|entigraph_base|1/1|1|0|290-probe evaluations|{'ok': 1}|
|B|Dedicated read cost|entigraph_base|1/1|1|0|profiles|{'ok': 1}|
|B|Closed-book and option-order transfer|entigraph|4/4|4|0|shards (3677questions/variant)|{'ok': 4}|
|B|Whole-corpus retrieval and full-context control|entigraph|8/8|8|0|shards (3677questions/budget/retriever)|{'ok': 8}|
|B|Capability preservation|entigraph|1/1|1|0|290-probe evaluations|{'ok': 1}|
|B|Dedicated read cost|entigraph|1/1|1|0|profiles|{'ok': 1}|

## Running and queued work

Reported running/failed states can be historical while a training continuation is active. The following live scheduler snapshot is the operational reference.

```text
8569334|pma-analysis-writeup|RUNNING|1:45|a0001
```

## Refresh and provenance

The final evaluation aggregate was refreshed successfully by CPU job 8628036 on November 16 local time. The existing November 17 summary refresh remains pending; it is not a new scientific evaluation. The paper freezes its own data snapshot, so subsequent summary refreshes do not silently change the manuscript.

Latest actions: [November 15 evening maintenance](maintenance_nov15_evening.json), [narrowed dependencies](dependency_refinements_nov15_evening.json), [earlier follow-up](maintenance_nov15_followup.json), [merger concurrency](../configs/merger_concurrency_nov15.json), and [earlier November 15 maintenance](maintenance_nov15.json). Earlier recovery records: [quota recovery](quota_recovery_nov14.json), [November 14 follow-up](maintenance_followup_nov14.json), and [EntiGraph extension pipeline](entigraph/extensions_pipeline.json).

EntiGraph interventions requiring new training are unsupported; LIFT native external partition and incremental warm-start experiments are not applicable. No registered applicable evaluation axis has been removed.

## Outstanding plan deliverables beyond job completion

| Plan requirement | Status | Remaining work / limitation |
|---|---|---|
|Sections6–13: registered evaluations|execution_complete|All 47 registered cells have processed every unit; all 64 LIFT merger families complete. Native teacher failures remain in unconditional quality. No scientific jobs remain active at the queue audit.|
|Sections7–8: sensitivity and fixed-fact load contrasts|corrected_and_validated|Counterbalanced edit selection and fixed-anchor fact-load selection corrected; 3 tests passed and summaries rebuilt. See aggregation_correction_nov16.json for before/after values.|
|Section6: granularity, natural strata and error examples|diagnostics_published_examples_remaining|Published exact/suffix accuracy, invalid-output rates, completion-conditional gold NLL, QASPER answer-type strata, and LIFT supervision coverage. Representative error examples and fuller diagnostic strata remain.|
|Section7: stale answers and prediction stability|stale_answers_published_stability_remaining|Published exact stale/new answer rates for all 64 counterbalanced families. Token-level prediction-change summaries remain; score stability is not prediction identity.|
|Sections8–9,12: capacity and end-to-end quality–cost|phase_cost_and_storage_published_end_to_end_remaining|Published actual serialized-memory scaling, writing-phase medians, and read timing with explicit denominators. Matched end-to-end teacher/index/load/read costs and quality-cost/capacity accounting remain incomplete.|
|Sections6–12,16: per-axis figures and final synthesis|first_acl_report_complete|ACL-style working report with seven figures, generated tables, results/discussion/limitations, frozen data and provenance. Follow-up plan analyses listed separately; not submission-ready or full plan closure.|
|Section13: answerability|interpretation_limit|Existing outputs use a declared lexical abstention parser and retain false_answer fields; no calibrated uncertainty claim. Risk–coverage curves are conditional on using confidence scores, not automatically required.|
|Section5: exposure|documented_limit|Readable GA SFT diagnostic complete; unavailable/tokenized pretraining and D2L exposure not cleared. Do not claim unseen-source generalization.|
