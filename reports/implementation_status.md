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

The full dependency graph has been submitted on preemptible-quad, with CPU preparation on preemptible-nextgen. Annotation worker 0 is running on a0003; subsequent stages await their input checks. Early LIFT reads reuse only verified adapters; first-seed training includes immediate per-document reads before extra seed replications. Official native teacher generation uses source-only files. Study-specific annotations, grading, wrappers and aggregation are listed in configs/implementation_registry.json. Sixteen CPU tests passed, including running the actual sealer and manifest validator on isolated fixtures; GPU evaluation correctness checks run inside each job. Human review and real-data manifest checks have not yet completed.

## Early LIFT evaluations — November 19, evening

User requested immediate partial results. A frozen wave covers all 1,155 newly trained adapters available at launch, including 89 batches with only a subset of sources ready. Five reading arrays and one composition array were submitted without training dependencies on preemptible-quad. There are 234 eligible composition cases, including 49 MuSiQue examples. Supplementary answer grading is queued behind this wave, independently of unfinished training. Full continuation jobs now wait for this wave, reuse its per-read prediction cache, and skip completed full batches; report collection deduplicates partial/canonical results. Eligibility uses only sealed adapter availability, never downstream correctness. Plan and job IDs: `reports/six_axis/lift_ready_latest.json` and `reports/six_axis/pipeline.json`.

## Progress and native GA repair — November 19, morning

GA and D2L finished the new scaling, fact-load, derived-question/edit, independent-source writing, and cold-write runs. LIFT has approximately 490 of 2,056 new adapters trained; capability preservation and merger evaluations continue. The native GA composition caller used `input_ids` instead of the pinned FastLoRA API's `inputs`; this was an execution bug, not a scientific failure. The call is corrected, the first complete 12-read rerun passed, and the remaining 20 affected groups are queued. Preserve the original failed outputs but exclude them as memory-performance evidence. Details: `reports/six_axis/ga_native_repair/repair.json`; current counts: `reports/six_axis/latest_status.json`.

## ESS quota recovery — November 18

The ESS group file-count limit was reached. Only files under hananemoussa were consolidated: 13,182 completed-study filesystem entries were replaced by a verified persistent archive and a scratch working copy, preserving the original result paths. New bulk manifests, outputs, and provenance use scratch; completed stages are archived back to ESS. About 15,000 file slots were free after recovery. See `reports/six_axis/completed_results_archive.json` and `reports/six_axis/quota_recovery.json`. The replacement six-axis graph has 27 submitted job groups; the first GA evaluation batches completed successfully. The new report is `paper/parametric_memory_six_axis_report.pdf`.

# Active six-axis study — November 18, 2026

The user removed transfer analysis and approved QASPER, MultiFieldQA and FictionalQA,
with MuSiQue only for composition. The new report is
[the six-axis report](../paper/parametric_memory_six_axis_report.pdf).
Missing results and submitted comparisons are labelled separately. Current jobs are in
[six_axis/pipeline.json](six_axis/pipeline.json); the earlier long/rank sweeps were
cancelled to prioritize this scope. The ESS inode quota interrupted preparation;
validated core manifests were retained and core GPU evaluations have resumed.
High-volume new manifests/results/statuses now use scratch with persistent stage archives.
The original plan and prior results are retained. Automatic annotation/grading remains
provisional pending review; job completion is not scientific validation.

# Progress check — November 18, 2026, 16:45 UTC

GA/D2L natural sweeps and preservation are complete. All three methods completed released retention, alternate wording, matched prompts and MuSiQue. LIFT scaling, preservation, edits and extra seeds continue; merger tests and remaining all-document recall are queued. No failed jobs or broken dependencies found. [Latest results and exact counts](latest_progress.txt) · [Coverage](analysis_plan_coverage.md). Older entries below are historical.

# Active natural-data replacement and methodology review — November 18, 2026

The historical47/47 execution snapshot below is superseded as a coverage claim. All accepted natural-data replacements and additional prompt/readout, MuSiQue, all-document recall, and LIFT seed controls are submitted. Automatic full-document FictionalQA span edits failed semantic review and were excluded before GPU submission. GA/D2L BioCite edit and released-wording runs are complete; LIFT remains dependency-queued. See [current coverage](analysis_plan_coverage.md), [methodology critique](methodology_review.txt), and [new job ledger](robust_evals/pipeline.json). Exact fact-count, validated full-document edits and full end-to-end cost remain scientific gaps.

# Natural-language fact-edit experiment — November 18, 2026

Launched **64 released BioCite contexts with six questions each**, evaluated unchanged and with **1, 2, or 3 cumulative natural-language fact changes** (384 fixed questions per version; 256 context versions). The factual edits are an explicitly labelled local intervention authorized by the user. GA/D2L/LIFT original evaluations precede their edited-context evaluations. LIFT uses the unchanged full recipe and two extra training seeds on eight prespecified contexts. The analysis reports baseline accuracy, old/new answers, initially-correct denominators, and unchanged-answer losses/gains. Five prelaunch checks passed. Eight GA/D2L original-context jobs are running; LIFT preparation completed for256 versions (1,530 native sentence requests). Teacher and edited-context jobs remain queued with dependencies. [Setup](natural_fact_edits/setup.txt) · [Job ledger](natural_fact_edits/pipeline.json) · [Live results](natural_fact_edits/summary.txt). These are new evaluations, separate from the original47/47 snapshot.

# New released-data evaluations — November 17, 2026

The user authorized two additional retention evaluations using existing data only. **BioCite: 64 biographical contexts, 259 questions. FictionalQA: 64 documents, 320 questions.** The unchanged author-released records are sealed. GA, D2L and full-recipe LIFT jobs have been submitted on preemptible-quad; eight GA/D2L jobs started, LIFT source-only teacher requests are prepared (2,148 requests), and teacher/training jobs are queued. Results are pending. These are additional evaluations and are not counted in the previous 47/47 snapshot. See [setup and limitations](released_fact_evals/setup.txt), [job ledger](released_fact_evals/pipeline.json), and [live summary](released_fact_evals/summary.txt). No new evaluation contexts, questions or choices were generated. Four new prelaunch checks passed.

# Current implementation status — November 16, 2026, final evaluation snapshot

All **47/47 registered method/axis cells** have processed their units, including all **64/64 LIFT merger families**. Native teacher failures remain in unconditional quality scores; processed does not mean every memory was created successfully. The current coverage snapshot has no unresolved infrastructure failures. No scientific evaluation jobs remain active; the only pending job at the latest check is the existing November 17 summary refresh (8569334).

Read the [axis-by-axis report](../paper/parametric_memory_analysis_report.pdf), [editable LaTeX](../paper/main.tex), [current coverage](analysis_plan_coverage.md), [scientific aggregate](analysis_round1_writeup.md), and [42 CSV exports](review_tables/inventory.json). The final aggregate was refreshed successfully by CPU job 8628036 at 2026-11-17 04:20:54 UTC (November 16 local time). The report freezes this snapshot. On November 17 it was simplified to eight pages: seven evaluation axes and a separate EntiGraph panel, each with desideratum, setup, results, and a short comment. The earlier ACL draft is archived in `paper/archive/acl_draft_nov16/`.

**The entire original plan is not yet complete.** The [deliverable audit](plan_deliverable_audit.json) separates completed evaluation execution from remaining matched end-to-end quality–cost/capacity analyses, fuller diagnostic/error-example coverage, and prediction-change summaries. Stale-answer rates, suffix/NLL diagnostics, natural answer-type strata, teacher coverage, and memory footprint/writing-phase curves are now published in `paper/data/`. Writing-phase timing excludes teacher generation and must not be labeled full amortization.

Paper validation checks confirm all 47 cells processed, all merger/curve family counts, teacher-coverage accounting, seven figure hashes, source-input hashes, and unchanged original-plan hash. The November 16 counterbalanced-edit/fixed-anchor aggregation corrections remain in effect; the dedicated 3-test regression check passed. Raw experiments and frozen scientific settings were not changed for report production.

## Earlier November 16 maintenance notes

Maintenance released 19 verified-ready LIFT tasks (eight variant shards and 11 seed shards) from unnecessary whole-teacher-array dependencies, restricted to preemptible-quad. Source hashes and sealed QA hashes were checked first. Slurm rejected an initial dependency on a completed teacher task absent from its active records; after validation the unnecessary dependency was cleared directly. No scientific settings changed. Three new 40GB controlled read-OOM shards 24/25/26 have bounded 80GB retry array 8595538; original failure rows are archived by the recovery helper, successful rows retain provenance, and the existing continuation covers later worker 3 shards. See [maintenance ledger](maintenance_nov15.json).

The review tables include absolute merger/maintenance scores as well as paired contrasts, actual denominators, and EntiGraph invalid-output diagnostics. Full-source EntiGraph controls cover only 2,247 of 3,677 questions; compare matched questions only. Adapted full-source invalid outputs are 667/2,247, of which 443 hit the output limit. No preservation/no-harm or exact KV-cache equivalence claim is supported. All earlier exposure and recipe-port limitations remain in the coverage report.

Validation: all 42 exported CSV row counts and hashes match their inventory, every coverage link resolves, and the original plan hash is unchanged. Scientific code/settings were not changed during this maintenance; the previous 61 scientific invariant checks remain the latest test run. The existing November 16 09:00 Eastern job 8569333 refreshes summaries, CSVs, coverage and figures when scheduled resources become available. It does not guarantee all remaining evaluations finish before review.

## November 15 follow-up

The controlled LIFT evaluation now has all 40 shards processed (39 successful and one native teacher-failure partial), with no remaining OOM rows. Both optimizer-seed sweeps finished all 32 shards. GA scaling, GA/D2L preservation and GA native maintenance also finished. All registered units are now processed in 42/47 method/axis cells; the five partial cells are LIFT variants, LIFT preservation, and GA/D2L/LIFT merger tests.

Verified sealed memory artifacts and source/config hashes before releasing 11 existing batch tasks: 28 LIFT merger families and 16 preservation shards. Batches missing required memories or variant reports retain their dependencies. Merger arrays now permit four concurrent jobs per method on preemptible-quad, with no additional families or scientific settings. The old failed 40GB variant attempt has a successful 80GB replacement, so it needs no further retry. See [follow-up ledger](maintenance_nov15_followup.json) and [bounded concurrency settings](../configs/merger_concurrency_nov15.json).

## November 15 evening maintenance

No new unresolved infrastructure failures were found. Verified memory hashes and released another eight LIFT merger families (36–39 and 56–59), plus the final four preservation shards (22–25). All preservation batches are now eligible or completed. Three remaining merger batches now depend only on their own active variant shard, instead of the whole sweep; the runner still verifies every sealed block memory before evaluation. The existing four-job merger concurrency cap is unchanged, and no duplicate retries were submitted.

At this check, LIFT variants and preservation each had 28/32 shards processed; GA/D2L/LIFT merger coverage was 42/64, 42/64 and 20/64 families. Live generated coverage takes precedence as jobs finish. See [evening ledger](maintenance_nov15_evening.json) and [exact dependency changes](dependency_refinements_nov15_evening.json).

## Historical notes through November 14

# Implementation status — 14 November 2026, evening maintenance

Project: `/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis`.
The original plan remains unchanged (SHA256 `e015260e885a2c5e5df80502b7ef21677621cac86c93f61d535a6ed0929e0b41`). The user authorized approximately64-family evaluation across all applicable axes, official implementations, and parallel preemptible execution. Controlledqa1uses the approved31shared instances; ordinaryqa1and controlledqa2/qa3remain64. The PG19training extension remains explicitly authorized and sealed.

## Current scientific progress

684 completed scored test shards appear in the latest aggregate, including processed source-specific teacher failures. Shards are execution units, not independent samples or completed experiments. `analysis_plan_coverage.md` and `.json` track47registered method/axis cells with explicit denominators and live queue snapshots.

All three methods finished primary retention/natural QA, retrieval/hybrids, read-only extensions and incremental full recomputation. GA/D2L also finished all official BABILong/RepoQA, writing-boundary robustness and controlled integration shards. LIFT has35/36benchmark shards and17/40controlled integration shards processed at the audit snapshot; the rest are resumed. All-method scaling/edit/position variants, preservation, optimizer seeds, merger tests and native maintenance remain incomplete, with running or dependency-queued recovery jobs.

Primary64-family results: GA/D2L/LIFT exact synthetic value recall0%/0%/12.5%; QASPER family-macroF1.2121/.00725/.2664; MultiFieldQA.2217/.06985/.3492. LIFT retains its two primary failed teacher sources as failed memory rows. These are complete-recipe observations, not causal attribution to writer type or a claim that LoRA cannot store facts. Memory-off, wrong-memory, recognition, NLL and full-context/oracle controls remain in the aggregate. The low D2L scores are scientific outcomes under the declared validated execution path, not a reason to select different test settings.

EntiGraph closed-book/option-transfer test is complete:3677questions per model per variant. Original-order unconditional accuracy is2049/3677=.55725 foradapted versus1445/3677=.39298 forbase. Article-family macro paired gain is.16335,95%interval[.14363,.18321] over212unique test text families. Invalid/unfinished answers remain incorrect. Option-order results and raw traces are in `entigraph/results.json`. These Llama results remain separate from PanelA.

Research figures now export to `figures/primary_paired_gains.pdf`/`.png` and `figures/analysis_plan_coverage.pdf`/`.png`, with numeric CSV and hashed provenance. Primary error bars use10000paired family-bootstrap resamples; no pooled cross-dataset score is created.

## Quota incident and recovery

The shared ESS quota interruption stopped all scientific jobs before this check. Failed/stale-running records remain preserved; the persistent JSON scan found no corrupt JSON. Idle logs were copied to scratch and verified against lossless persistent gzip archives before replacing originals with symlinks, recovering2,974,732,293bytes. `log_archive_nov14.json` records exact hashes. At the check, ESS had approximately187GBavailable; the project occupied about38GBpersistently, while source memories/caches use PAS2836scratch.

`quota_recovery_nov14.json` records one bounded recovery pass, jobs8590731–8590751. It covers GA/D2L variants, all-method preservation, unfinished native LIFT teacher/training, benchmark and controlled integration training, seeds43/44, development-only merger selection, full64-family sum/mean/SVD/TIES tests, native GA/D2L append/replace comparisons and missing D2Lcost. Successful shards and sealed memories are reused. Existing model-side teacher failures receive no extra retries. Recovery reports retain infrastructure failures separately.

A local composition manifest incorrectly included operational job ID in its immutable payload, preventing exact restart after interruption. The new payload excludes job ID/status; mathematical merger code is unchanged. Completed development families remain retained; interrupted families resume under the new runner provenance. Official PEFT/TIES implementations are unchanged.

## Previously missing PanelB paths now submitted

`entigraph/extensions_pipeline.json` records the current chain: index8591068 completed, exact evidence packing8591069 running on12CPUworkers, seal8591070, retrieval development8591071, paritygate8591072, fulltest8591073, preservation8590858, cost8591074 and summary8591075. The serial packing chain was superseded before any extension test reads. Both preservation jobs have exceeded250/290probes; packing has made verified per-question progress. Complete GPU validity of the retrieval/cost paths is not yet claimed; retrieval test waits for the development gate.

- Whole-corpus retrieval indexes all265unique encoded article texts from266native metadata records. It uses unchanged pinned rank_bm25 and official BGE-M3 at512/1024/2048reader-token budgets. Query text only; no answer/options or gold source routing. Overlap-aware packing, partial final chunks and exact R/Hprompt/evidence parity are sealed. Both models evaluate all3677test questions; eligible full-source controls are separate, and oversized contexts are explicitly unsupported.
- Preservation reuses exactly the existing98MMLU-Pro,96GSM8K and96IFEval probes. Both base checkpoints receive identical raw frozen probe text and native BOS, without instruction tuning or an invented chat template. Real Llama candidate-token continuation boundaries are validated. Official GSM8K/IFEval scorers and the declared MMLU likelihood derivative are used. Paired uncertainty is over questions for one fixed checkpoint pair, not over training runs; floor-level instruction following limits sensitivity.
- Dedicated cost uses BF16Transformers/SDPA as an explicitly labeled deployment alternative to native vLLMscientific scoring. Shared PanelA timing implementation measures batch1/4,5warmups/30repeats,64fixed greedy decoding steps, prefill/decode, cold-process loading, prefix/KVreuse and storage. OS/disk caches are uncontrolled. Historical EntiGraph writing cost is not measured or used as an exact break-even estimate.

All extension settings come from the plan or prior development-only budget validation; none are selected from closed-book test performance. Controlled EntiGraph generation remains600tokens after its original paired development validation; native temperature.1/eight-sample compatibility remains300. New retrieval development diagnostics retain invalid/truncated answers rather than dropping them.

## Validation, provenance and limitations

60CPUinvariant tests passed, including4new tests for gold-isolated retrieval queries, unchanged official QuALITYquestion formatting, answer-free preservation prompts and actual Llama candidate boundaries. Existing GPUgates remain passed: GA16Kfactor identity/full128Kcoverage (62.5GBallocated peak), exact D2Lsame-execution factors/read tokens on3devsources, nativeQwenLIFTexport/reload, BGEindex, effective-operator singleton deployment and controlled-source boundary/byte audit. Rejected MLPtiling is archived and unused.

GA128K uses only validated merge-column slicing and suppression of unused source-writing outputs; native MLP/hidden states/chunking/SVD remain unchanged. D2L uses official preprocessing/generation with declared chunkmicrobatch1 and official CPUcombine/headbiasonce; full-batch quantized numerical identity is not claimed. LIFT is fresh source-specific Mistral training using the official fixed teacher and five-epoch general-QA recipe, explicitly a backbone/template port. Teacher failures stay visible without test-driven resampling. The original31qa1structural choice and61search exclusions remain unchanged.

All18pinned official repositories remain read-only references. Local wrappers, constructions, training, runtime ports and scoring derivatives are listed in `configs/implementation_registry.json`; source/checkpoint/data locks and per-run hashes remain authoritative.

The GA training-data inventory is now pinned at `9aacaed191b2d3dcd75cb36120ee44c1b6ed3db3`. A separate CPUjob audits the released readable SFT/MetaICL JSONL files against128frozen natural primary sources using exact normalized hashes and16spaced64-word shingles. This is a post-selection diagnostic: it cannot change the test manifest. SlimPajama/tokenized pretraining copies are excluded from this bounded audit, and D2L/full-backbone exposure remains unknown. Do not claim unseen-source generalization from absence of a match.

Native LIFT external partition/warm-start interventions are not applicable. EntiGraph new-source edits, causal length/load interventions, new-domain memory writing, alternative mergers and per-document writing costs are not supported by its fixed checkpoint. Missing numerical cells stay missing. The3–4day objective remains a first honest write-up, not a promise that all slow native LIFT trainings and queued sweeps finish by then.

## Reproducible reporting

Run `PYTHONPATH=src .venvs/ga/bin/python scripts/summarize_entigraph_extensions.py`, `PYTHONPATH=src .venvs/ga/bin/python scripts/summarize_analysis_round.py`, `PYTHONPATH=src .venvs/ga/bin/python scripts/audit_analysis_coverage.py`, and `PYTHONPATH=src .venvs/d2l/bin/python scripts/plot_analysis_progress.py`. The existing November16/17write-up jobs remain scheduled. Previous status records are archived under `analysis_round1/incidents/`.

## Final follow-up repairs and dependency audit

The scheduler audit also found two LIFT variant read workers OOMing because32resident adapters require80GB. Pending variant train/read tasks are now restricted to preemptible-quad. Existing40GBtraining workers are allowed to finish; one bounded80GBread-only continuation follows each. Completed source memories are reused. Failedvariant4/5reads are queued as8591134; additional read-only continuations are8591135–8591139. A report-based completion barrier8591150 replaces dependencies on arrays containing failed infrastructure attempts.

One RepoQAteacher cache is valid JSONLines but contains a Unicode line separator that Pythonstr.splitlines treats as a record boundary. Its419physical records/2093QA pairs were decoded using LF boundaries and serialized with Unicode escapes; every parsed QA object is identical. No teacher request was regenerated. The original bytes/seal are archived, the new hash is recorded in `teacher_jsonlines_repair.json`, and benchmark29training/evaluation resumes as8591140. D2Lcost measurements failed only at JSONserialization of tensor-valued layer indices; converting those metadata values to integers fixes the save path. Replacement8591141 is queued; timing mathematics unchanged.

Composition and native maintenance no longer wait for unrelated variant reads when their source handles already exist. `quota_recovery_nov14.json:early_axis_release` records ready/waiting family manifests and jobs8591151–8591160. GA has24ready composition families, D2L64and LIFT16at release; D2L/LIFT still require their development-only selection to complete. Ready LIFTpreservation memories also start separately. Every waiting family remains in the registered remainder; no families were removed.

Scheduled aggregate rebuilds now also refresh PanelBextension summaries, the47cellcoverage audit and PDF/PNGfigures. `artifacts/provenance/entigraph_extensions_v1.zip` preserves the original extension launcher; v2archives the parallel preparation path and shared timing implementation. Actual job states take precedence over any historical snapshot in this file.

## Later follow-up — newly completed results and targeted repairs

All36LIFTbenchmark shards are now processed (including3retained teacher-failure shards). Native D2Lmaintenance completed all64families; GA completed24ready families. All methods finished development merger selection; scientific sum/mean/SVD/TIES sweeps are running. EntiGraph preservation completed290probes/model, all read-cost profiles (including D2L) completed, and EntiGraph retrieval development/parity passed before full retrieval test release.

EntiGraph preservation point scores (base→adapted): GSM8K47/96→38/96; IFEvalstrict7/96→3/96; reduced MMLU-Pro35/98→33/98. None of the paired intervals excludes more than3percentage points of harm; do not claim capability preservation. IFEval is near floor and has many output-limit hits. See`entigraph/extensions_results.json`for intervals and unconditional denominators. EntiGraph prefix/KV cost profiles changed greedy output in2of12development comparisons; these timings cannot be labeled an exact quality-preserving optimization. This affects interpretation of the timing condition, not the native vLLMtest predictions.

`maintenance_followup_nov14.json` records bounded repairs8592924–8592933. Variant11's40GBtraining OOM prevented source-memory creation, so its replacement includes full unchanged-recipe training on80GB. The other active40GBvariant workers now have80GBtraining-and-reading continuations, rather than read-only retries that would fail if training itself OOMs. Completion-barrier dependencies were updated.

Six controlled LIFTshards contained138read OOMs on40GB. Their failed rows and original consolidated results are archived with verified hashes; only OOMcache entries are removed for80GBretry. Valid predictions keep their original timing provenance, and genuine exhausted teacher failures are retained. Active controlled workers have one80GBcontinuation each to catch any later failures; the pending worker is routed toquad. All scientific sample counts, source memories, prompts and training recipes are unchanged.

The corrected exposure audit completed57,169readable official GA SFTrows, including11,888decoded MetaICL examples, with no exact/sampled64-word matches to128frozen natural sources.910tokenized auxiliary files mislabeled`.jsonl`are explicitly excluded; pretraining/D2Lexposure remains unknown.61CPUinvariants pass, including the new infrastructure-retry preservation test.

Closing snapshot:684scored shards; controlled LIFTshards7,13,14have now completed on80GBwith all72/96/96reads valid. Their66previous OOMrows remain archived; shards20/21are running and22queued. All18official repositories are clean.
