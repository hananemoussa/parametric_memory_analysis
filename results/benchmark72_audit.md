# Released-benchmark study scoring audit

**Snapshot taken December 10, 2026, 1:56 AM Eastern.** The audit used saved prompts, generations, scores, and timing records.
The refreshed study contains 141,952 unique score entries. Of the 141,472 entries present before and after the audit, 6 changed. Every changed entry was a locally defined RuleArena component score. The 480 new entries are from additional completed scoring. Benchmark-native primary scores were reproduced on the overlap.

## Project code corrections

- **RuleArena component credit.** The local code used substring checks. For ICL response `nba/0/005`, it credited “B and C” as operation B and “A and B” as team A. A component now requires a single choice and an affirmative decision. Component coverage uses the 179 violation cases. The benchmark's problem score uses all 216 scenarios.
- **Timing quality.** A one-query row displayed average QA quality over the entire cycle of questions. The corrected row uses the saved benchmark answer for the question exercised by that cutoff and verifies the adapter key. For the main MultiFieldQA GA timing run (8939394), this changes the displayed one-query F1 from 9.5% to 0.0%. The 1,000-query QA F1 remains 9.5%. The timing run discarded its 32-step completions, so the quality column uses the standard benchmark responses.
- **Comparison coverage.** Independent composition counts episodes only when joint writing, A alone, B alone, mean merge, sequential writing, and mean merge with evidence are available. Cumulative learning and revision coverage also require their independent-write control. The paired counterfactual table identifies its frozen cohort.
- **Update-strength control.** The archived standalone Base and gain-zero runs used identical prompt hashes. Their saved text differed in 385 of 686 matched reads and their reported primary metric differed in 34. The reason for the generation differences was undetermined from the saved records. The paired output now includes comparisons against gain zero from the same source and method for every available nonzero gain.
- **Cache compatibility.** Reused LongBench observations now require the exact frozen question record and source hash. All 350 reused question records matched, including the templates and output limits. Every Qasper retrieval observation checked matched its frozen evidence key, and the available timing QA responses used the measured adapter.

## 1. Faithful acquisition

Original QA scores are on the intersection of saved predictions across all five conditions in each row. FictionalQA multiple choice uses continuation likelihood rankings.

| Benchmark and metric | Matched | Base | ICL | GA | LIFT | PD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qasper, official LongBench F1 | 142 | 7.2% | 30.4% | 21.0% | 22.6% | 20.0% |
| MultiFieldQA-en, official LongBench F1 | 118 | 19.2% | 50.3% | 17.9% | 39.6% | 33.0% |
| FictionalQA, open-ended F1 | 144 | 8.3% | 36.2% | 37.0% | 49.8% | 35.9% |
| FictionalQA, multiple-choice accuracy | 144 | 22.9% | 88.2% | 75.0% | 70.8% | 77.8% |

| FictionalQA memory control | Matched | Matched memory MC accuracy | Unrelated memory MC accuracy |
| --- | ---: | ---: | ---: |
| GA | 144 | 75.0% | 22.9% |
| LIFT | 144 | 70.8% | 26.4% |
| PD | 144 | 77.8% | 22.2% |

Detail results use the common cohort with both coarse and fine grades in every condition. The reviewed equivalents apply to the date and quantity probes covered by the first audit. Other probes retain their original deterministic or saved semantic scores.

| Detail criterion | Matched probes | Base | ICL | GA | LIFT | PD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Coarse | 186 | 15 → 17/186 | 94 → 142/186 | 44 → 51/186 | 105 → 110/186 | 65 → 92/186 |
| Fine | 186 | 2 → 3/186 | 70 → 117/186 | 9 → 10/186 | 65 → 69/186 | 21 → 43/186 |
| Verified fine given coarse | Varies | 3/17 | 117/142 | 10/51 | 69/110 | 43/92 |

Counterfactual correctness requires the expected target response in both frozen versions of the same document. The reviewed count credits verified equivalents from the first audit.

| Both versions correct | Pairs | Base | ICL | GA | LIFT | PD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact → verified | 56 | 0 → 0/56 | 1 → 51/56 | 7 → 10/56 | 18 → 22/56 | 0 → 37/56 |

## 2. Transferable use

MuSiQue joint-question F1 uses questions with every listed condition available. The evidence condition supplies the annotated supporting passages. The audit verified identical prompt hashes across all four evidence conditions for all 192 joint and constituent prompts.

| MuSiQue condition | Matched joint questions | Base | ICL | GA | LIFT | PD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Joint question | 64 | 2.5% | 14.1% | 18.2% | 29.8% | 16.0% |
| Joint question with evidence | 64 | 14.3% | — | 65.6% | 57.3% | 28.0% |

Rule recall counts show exact → verified. The component columns are corrected project diagnostics.

| RuleArena condition | Official problem accuracy | Correct operation | Correct team | Rule recall |
| --- | ---: | ---: | ---: | ---: |
| Base | 15/216 | 15/179 | 17/179 | 0 → 3/30 |
| ICL | 18/216 | 22/179 | 17/179 | 1 → 19/30 |
| GA | 64/216 | 96/179 | 98/179 | 9 → 9/30 |
| LIFT | 24/216 | 17/179 | 17/179 | 5 → 15/30 |
| PD | 24/216 | 17/179 | 14/179 | 0 → 7/30 |
| GA+rules | 0/216 | 0/179 | 0/179 | 0 → 0/30 |
| LIFT+rules | 29/216 | 23/179 | 22/179 | 5 → 15/30 |
| PD+rules | 20/216 | 17/179 | 19/179 | 1 → 18/30 |

## 3. Cumulative learning

Each Qasper row uses the same questions across that method's joint, sequential, mean-merge, and independent comparisons. The full frozen collection has 8, 21, and 42 questions at loads of one, two, and four papers.

| Method and paper load | Matched | Joint F1 | Sequential F1 | Mean-merge F1 | Independent F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| GA, 1 paper | 8 | 23.3% | 23.3% | 23.3% | 23.3% |
| LIFT, 1 paper | 7 | 14.6% | 14.6% | 14.6% | 14.6% |
| PD, 1 paper | 8 | 13.9% | 13.9% | 13.9% | 13.9% |
| GA, 2 papers | 21 | 16.1% | 15.2% | 15.7% | 21.6% |
| LIFT, 2 papers | 7 | 40.0% | 6.1% | 32.8% | 25.9% |
| PD, 2 papers | 21 | 15.8% | 17.7% | 16.2% | 18.6% |
| GA, 4 papers | 42 | 18.6% | 16.5% | 16.5% | 20.9% |
| LIFT, 4 papers | 14 | 19.2% | 9.0% | 19.3% | 18.7% |
| PD, 4 papers | 42 | 18.2% | 13.1% | 15.3% | 18.7% |

MuSiQue composition uses the within-method intersection across all six memory conditions. The full frozen set has 64 joint questions.

| Method | Matched | A alone F1 | B alone F1 | Joint F1 | Mean F1 | Sequential F1 | Mean with evidence F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GA | 64 | 19.0% | 21.4% | 18.2% | 19.5% | 20.3% | 68.5% |
| LIFT | 51 | 21.2% | 30.7% | 37.2% | 33.6% | 33.2% | 75.9% |
| PD | 64 | 12.2% | 10.7% | 16.0% | 10.4% | 12.5% | 30.2% |

## 4. Selective adaptation

Revision counts show exact → verified on identical target pairs within each row. The requested answer is from the latest dated report.

| Method | Matched pairs | Independent revised | Original then revised | Revised then original |
| --- | ---: | ---: | ---: | ---: |
| ICL | 56 | — | 1 → 44/56 | 0 → 2/56 |
| GA | 56 | 12 → 19/56 | 1 → 2/56 | 2 → 2/56 |
| LIFT | 23 | 9 → 11/23 | 11 → 13/23 | 0 → 0/23 |
| PD | 56 | 1 → 38/56 | 1 → 41/56 | 0 → 0/56 |

Unaffected facts use the original exact aliases on identical unchanged questions across the three conditions.

| Unaffected-fact retention | Matched questions | Independent revised | Original then revised | Revised then original |
| --- | ---: | ---: | ---: | ---: |
| GA | 60 | 1/60 | 3/60 | 3/60 |
| LIFT | 23 | 5/23 | 4/23 | 5/23 |
| PD | 60 | 5/60 | 2/60 | 4/60 |

Capability preservation uses the matched intersection across all five conditions for each question and source. The same unrelated Qasper paper is used for the Base-plus-article and adapted conditions. MMLU-Pro is subject-balanced. GSM8K-Platinum strict and flexible columns use their respective extractors.

| Benchmark and metric | Matched reads per condition | Base | Base + article | GA | LIFT | PD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MMLU-Pro | 1764 | 29.6% | 27.3% | 15.1% | 20.9% | 29.7% |
| IFEval prompt strict | 1716 | 52.4% | 48.0% | 34.1% | 50.2% | 48.5% |
| IFEval prompt loose | 1716 | 58.3% | 51.5% | 35.7% | 51.6% | 50.7% |
| IFEval instruction strict | 1716 | 61.7% | 58.5% | 44.6% | 60.7% | 58.8% |
| IFEval instruction loose | 1716 | 66.8% | 61.7% | 46.5% | 62.4% | 61.3% |
| GSM8K-Platinum strict | 1800 | 38.7% | 19.6% | 0.0% | 14.1% | 31.7% |
| GSM8K-Platinum flexible | 1800 | 47.3% | 41.2% | 24.5% | 25.9% | 41.7% |

Update strength uses the same questions and source at all five gains. The zero-gain column is the within-method control.

| Benchmark and method | Matched reads per gain | Gain 0 | Gain 0.25 | Gain 0.5 | Gain 0.75 | Gain 1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MMLU-Pro, GA | 140 | 28.6% | 29.3% | 21.4% | 25.7% | 15.7% |
| MMLU-Pro, LIFT | 140 | 28.6% | 25.7% | 20.0% | 19.3% | 16.4% |
| IFEval prompt strict, GA | 100 | 57.0% | 62.0% | 57.0% | 50.0% | 35.0% |
| IFEval prompt strict, LIFT | 100 | 56.0% | 55.0% | 55.0% | 56.0% | 51.0% |
| GSM8K-Platinum flexible, GA | 100 | 61.0% | 49.0% | 45.0% | 37.0% | 16.0% |
| GSM8K-Platinum flexible, LIFT | 100 | 60.0% | 44.0% | 43.0% | 37.0% | 23.0% |

## 5. Computational efficiency

No LIFT or PD timing run broke even against ordinary ICL through 1,000 measured queries. GA first broke even against ordinary ICL at 100 queries in the main runs on both benchmarks. GA did not break even against prefix-cached ICL through 1,000 queries in MultiFieldQA-en. Qasper has no comparable 1,000-query prefix-cached result.

The retrieval quality rows use an intersection across the retrieval baseline, all three standalone memories, and all three retrieval hybrids. The cells report official LongBench F1.

| Dataset and retrieval | Matched | Retrieval only | GA alone | GA + retrieval | LIFT alone | LIFT + retrieval | PD alone | PD + retrieval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| qasper, BM25 | 142 | 24.5% | 21.0% | 33.4% | 22.6% | 28.3% | 20.0% | 27.1% |
| qasper, E5 | 142 | 26.1% | 21.0% | 34.3% | 22.6% | 32.6% | 20.0% | 26.5% |
| multifieldqa_en, BM25 | 118 | 47.0% | 17.9% | 46.2% | 39.6% | 49.2% | 33.0% | 46.1% |
| multifieldqa_en, E5 | 118 | 45.8% | 17.9% | 43.3% | 39.6% | 46.9% | 33.0% | 45.3% |

## Verification and limits

- Nine targeted local tests passed. All frozen LongBench sources and selected capability question records matched their archived counterparts. The active results include partial cells where jobs were still producing outputs.
- The benchmark-native extractors and lexical metrics retain their documented response-format and wording sensitivity. Individually reviewed content counts are supplemental and do not cover every paraphrase.
- Timing comparisons use the measured checkpoints. Quality uses the separately scored benchmark answer, and the smallest timing checkpoint can cover one distinct question.
- The [live benchmark report](benchmark72.md) contains per-condition denominators, blocked cases, further diagnostic tables, and the detailed timing results. The [paired CSV](../runs/benchmark72/paired.csv) contains the matched contrasts and uncertainty intervals.
