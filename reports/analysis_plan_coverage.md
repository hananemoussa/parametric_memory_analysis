# Current analysis coverage

Updated November 18, 2026 at 18:54 UTC. **No failed jobs or broken dependencies. LIFT edits and extra seeds are complete; remaining work is running or queued.** [Outstanding jobs](outstanding_jobs.txt).

[Updated additive PDF (17:12 UTC snapshot)](../paper/parametric_memory_analysis_report.pdf) · [Latest progress and new results](latest_progress.txt) · [Methodology critique and literature](methodology_review.txt) · [Natural replacements](natural_replacement_summary.txt) · [Robust follow-up status](robust_evals/summary.txt)

| Axis | Retained evidence | Current work |
|---|---|---|
| 1 | One exact-value memorization diagnostic only; QASPER/MultiFieldQA natural QA | All three methods complete on released retention and matched-prompt controls |
| 2 | QASPER/MultiFieldQA correct/wrong/no-memory controls | BioCite main edits and extra-seed controls complete for all methods; FictionalQA LIFT seeds42/43/44 all64 documents complete |
| 3 | No identifier-based scaling inference | GA/D2L full natural sweep complete; LIFT28/265 scored batches and training continuing; all-document reads GA20/24,D2L11/24,LIFT queued |
| 4 | Official BABILong reasoning/controlled-placement results, with weak-recall caveats | Boundary/native maintenance and MuSiQue complete; GA4 test merger jobs running; D2L test and LIFT development queued |
| 5 | BABILong, RepoQA, and QASPER genuine unanswerable questions, reported separately | Released alternate-wording and MuSiQue answerability complete for all methods; reasoning denominators remain limited |
| 6 | Same official unrelated-task probes and scoring | GA/D2L complete with crossed intervals; LIFT24/32 scored batches,4 running,4 queued |
| 7 | QASPER/MultiFieldQA natural-only within-document AND same-dataset-library retrieval/hybrid results | Natural writing/storage components refreshed; retained retrieval results unchanged; matched end-to-end cost remains unfinished |
| Panel B | Released EntiGraph/QuALITY results and preservation checks | Retained |

The report retains one identifier diagnostic (64 contexts/512 exact-value questions). All other identifier-based comparisons are archived. Natural preservation uses adapters from natural documents.

New robustness studies: three prompts crossed with generation/MC on 64 FictionalQA documents/320 questions;64 MuSiQue main questions,128 released matched contexts and 176 constituent questions; all-document recall at 1/4/16 documents (192 contexts,420 unique questions); LIFT seeds 42/43/44 on 64 unchanged documents. Official scorers and full source-only writer recipes are retained.

Automatic full-document FictionalQA span edits were rejected before GPU launch because they introduced contradictory prose. Existing BioCite edits continue, with D2L’s EM-floor limitation explicit. All locally controlled arrangements, ports and analyses are labelled.

Analysis now separates native-to-singleton deployment effects from merging, reports factor bytes, and cross-resamples memory documents and unique preservation probes. Pointwise intervals are exploratory, not multiple-comparison-adjusted significance claims.

Remaining gaps: Validated full-document fact edits; Exact fact-count scaling (document load is distinct); Fully byte-matched cross-method capacity; Complete end-to-end cost; Completion of queued evaluations.

[Natural-axis job ledger](natural_axes/pipeline.json) · [Robustness/load/seed job ledger](robust_evals/pipeline.json) · [Frozen protocol](../configs/robust_evals.protocol.json) · [Historical coverage archive](archive/nov18_before_natural_replacement/analysis_plan_coverage.md)
