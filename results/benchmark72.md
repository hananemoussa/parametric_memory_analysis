# Released-benchmark memory study

The target is December 11, 2026 at 12:14 a.m. Eastern. Results update after evaluation jobs finish.

Active methods are GA, LIFT, and Prompt Distillation.

RuleArena NBA runs on the user's instruction to proceed. The scope of the underlying excerpt license remains unverified.

PD passed the natural-document GPU smoke test. Production coverage is reported below.

| Method | Frozen original sources or partitions | Reusable source questions ready | Standalone memory ready |
| --- | ---: | ---: | ---: |
| lift | 516 | 516 | 515 |
| pd | 516 | 516 | 516 |

Queue snapshot 2026-12-10T23:28:20.518865-05:00.

| Experiment | GA | LIFT | PD | Full-study target |
| --- | ---: | ---: | ---: | --- |
| 1.1 Acquisition | 494 | 493 | 494 | 494 source questions |
| 1.2 Detail | 240 | 238 | 240 | 240 validated probes |
| 1.3 Counterfactual sensitivity | 56 | 56 | 56 | 56 validated pairs |
| 2.1 Multi-hop transfer | 64 | 64 | 64 | 64 released questions |
| 2.2 Rule application | 216 | 216 | 216 | 216 released problems |
| 2.2 Rule recall | 30 | 30 | 30 | Up to 30 validated probes |
| 3.1 Cumulative learning | 71 | 71 | 71 | 71 question/load pairs with all four memory conditions |
| 3.2 Independent composition | 64 | 64 | 64 | 64 released questions with all six memory conditions |
| 4.1 Sequential revision | 56 | 56 | 56 | 56 target pairs with both arrival orders and an independent control |
| 4.2 Capability preservation | 5364 | 5364 | 5364 | 894 prompts per source, six sources |
| 5.1 Repeated-query cost | 1 | 1 | 1 | Two matched benchmarks through 1,000 queries |
| 5.2 Retrieval | 350 | 349 | 350 | 350 questions with both retrievers |

Detail scoring includes 6 responses for which both saved judges agreed on failure and on both rubric scores while flagging ambiguity in the response.

## FictionalQA multiple-choice accuracy

Each question is scored by ranking its four answer options by continuation likelihood.

| Condition | Questions | Correct with matching memory or baseline | Correct with unrelated memory |
| --- | ---: | ---: | ---: |
| Base | 144 | 33 | — |
| ICL | 144 | 127 | — |
| GA | 144 | 108 | 33 |
| LIFT | 144 | 102 | 38 |
| PD | 144 | 112 | 32 |

## Confirmed correct answers

Counts include answers that match an accepted reference and equivalent answers verified individually. Ambiguous responses and competing answers receive no added credit. Review targeted likely formatting misses, so these are minimum confirmed counts.

| Experiment | Condition | Check | Confirmed correct |
| --- | --- | --- | ---: |
| Counterfactual | Base | Both target versions | 0/56 |
| Counterfactual | GA | Both target versions | 10/56 |
| Counterfactual | ICL | Both target versions | 51/56 |
| Counterfactual | LIFT | Both target versions | 22/56 |
| Counterfactual | PD | Both target versions | 37/56 |
| Detail recall | Base | date, coarse | 2/31 |
| Detail recall | Base | date, fine | 1/31 |
| Detail recall | Base | number, coarse | 2/46 |
| Detail recall | Base | number, fine | 0/46 |
| Detail recall | GA | date, coarse | 10/31 |
| Detail recall | GA | date, fine | 4/31 |
| Detail recall | GA | number, coarse | 6/46 |
| Detail recall | GA | number, fine | 2/46 |
| Detail recall | ICL | date, coarse | 29/31 |
| Detail recall | ICL | date, fine | 28/31 |
| Detail recall | ICL | number, coarse | 44/46 |
| Detail recall | ICL | number, fine | 41/46 |
| Detail recall | LIFT | date, coarse | 25/31 |
| Detail recall | LIFT | date, fine | 23/31 |
| Detail recall | LIFT | number, coarse | 33/46 |
| Detail recall | LIFT | number, fine | 26/46 |
| Detail recall | PD | date, coarse | 19/31 |
| Detail recall | PD | date, fine | 16/31 |
| Detail recall | PD | number, coarse | 21/46 |
| Detail recall | PD | number, fine | 13/46 |
| NBA rule recall | Base | Rule recall | 3/30 |
| NBA rule recall | GA | Rule recall | 9/30 |
| NBA rule recall | GA+rules | Rule recall | 0/30 |
| NBA rule recall | ICL | Rule recall | 19/30 |
| NBA rule recall | LIFT | Rule recall | 15/30 |
| NBA rule recall | LIFT+rules | Rule recall | 15/30 |
| NBA rule recall | PD | Rule recall | 7/30 |
| NBA rule recall | PD+rules | Rule recall | 18/30 |

| Matched revised targets | Independent revised | Forward order | Reverse order |
| --- | ---: | ---: | ---: |
| ICL | — | 44/56 | 2/56 |
| GA | 19/56 | 2/56 | 2/56 |
| LIFT | 22/56 | 34/56 | 0/56 |
| PD | 38/56 | 41/56 | 0/56 |

## Detailed benchmark scores

Counts show the frozen cohort size and completed observations.

Token F1 for Qasper, MultiFieldQA, and MuSiQue measures overlap with the reference. It can give partial credit for incorrect facts and discount equivalent wording. GSM8K-Platinum evaluates extracted numbers, IFEval evaluates instruction compliance, and RuleArena problem accuracy evaluates the required structured decision.

| Benchmark | Condition | Subgroup | Metric | Scored | Cohort | Mean | Sum |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| counterfactual | Base | target | EM | 112 | 112 | 0.0000 | 0.000 |
| counterfactual | Base | target | F1 | 112 | 112 | 0.0296 | 3.315 |
| counterfactual | Base | target-both-versions | joint EM | 56 | 56 | 0.0000 | 0.000 |
| counterfactual | Base | target-original | EM | 56 | 56 | 0.0000 | 0.000 |
| counterfactual | Base | target-original | F1 | 56 | 56 | 0.0295 | 1.651 |
| counterfactual | Base | target-revised | EM | 56 | 56 | 0.0000 | 0.000 |
| counterfactual | Base | target-revised | F1 | 56 | 56 | 0.0297 | 1.664 |
| counterfactual | Base | unaffected | EM | 120 | 120 | 0.0000 | 0.000 |
| counterfactual | Base | unaffected | F1 | 120 | 120 | 0.0613 | 7.357 |
| counterfactual | Base | unaffected-both-versions | joint EM | 60 | 60 | 0.0000 | 0.000 |
| counterfactual | Base | unaffected-original | EM | 60 | 60 | 0.0000 | 0.000 |
| counterfactual | Base | unaffected-original | F1 | 60 | 60 | 0.0613 | 3.679 |
| counterfactual | Base | unaffected-revised | EM | 60 | 60 | 0.0000 | 0.000 |
| counterfactual | Base | unaffected-revised | F1 | 60 | 60 | 0.0613 | 3.679 |
| counterfactual | GA | target | EM | 112 | 112 | 0.2054 | 23.000 |
| counterfactual | GA | target | F1 | 112 | 112 | 0.4824 | 54.031 |
| counterfactual | GA | target-both-versions | joint EM | 56 | 56 | 0.1250 | 7.000 |
| counterfactual | GA | target-original | EM | 56 | 56 | 0.1964 | 11.000 |
| counterfactual | GA | target-original | F1 | 56 | 56 | 0.4907 | 27.481 |
| counterfactual | GA | target-original-correct | conditional EM | 11 | conditional | 0.6364 | 7.000 |
| counterfactual | GA | target-revised | EM | 56 | 56 | 0.2143 | 12.000 |
| counterfactual | GA | target-revised | F1 | 56 | 56 | 0.4741 | 26.549 |
| counterfactual | GA | unaffected | EM | 120 | 120 | 0.0167 | 2.000 |
| counterfactual | GA | unaffected | F1 | 120 | 120 | 0.3197 | 38.359 |
| counterfactual | GA | unaffected-both-versions | joint EM | 60 | 60 | 0.0167 | 1.000 |
| counterfactual | GA | unaffected-original | EM | 60 | 60 | 0.0167 | 1.000 |
| counterfactual | GA | unaffected-original | F1 | 60 | 60 | 0.3137 | 18.821 |
| counterfactual | GA | unaffected-original-correct | conditional EM | 1 | conditional | 1.0000 | 1.000 |
| counterfactual | GA | unaffected-revised | EM | 60 | 60 | 0.0167 | 1.000 |
| counterfactual | GA | unaffected-revised | F1 | 60 | 60 | 0.3256 | 19.538 |
| counterfactual | ICL | target | EM | 112 | 112 | 0.0268 | 3.000 |
| counterfactual | ICL | target | F1 | 112 | 112 | 0.3830 | 42.892 |
| counterfactual | ICL | target-both-versions | joint EM | 56 | 56 | 0.0179 | 1.000 |
| counterfactual | ICL | target-original | EM | 56 | 56 | 0.0357 | 2.000 |
| counterfactual | ICL | target-original | F1 | 56 | 56 | 0.3826 | 21.424 |
| counterfactual | ICL | target-original-correct | conditional EM | 2 | conditional | 0.5000 | 1.000 |
| counterfactual | ICL | target-revised | EM | 56 | 56 | 0.0179 | 1.000 |
| counterfactual | ICL | target-revised | F1 | 56 | 56 | 0.3834 | 21.468 |
| counterfactual | ICL | unaffected | EM | 120 | 120 | 0.0167 | 2.000 |
| counterfactual | ICL | unaffected | F1 | 120 | 120 | 0.3387 | 40.639 |
| counterfactual | ICL | unaffected-both-versions | joint EM | 60 | 60 | 0.0167 | 1.000 |
| counterfactual | ICL | unaffected-original | EM | 60 | 60 | 0.0167 | 1.000 |
| counterfactual | ICL | unaffected-original | F1 | 60 | 60 | 0.3385 | 20.310 |
| counterfactual | ICL | unaffected-original-correct | conditional EM | 1 | conditional | 1.0000 | 1.000 |
| counterfactual | ICL | unaffected-revised | EM | 60 | 60 | 0.0167 | 1.000 |
| counterfactual | ICL | unaffected-revised | F1 | 60 | 60 | 0.3388 | 20.329 |
| counterfactual | LIFT | target | EM | 112 | 112 | 0.3839 | 43.000 |
| counterfactual | LIFT | target | F1 | 112 | 112 | 0.5874 | 65.784 |
| counterfactual | LIFT | target-both-versions | joint EM | 56 | 56 | 0.3214 | 18.000 |
| counterfactual | LIFT | target-original | EM | 56 | 56 | 0.3750 | 21.000 |
| counterfactual | LIFT | target-original | F1 | 56 | 56 | 0.5864 | 32.839 |
| counterfactual | LIFT | target-original-correct | conditional EM | 21 | conditional | 0.8571 | 18.000 |
| counterfactual | LIFT | target-revised | EM | 56 | 56 | 0.3929 | 22.000 |
| counterfactual | LIFT | target-revised | F1 | 56 | 56 | 0.5883 | 32.945 |
| counterfactual | LIFT | unaffected | EM | 120 | 120 | 0.1750 | 21.000 |
| counterfactual | LIFT | unaffected | F1 | 120 | 120 | 0.4677 | 56.124 |
| counterfactual | LIFT | unaffected-both-versions | joint EM | 60 | 60 | 0.1500 | 9.000 |
| counterfactual | LIFT | unaffected-original | EM | 60 | 60 | 0.2000 | 12.000 |
| counterfactual | LIFT | unaffected-original | F1 | 60 | 60 | 0.4757 | 28.544 |
| counterfactual | LIFT | unaffected-original-correct | conditional EM | 12 | conditional | 0.7500 | 9.000 |
| counterfactual | LIFT | unaffected-revised | EM | 60 | 60 | 0.1500 | 9.000 |
| counterfactual | LIFT | unaffected-revised | F1 | 60 | 60 | 0.4597 | 27.580 |
| counterfactual | PD | target | EM | 112 | 112 | 0.0089 | 1.000 |
| counterfactual | PD | target | F1 | 112 | 112 | 0.3450 | 38.640 |
| counterfactual | PD | target-both-versions | joint EM | 56 | 56 | 0.0000 | 0.000 |
| counterfactual | PD | target-original | EM | 56 | 56 | 0.0179 | 1.000 |
| counterfactual | PD | target-original | F1 | 56 | 56 | 0.3539 | 19.818 |
| counterfactual | PD | target-original-correct | conditional EM | 1 | conditional | 0.0000 | 0.000 |
| counterfactual | PD | target-revised | EM | 56 | 56 | 0.0000 | 0.000 |
| counterfactual | PD | target-revised | F1 | 56 | 56 | 0.3361 | 18.822 |
| counterfactual | PD | unaffected | EM | 120 | 120 | 0.0333 | 4.000 |
| counterfactual | PD | unaffected | F1 | 120 | 120 | 0.3270 | 39.236 |
| counterfactual | PD | unaffected-both-versions | joint EM | 60 | 60 | 0.0167 | 1.000 |
| counterfactual | PD | unaffected-original | EM | 60 | 60 | 0.0500 | 3.000 |
| counterfactual | PD | unaffected-original | F1 | 60 | 60 | 0.3288 | 19.726 |
| counterfactual | PD | unaffected-original-correct | conditional EM | 3 | conditional | 0.3333 | 1.000 |
| counterfactual | PD | unaffected-revised | EM | 60 | 60 | 0.0167 | 1.000 |
| counterfactual | PD | unaffected-revised | F1 | 60 | 60 | 0.3252 | 19.510 |
| detail | Base | completeness | coarse | 26 | 26 | 0.1154 | 3.000 |
| detail | Base | completeness | fine | 26 | 26 | 0.0000 | 0.000 |
| detail | Base | completeness | fine given coarse | 3 | conditional | 0.0000 | 0.000 |
| detail | Base | date | coarse | 31 | 31 | 0.0000 | 0.000 |
| detail | Base | date | fine | 31 | 31 | 0.0000 | 0.000 |
| detail | Base | entity | coarse | 15 | 15 | 0.0000 | 0.000 |
| detail | Base | entity | fine | 15 | 15 | 0.0000 | 0.000 |
| detail | Base | finding | coarse | 13 | 13 | 0.0769 | 1.000 |
| detail | Base | finding | fine | 13 | 13 | 0.0000 | 0.000 |
| detail | Base | finding | fine given coarse | 1 | conditional | 0.0000 | 0.000 |
| detail | Base | location | coarse | 26 | 26 | 0.0000 | 0.000 |
| detail | Base | location | fine | 26 | 26 | 0.0000 | 0.000 |
| detail | Base | mechanism | coarse | 35 | 35 | 0.2286 | 8.000 |
| detail | Base | mechanism | fine | 35 | 35 | 0.0286 | 1.000 |
| detail | Base | mechanism | fine given coarse | 8 | conditional | 0.1250 | 1.000 |
| detail | Base | number | coarse | 46 | 46 | 0.0435 | 2.000 |
| detail | Base | number | fine | 46 | 46 | 0.0000 | 0.000 |
| detail | Base | number | fine given coarse | 2 | conditional | 0.0000 | 0.000 |
| detail | Base | qualification | coarse | 10 | 10 | 0.3000 | 3.000 |
| detail | Base | qualification | fine | 10 | 10 | 0.1000 | 1.000 |
| detail | Base | qualification | fine given coarse | 3 | conditional | 0.3333 | 1.000 |
| detail | Base | relationship | coarse | 9 | 9 | 0.2222 | 2.000 |
| detail | Base | relationship | fine | 9 | 9 | 0.0000 | 0.000 |
| detail | Base | relationship | fine given coarse | 2 | conditional | 0.0000 | 0.000 |
| detail | Base | technical configuration | coarse | 29 | 29 | 0.0000 | 0.000 |
| detail | Base | technical configuration | fine | 29 | 29 | 0.0000 | 0.000 |
| detail | GA | completeness | coarse | 26 | 26 | 0.2308 | 6.000 |
| detail | GA | completeness | fine | 26 | 26 | 0.0000 | 0.000 |
| detail | GA | completeness | fine given coarse | 6 | conditional | 0.0000 | 0.000 |
| detail | GA | date | coarse | 31 | 31 | 0.0968 | 3.000 |
| detail | GA | date | fine | 31 | 31 | 0.0968 | 3.000 |
| detail | GA | date | fine given coarse | 3 | conditional | 1.0000 | 3.000 |
| detail | GA | entity | coarse | 15 | 15 | 0.4000 | 6.000 |
| detail | GA | entity | fine | 15 | 15 | 0.2000 | 3.000 |
| detail | GA | entity | fine given coarse | 6 | conditional | 0.5000 | 3.000 |
| detail | GA | finding | coarse | 13 | 13 | 0.2308 | 3.000 |
| detail | GA | finding | fine | 13 | 13 | 0.0769 | 1.000 |
| detail | GA | finding | fine given coarse | 3 | conditional | 0.3333 | 1.000 |
| detail | GA | location | coarse | 26 | 26 | 0.1923 | 5.000 |
| detail | GA | location | fine | 26 | 26 | 0.0000 | 0.000 |
| detail | GA | location | fine given coarse | 5 | conditional | 0.0000 | 0.000 |
| detail | GA | mechanism | coarse | 35 | 35 | 0.3714 | 13.000 |
| detail | GA | mechanism | fine | 35 | 35 | 0.0286 | 1.000 |
| detail | GA | mechanism | fine given coarse | 13 | conditional | 0.0769 | 1.000 |
| detail | GA | number | coarse | 46 | 46 | 0.1304 | 6.000 |
| detail | GA | number | fine | 46 | 46 | 0.0435 | 2.000 |
| detail | GA | number | fine given coarse | 6 | conditional | 0.3333 | 2.000 |
| detail | GA | qualification | coarse | 10 | 10 | 0.3000 | 3.000 |
| detail | GA | qualification | fine | 10 | 10 | 0.0000 | 0.000 |
| detail | GA | qualification | fine given coarse | 3 | conditional | 0.0000 | 0.000 |
| detail | GA | relationship | coarse | 9 | 9 | 0.4444 | 4.000 |
| detail | GA | relationship | fine | 9 | 9 | 0.0000 | 0.000 |
| detail | GA | relationship | fine given coarse | 4 | conditional | 0.0000 | 0.000 |
| detail | GA | technical configuration | coarse | 29 | 29 | 0.1034 | 3.000 |
| detail | GA | technical configuration | fine | 29 | 29 | 0.0000 | 0.000 |
| detail | GA | technical configuration | fine given coarse | 3 | conditional | 0.0000 | 0.000 |
| detail | ICL | completeness | coarse | 26 | 26 | 0.8846 | 23.000 |
| detail | ICL | completeness | fine | 26 | 26 | 0.8077 | 21.000 |
| detail | ICL | completeness | fine given coarse | 23 | conditional | 0.9130 | 21.000 |
| detail | ICL | date | coarse | 31 | 31 | 0.0000 | 0.000 |
| detail | ICL | date | fine | 31 | 31 | 0.0000 | 0.000 |
| detail | ICL | entity | coarse | 15 | 15 | 0.2000 | 3.000 |
| detail | ICL | entity | fine | 15 | 15 | 0.2000 | 3.000 |
| detail | ICL | entity | fine given coarse | 3 | conditional | 1.0000 | 3.000 |
| detail | ICL | finding | coarse | 13 | 13 | 0.9231 | 12.000 |
| detail | ICL | finding | fine | 13 | 13 | 0.5385 | 7.000 |
| detail | ICL | finding | fine given coarse | 12 | conditional | 0.5833 | 7.000 |
| detail | ICL | location | coarse | 26 | 26 | 0.1538 | 4.000 |
| detail | ICL | location | fine | 26 | 26 | 0.1154 | 3.000 |
| detail | ICL | location | fine given coarse | 4 | conditional | 0.7500 | 3.000 |
| detail | ICL | mechanism | coarse | 35 | 35 | 1.0000 | 35.000 |
| detail | ICL | mechanism | fine | 35 | 35 | 0.6286 | 22.000 |
| detail | ICL | mechanism | fine given coarse | 35 | conditional | 0.6286 | 22.000 |
| detail | ICL | number | coarse | 46 | 46 | 0.2826 | 13.000 |
| detail | ICL | number | fine | 46 | 46 | 0.2174 | 10.000 |
| detail | ICL | number | fine given coarse | 13 | conditional | 0.7692 | 10.000 |
| detail | ICL | qualification | coarse | 10 | 10 | 0.9000 | 9.000 |
| detail | ICL | qualification | fine | 10 | 10 | 0.8000 | 8.000 |
| detail | ICL | qualification | fine given coarse | 9 | conditional | 0.8889 | 8.000 |
| detail | ICL | relationship | coarse | 9 | 9 | 0.8889 | 8.000 |
| detail | ICL | relationship | fine | 9 | 9 | 0.5556 | 5.000 |
| detail | ICL | relationship | fine given coarse | 8 | conditional | 0.6250 | 5.000 |
| detail | ICL | technical configuration | coarse | 29 | 29 | 0.6207 | 18.000 |
| detail | ICL | technical configuration | fine | 29 | 29 | 0.4138 | 12.000 |
| detail | ICL | technical configuration | fine given coarse | 18 | conditional | 0.6667 | 12.000 |
| detail | LIFT | completeness | coarse | 26 | 26 | 0.5385 | 14.000 |
| detail | LIFT | completeness | fine | 26 | 26 | 0.2308 | 6.000 |
| detail | LIFT | completeness | fine given coarse | 14 | conditional | 0.4286 | 6.000 |
| detail | LIFT | date | coarse | 31 | 31 | 0.6774 | 21.000 |
| detail | LIFT | date | fine | 31 | 31 | 0.6452 | 20.000 |
| detail | LIFT | date | fine given coarse | 21 | conditional | 0.9524 | 20.000 |
| detail | LIFT | entity | coarse | 15 | 15 | 0.4667 | 7.000 |
| detail | LIFT | entity | fine | 15 | 15 | 0.2667 | 4.000 |
| detail | LIFT | entity | fine given coarse | 7 | conditional | 0.5714 | 4.000 |
| detail | LIFT | finding | coarse | 12 | 13 | 0.3333 | 4.000 |
| detail | LIFT | finding | fine | 12 | 13 | 0.0000 | 0.000 |
| detail | LIFT | finding | fine given coarse | 4 | conditional | 0.0000 | 0.000 |
| detail | LIFT | location | coarse | 26 | 26 | 0.3846 | 10.000 |
| detail | LIFT | location | fine | 26 | 26 | 0.2692 | 7.000 |
| detail | LIFT | location | fine given coarse | 10 | conditional | 0.7000 | 7.000 |
| detail | LIFT | mechanism | coarse | 34 | 35 | 0.5882 | 20.000 |
| detail | LIFT | mechanism | fine | 34 | 35 | 0.1765 | 6.000 |
| detail | LIFT | mechanism | fine given coarse | 20 | conditional | 0.3000 | 6.000 |
| detail | LIFT | number | coarse | 46 | 46 | 0.5652 | 26.000 |
| detail | LIFT | number | fine | 46 | 46 | 0.5000 | 23.000 |
| detail | LIFT | number | fine given coarse | 26 | conditional | 0.8846 | 23.000 |
| detail | LIFT | qualification | coarse | 10 | 10 | 0.6000 | 6.000 |
| detail | LIFT | qualification | fine | 10 | 10 | 0.4000 | 4.000 |
| detail | LIFT | qualification | fine given coarse | 6 | conditional | 0.6667 | 4.000 |
| detail | LIFT | relationship | coarse | 9 | 9 | 0.4444 | 4.000 |
| detail | LIFT | relationship | fine | 9 | 9 | 0.1111 | 1.000 |
| detail | LIFT | relationship | fine given coarse | 4 | conditional | 0.2500 | 1.000 |
| detail | LIFT | technical configuration | coarse | 29 | 29 | 0.4828 | 14.000 |
| detail | LIFT | technical configuration | fine | 29 | 29 | 0.2759 | 8.000 |
| detail | LIFT | technical configuration | fine given coarse | 14 | conditional | 0.5714 | 8.000 |
| detail | PD | completeness | coarse | 26 | 26 | 0.6154 | 16.000 |
| detail | PD | completeness | fine | 26 | 26 | 0.2692 | 7.000 |
| detail | PD | completeness | fine given coarse | 16 | conditional | 0.4375 | 7.000 |
| detail | PD | date | coarse | 31 | 31 | 0.0000 | 0.000 |
| detail | PD | date | fine | 31 | 31 | 0.0000 | 0.000 |
| detail | PD | entity | coarse | 15 | 15 | 0.1333 | 2.000 |
| detail | PD | entity | fine | 15 | 15 | 0.0000 | 0.000 |
| detail | PD | entity | fine given coarse | 2 | conditional | 0.0000 | 0.000 |
| detail | PD | finding | coarse | 13 | 13 | 0.3077 | 4.000 |
| detail | PD | finding | fine | 13 | 13 | 0.0769 | 1.000 |
| detail | PD | finding | fine given coarse | 4 | conditional | 0.2500 | 1.000 |
| detail | PD | location | coarse | 26 | 26 | 0.1154 | 3.000 |
| detail | PD | location | fine | 26 | 26 | 0.0769 | 2.000 |
| detail | PD | location | fine given coarse | 3 | conditional | 0.6667 | 2.000 |
| detail | PD | mechanism | coarse | 35 | 35 | 0.6000 | 21.000 |
| detail | PD | mechanism | fine | 35 | 35 | 0.0857 | 3.000 |
| detail | PD | mechanism | fine given coarse | 21 | conditional | 0.1429 | 3.000 |
| detail | PD | number | coarse | 46 | 46 | 0.1957 | 9.000 |
| detail | PD | number | fine | 46 | 46 | 0.0870 | 4.000 |
| detail | PD | number | fine given coarse | 9 | conditional | 0.4444 | 4.000 |
| detail | PD | qualification | coarse | 10 | 10 | 0.5000 | 5.000 |
| detail | PD | qualification | fine | 10 | 10 | 0.2000 | 2.000 |
| detail | PD | qualification | fine given coarse | 5 | conditional | 0.4000 | 2.000 |
| detail | PD | relationship | coarse | 9 | 9 | 0.6667 | 6.000 |
| detail | PD | relationship | fine | 9 | 9 | 0.3333 | 3.000 |
| detail | PD | relationship | fine given coarse | 6 | conditional | 0.5000 | 3.000 |
| detail | PD | technical configuration | coarse | 29 | 29 | 0.3448 | 10.000 |
| detail | PD | technical configuration | fine | 29 | 29 | 0.0690 | 2.000 |
| detail | PD | technical configuration | fine given coarse | 10 | conditional | 0.2000 | 2.000 |
| fictionalqa | Base | all | EM | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | Base | all | F1 | 144 | 144 | 0.0831 | 11.964 |
| fictionalqa | Base | all | MC accuracy | 144 | 144 | 0.2292 | 33.000 |
| fictionalqa | Base | all | MC character-normalized accuracy | 144 | 144 | 0.1806 | 26.000 |
| fictionalqa | Base | all | invalid | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | GA | all | EM | 144 | 144 | 0.1528 | 22.000 |
| fictionalqa | GA | all | F1 | 144 | 144 | 0.3699 | 53.266 |
| fictionalqa | GA | all | MC accuracy | 144 | 144 | 0.7500 | 108.000 |
| fictionalqa | GA | all | MC character-normalized accuracy | 144 | 144 | 0.7222 | 104.000 |
| fictionalqa | GA | all | invalid | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | GA-mismatch | all | EM | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | GA-mismatch | all | F1 | 144 | 144 | 0.0565 | 8.134 |
| fictionalqa | GA-mismatch | all | MC accuracy | 144 | 144 | 0.2292 | 33.000 |
| fictionalqa | GA-mismatch | all | MC character-normalized accuracy | 144 | 144 | 0.2222 | 32.000 |
| fictionalqa | GA-mismatch | all | invalid | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | GA-mismatch-pilot | all | EM | 12 | 144 | 0.0000 | 0.000 |
| fictionalqa | GA-mismatch-pilot | all | F1 | 12 | 144 | 0.0414 | 0.496 |
| fictionalqa | GA-mismatch-pilot | all | MC accuracy | 12 | 144 | 0.2500 | 3.000 |
| fictionalqa | GA-mismatch-pilot | all | MC character-normalized accuracy | 12 | 144 | 0.2500 | 3.000 |
| fictionalqa | GA-mismatch-pilot | all | invalid | 12 | 144 | 0.0000 | 0.000 |
| fictionalqa | ICL | all | EM | 144 | 144 | 0.0417 | 6.000 |
| fictionalqa | ICL | all | F1 | 144 | 144 | 0.3617 | 52.091 |
| fictionalqa | ICL | all | MC accuracy | 144 | 144 | 0.8819 | 127.000 |
| fictionalqa | ICL | all | MC character-normalized accuracy | 144 | 144 | 0.8194 | 118.000 |
| fictionalqa | ICL | all | invalid | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | LIFT | all | EM | 144 | 144 | 0.3403 | 49.000 |
| fictionalqa | LIFT | all | F1 | 144 | 144 | 0.4976 | 71.650 |
| fictionalqa | LIFT | all | MC accuracy | 144 | 144 | 0.7083 | 102.000 |
| fictionalqa | LIFT | all | MC character-normalized accuracy | 144 | 144 | 0.6458 | 93.000 |
| fictionalqa | LIFT | all | invalid | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | LIFT-mismatch | all | EM | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | LIFT-mismatch | all | F1 | 144 | 144 | 0.0747 | 10.763 |
| fictionalqa | LIFT-mismatch | all | MC accuracy | 144 | 144 | 0.2639 | 38.000 |
| fictionalqa | LIFT-mismatch | all | MC character-normalized accuracy | 144 | 144 | 0.2014 | 29.000 |
| fictionalqa | LIFT-mismatch | all | invalid | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | LIFT-mismatch-pilot | all | EM | 12 | 144 | 0.0000 | 0.000 |
| fictionalqa | LIFT-mismatch-pilot | all | F1 | 12 | 144 | 0.0852 | 1.022 |
| fictionalqa | LIFT-mismatch-pilot | all | MC accuracy | 12 | 144 | 0.3333 | 4.000 |
| fictionalqa | LIFT-mismatch-pilot | all | MC character-normalized accuracy | 12 | 144 | 0.3333 | 4.000 |
| fictionalqa | LIFT-mismatch-pilot | all | invalid | 12 | 144 | 0.0000 | 0.000 |
| fictionalqa | PD | all | EM | 144 | 144 | 0.0417 | 6.000 |
| fictionalqa | PD | all | F1 | 144 | 144 | 0.3593 | 51.740 |
| fictionalqa | PD | all | MC accuracy | 144 | 144 | 0.7778 | 112.000 |
| fictionalqa | PD | all | MC character-normalized accuracy | 144 | 144 | 0.7083 | 102.000 |
| fictionalqa | PD | all | invalid | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | PD-mismatch | all | EM | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | PD-mismatch | all | F1 | 144 | 144 | 0.1433 | 20.635 |
| fictionalqa | PD-mismatch | all | MC accuracy | 144 | 144 | 0.2222 | 32.000 |
| fictionalqa | PD-mismatch | all | MC character-normalized accuracy | 144 | 144 | 0.1875 | 27.000 |
| fictionalqa | PD-mismatch | all | invalid | 144 | 144 | 0.0000 | 0.000 |
| fictionalqa | PD-mismatch-pilot | all | EM | 12 | 144 | 0.0000 | 0.000 |
| fictionalqa | PD-mismatch-pilot | all | F1 | 12 | 144 | 0.2600 | 3.121 |
| fictionalqa | PD-mismatch-pilot | all | MC accuracy | 12 | 144 | 0.4167 | 5.000 |
| fictionalqa | PD-mismatch-pilot | all | MC character-normalized accuracy | 12 | 144 | 0.1667 | 2.000 |
| fictionalqa | PD-mismatch-pilot | all | invalid | 12 | 144 | 0.0000 | 0.000 |
| ifeval | Base | all | instruction_loose | 300 | 300 | 0.6659 | 305.000 |
| ifeval | Base | all | instruction_strict | 300 | 300 | 0.6157 | 282.000 |
| ifeval | Base | all | prompt_loose | 300 | 300 | 0.5767 | 173.000 |
| ifeval | Base | all | prompt_strict | 300 | 300 | 0.5200 | 156.000 |
| ifeval | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | instruction_loose | 300 | 300 | 0.5939 | 272.000 |
| ifeval | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | instruction_strict | 300 | 300 | 0.5721 | 262.000 |
| ifeval | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | prompt_loose | 300 | 300 | 0.4800 | 144.000 |
| ifeval | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | prompt_strict | 300 | 300 | 0.4600 | 138.000 |
| ifeval | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | instruction_loose | 300 | 300 | 0.6419 | 294.000 |
| ifeval | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | instruction_strict | 300 | 300 | 0.6026 | 276.000 |
| ifeval | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | prompt_loose | 300 | 300 | 0.5400 | 162.000 |
| ifeval | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | prompt_strict | 300 | 300 | 0.4933 | 148.000 |
| ifeval | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | instruction_loose | 300 | 300 | 0.6135 | 281.000 |
| ifeval | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | instruction_strict | 300 | 300 | 0.5830 | 267.000 |
| ifeval | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | prompt_loose | 300 | 300 | 0.4967 | 149.000 |
| ifeval | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | prompt_strict | 300 | 300 | 0.4667 | 140.000 |
| ifeval | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | instruction_loose | 300 | 300 | 0.6026 | 276.000 |
| ifeval | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | instruction_strict | 300 | 300 | 0.5611 | 257.000 |
| ifeval | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | prompt_loose | 300 | 300 | 0.5033 | 151.000 |
| ifeval | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | prompt_strict | 300 | 300 | 0.4567 | 137.000 |
| ifeval | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | instruction_loose | 300 | 300 | 0.6070 | 278.000 |
| ifeval | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | instruction_strict | 300 | 300 | 0.5677 | 260.000 |
| ifeval | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | prompt_loose | 300 | 300 | 0.5000 | 150.000 |
| ifeval | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | prompt_strict | 300 | 300 | 0.4567 | 137.000 |
| ifeval | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | instruction_loose | 300 | 300 | 0.6419 | 294.000 |
| ifeval | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | instruction_strict | 300 | 300 | 0.6157 | 282.000 |
| ifeval | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | prompt_loose | 300 | 300 | 0.5367 | 161.000 |
| ifeval | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | prompt_strict | 300 | 300 | 0.5200 | 156.000 |
| ifeval | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | instruction_loose | 300 | 300 | 0.4694 | 215.000 |
| ifeval | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | instruction_strict | 300 | 300 | 0.4520 | 207.000 |
| ifeval | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | prompt_loose | 300 | 300 | 0.3500 | 105.000 |
| ifeval | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | prompt_strict | 300 | 300 | 0.3367 | 101.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | instruction_loose | 300 | 300 | 0.4651 | 213.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | instruction_strict | 300 | 300 | 0.4323 | 198.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | prompt_loose | 300 | 300 | 0.3500 | 105.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | prompt_strict | 300 | 300 | 0.3267 | 98.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | instruction_loose | 50 | 300 | 0.6923 | 54.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | instruction_strict | 50 | 300 | 0.6667 | 52.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | prompt_loose | 50 | 300 | 0.6000 | 30.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | prompt_strict | 50 | 300 | 0.5800 | 29.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | instruction_loose | 50 | 300 | 0.6923 | 54.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | instruction_strict | 50 | 300 | 0.6667 | 52.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | prompt_loose | 50 | 300 | 0.5800 | 29.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | prompt_strict | 50 | 300 | 0.5600 | 28.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | instruction_loose | 50 | 300 | 0.6538 | 51.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | instruction_strict | 50 | 300 | 0.6282 | 49.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | prompt_loose | 50 | 300 | 0.5600 | 28.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | prompt_strict | 50 | 300 | 0.5400 | 27.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | instruction_loose | 50 | 300 | 0.6154 | 48.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | instruction_strict | 50 | 300 | 0.5769 | 45.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | prompt_loose | 50 | 300 | 0.5800 | 29.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | prompt_strict | 50 | 300 | 0.5400 | 27.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | instruction_loose | 50 | 300 | 0.5256 | 41.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | instruction_strict | 50 | 300 | 0.4615 | 36.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | prompt_loose | 50 | 300 | 0.4200 | 21.000 |
| ifeval | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | prompt_strict | 50 | 300 | 0.3800 | 19.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | instruction_loose | 300 | 300 | 0.4367 | 200.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | instruction_strict | 300 | 300 | 0.4214 | 193.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | prompt_loose | 300 | 300 | 0.3267 | 98.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | prompt_strict | 300 | 300 | 0.3133 | 94.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | instruction_loose | 50 | 300 | 0.6795 | 53.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | instruction_strict | 50 | 300 | 0.6410 | 50.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | prompt_loose | 50 | 300 | 0.5800 | 29.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | prompt_strict | 50 | 300 | 0.5600 | 28.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | instruction_loose | 50 | 300 | 0.7821 | 61.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | instruction_strict | 50 | 300 | 0.7564 | 59.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | prompt_loose | 50 | 300 | 0.6800 | 34.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | prompt_strict | 50 | 300 | 0.6800 | 34.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | instruction_loose | 50 | 300 | 0.6667 | 52.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | instruction_strict | 50 | 300 | 0.6410 | 50.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | prompt_loose | 50 | 300 | 0.6200 | 31.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | prompt_strict | 50 | 300 | 0.6000 | 30.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | instruction_loose | 50 | 300 | 0.6538 | 51.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | instruction_strict | 50 | 300 | 0.5641 | 44.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | prompt_loose | 50 | 300 | 0.5600 | 28.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | prompt_strict | 50 | 300 | 0.4600 | 23.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | instruction_loose | 50 | 300 | 0.4359 | 34.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | instruction_strict | 50 | 300 | 0.4103 | 32.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | prompt_loose | 50 | 300 | 0.3400 | 17.000 |
| ifeval | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | prompt_strict | 50 | 300 | 0.3200 | 16.000 |
| ifeval | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | instruction_loose | 300 | 300 | 0.4694 | 215.000 |
| ifeval | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | instruction_strict | 300 | 300 | 0.4563 | 209.000 |
| ifeval | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | prompt_loose | 300 | 300 | 0.3667 | 110.000 |
| ifeval | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | prompt_strict | 300 | 300 | 0.3567 | 107.000 |
| ifeval | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | instruction_loose | 300 | 300 | 0.4913 | 225.000 |
| ifeval | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | instruction_strict | 300 | 300 | 0.4738 | 217.000 |
| ifeval | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | prompt_loose | 300 | 300 | 0.3800 | 114.000 |
| ifeval | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | prompt_strict | 300 | 300 | 0.3667 | 110.000 |
| ifeval | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | instruction_loose | 300 | 300 | 0.4498 | 206.000 |
| ifeval | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | instruction_strict | 300 | 300 | 0.4236 | 194.000 |
| ifeval | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | prompt_loose | 300 | 300 | 0.3433 | 103.000 |
| ifeval | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | prompt_strict | 300 | 300 | 0.3133 | 94.000 |
| ifeval | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | instruction_loose | 300 | 300 | 0.6266 | 287.000 |
| ifeval | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | instruction_strict | 300 | 300 | 0.6048 | 277.000 |
| ifeval | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | prompt_loose | 300 | 300 | 0.5100 | 153.000 |
| ifeval | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | prompt_strict | 300 | 300 | 0.4900 | 147.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | instruction_loose | 300 | 300 | 0.6223 | 285.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | instruction_strict | 300 | 300 | 0.6135 | 281.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | prompt_loose | 300 | 300 | 0.4933 | 148.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | prompt_strict | 300 | 300 | 0.4867 | 146.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | instruction_loose | 50 | 300 | 0.6795 | 53.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | instruction_strict | 50 | 300 | 0.6410 | 50.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | prompt_loose | 50 | 300 | 0.5800 | 29.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | prompt_strict | 50 | 300 | 0.5600 | 28.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | instruction_loose | 50 | 300 | 0.7308 | 57.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | instruction_strict | 50 | 300 | 0.7179 | 56.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | prompt_loose | 50 | 300 | 0.6600 | 33.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | prompt_strict | 50 | 300 | 0.6400 | 32.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | instruction_loose | 50 | 300 | 0.6538 | 51.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | instruction_strict | 50 | 300 | 0.6282 | 49.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | prompt_loose | 50 | 300 | 0.5600 | 28.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | prompt_strict | 50 | 300 | 0.5400 | 27.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | instruction_loose | 50 | 300 | 0.6667 | 52.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | instruction_strict | 50 | 300 | 0.6410 | 50.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | prompt_loose | 50 | 300 | 0.5600 | 28.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | prompt_strict | 50 | 300 | 0.5400 | 27.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | instruction_loose | 50 | 300 | 0.6410 | 50.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | instruction_strict | 50 | 300 | 0.6154 | 48.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | prompt_loose | 50 | 300 | 0.5600 | 28.000 |
| ifeval | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | prompt_strict | 50 | 300 | 0.5200 | 26.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | instruction_loose | 300 | 300 | 0.6070 | 278.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | instruction_strict | 300 | 300 | 0.5895 | 270.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | prompt_loose | 300 | 300 | 0.4933 | 148.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | prompt_strict | 300 | 300 | 0.4767 | 143.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | instruction_loose | 50 | 300 | 0.6795 | 53.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | instruction_strict | 50 | 300 | 0.6410 | 50.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | prompt_loose | 50 | 300 | 0.5800 | 29.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | prompt_strict | 50 | 300 | 0.5600 | 28.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | instruction_loose | 50 | 300 | 0.6410 | 50.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | instruction_strict | 50 | 300 | 0.6026 | 47.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | prompt_loose | 50 | 300 | 0.5000 | 25.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | prompt_strict | 50 | 300 | 0.4600 | 23.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | instruction_loose | 50 | 300 | 0.7051 | 55.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | instruction_strict | 50 | 300 | 0.6667 | 52.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | prompt_loose | 50 | 300 | 0.6000 | 30.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | prompt_strict | 50 | 300 | 0.5600 | 28.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | instruction_loose | 50 | 300 | 0.6667 | 52.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | instruction_strict | 50 | 300 | 0.6410 | 50.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | prompt_loose | 50 | 300 | 0.6200 | 31.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | prompt_strict | 50 | 300 | 0.5800 | 29.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | instruction_loose | 50 | 300 | 0.5897 | 46.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | instruction_strict | 50 | 300 | 0.5641 | 44.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | prompt_loose | 50 | 300 | 0.5200 | 26.000 |
| ifeval | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | prompt_strict | 50 | 300 | 0.5000 | 25.000 |
| ifeval | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | instruction_loose | 300 | 300 | 0.6201 | 284.000 |
| ifeval | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | instruction_strict | 300 | 300 | 0.5895 | 270.000 |
| ifeval | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | prompt_loose | 300 | 300 | 0.5100 | 153.000 |
| ifeval | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | prompt_strict | 300 | 300 | 0.4867 | 146.000 |
| ifeval | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | instruction_loose | 300 | 300 | 0.6354 | 291.000 |
| ifeval | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | instruction_strict | 300 | 300 | 0.6201 | 284.000 |
| ifeval | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | prompt_loose | 300 | 300 | 0.5333 | 160.000 |
| ifeval | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | prompt_strict | 300 | 300 | 0.5267 | 158.000 |
| ifeval | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | instruction_loose | 300 | 300 | 0.6245 | 286.000 |
| ifeval | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | instruction_strict | 300 | 300 | 0.6223 | 285.000 |
| ifeval | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | prompt_loose | 300 | 300 | 0.5267 | 158.000 |
| ifeval | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | prompt_strict | 300 | 300 | 0.5200 | 156.000 |
| ifeval | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | instruction_loose | 300 | 300 | 0.6070 | 278.000 |
| ifeval | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | instruction_strict | 300 | 300 | 0.5830 | 267.000 |
| ifeval | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | prompt_loose | 300 | 300 | 0.4933 | 148.000 |
| ifeval | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | prompt_strict | 300 | 300 | 0.4733 | 142.000 |
| ifeval | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | instruction_loose | 300 | 300 | 0.6201 | 284.000 |
| ifeval | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | instruction_strict | 300 | 300 | 0.5917 | 271.000 |
| ifeval | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | prompt_loose | 300 | 300 | 0.5300 | 159.000 |
| ifeval | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | prompt_strict | 300 | 300 | 0.5033 | 151.000 |
| ifeval | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | instruction_loose | 300 | 300 | 0.6179 | 283.000 |
| ifeval | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | instruction_strict | 300 | 300 | 0.5939 | 272.000 |
| ifeval | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | prompt_loose | 300 | 300 | 0.5033 | 151.000 |
| ifeval | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | prompt_strict | 300 | 300 | 0.4833 | 145.000 |
| ifeval | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | instruction_loose | 300 | 300 | 0.5808 | 266.000 |
| ifeval | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | instruction_strict | 300 | 300 | 0.5568 | 255.000 |
| ifeval | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | prompt_loose | 300 | 300 | 0.4533 | 136.000 |
| ifeval | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | prompt_strict | 300 | 300 | 0.4267 | 128.000 |
| ifeval | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | instruction_loose | 300 | 300 | 0.6245 | 286.000 |
| ifeval | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | instruction_strict | 300 | 300 | 0.5983 | 274.000 |
| ifeval | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | prompt_loose | 300 | 300 | 0.5233 | 157.000 |
| ifeval | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | prompt_strict | 300 | 300 | 0.5000 | 150.000 |
| ifeval | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | instruction_loose | 300 | 300 | 0.6266 | 287.000 |
| ifeval | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | instruction_strict | 300 | 300 | 0.6070 | 278.000 |
| ifeval | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | prompt_loose | 300 | 300 | 0.5067 | 152.000 |
| ifeval | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | prompt_strict | 300 | 300 | 0.5000 | 150.000 |
| mmlu_pro | Base | all | accuracy | 294 | 294 | 0.2959 | 87.000 |
| mmlu_pro | Base | all | invalid | 294 | 294 | 0.0272 | 8.000 |
| mmlu_pro | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | accuracy | 294 | 294 | 0.2925 | 86.000 |
| mmlu_pro | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | invalid | 294 | 294 | 0.0238 | 7.000 |
| mmlu_pro | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | accuracy | 294 | 294 | 0.2483 | 73.000 |
| mmlu_pro | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | invalid | 294 | 294 | 0.0884 | 26.000 |
| mmlu_pro | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | accuracy | 294 | 294 | 0.2891 | 85.000 |
| mmlu_pro | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | invalid | 294 | 294 | 0.0238 | 7.000 |
| mmlu_pro | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | accuracy | 294 | 294 | 0.2959 | 87.000 |
| mmlu_pro | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | invalid | 294 | 294 | 0.0136 | 4.000 |
| mmlu_pro | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | accuracy | 294 | 294 | 0.2687 | 79.000 |
| mmlu_pro | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | invalid | 294 | 294 | 0.0272 | 8.000 |
| mmlu_pro | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | accuracy | 294 | 294 | 0.2415 | 71.000 |
| mmlu_pro | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | invalid | 294 | 294 | 0.0442 | 13.000 |
| mmlu_pro | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | accuracy | 294 | 294 | 0.1599 | 47.000 |
| mmlu_pro | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | invalid | 294 | 294 | 0.2585 | 76.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | accuracy | 294 | 294 | 0.1905 | 56.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | invalid | 294 | 294 | 0.1803 | 53.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | accuracy | 70 | 294 | 0.2857 | 20.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | invalid | 70 | 294 | 0.0143 | 1.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | accuracy | 70 | 294 | 0.3000 | 21.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | invalid | 70 | 294 | 0.0143 | 1.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | accuracy | 70 | 294 | 0.2143 | 15.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | invalid | 70 | 294 | 0.0286 | 2.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | accuracy | 70 | 294 | 0.2857 | 20.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | invalid | 70 | 294 | 0.0571 | 4.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | accuracy | 70 | 294 | 0.2286 | 16.000 |
| mmlu_pro | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | invalid | 70 | 294 | 0.1714 | 12.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | accuracy | 294 | 294 | 0.0952 | 28.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | invalid | 294 | 294 | 0.3027 | 89.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | accuracy | 70 | 294 | 0.2857 | 20.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | invalid | 70 | 294 | 0.0143 | 1.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | accuracy | 70 | 294 | 0.2857 | 20.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | invalid | 70 | 294 | 0.0143 | 1.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | accuracy | 70 | 294 | 0.2143 | 15.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | invalid | 70 | 294 | 0.0286 | 2.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | accuracy | 70 | 294 | 0.2286 | 16.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | invalid | 70 | 294 | 0.1714 | 12.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | accuracy | 70 | 294 | 0.0857 | 6.000 |
| mmlu_pro | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | invalid | 70 | 294 | 0.3857 | 27.000 |
| mmlu_pro | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | accuracy | 294 | 294 | 0.1122 | 33.000 |
| mmlu_pro | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | invalid | 294 | 294 | 0.3605 | 106.000 |
| mmlu_pro | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | accuracy | 294 | 294 | 0.1667 | 49.000 |
| mmlu_pro | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | invalid | 294 | 294 | 0.2653 | 78.000 |
| mmlu_pro | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | accuracy | 294 | 294 | 0.1837 | 54.000 |
| mmlu_pro | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | invalid | 294 | 294 | 0.1905 | 56.000 |
| mmlu_pro | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | accuracy | 294 | 294 | 0.2177 | 64.000 |
| mmlu_pro | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | invalid | 294 | 294 | 0.1395 | 41.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | accuracy | 294 | 294 | 0.2041 | 60.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | invalid | 294 | 294 | 0.1599 | 47.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | accuracy | 70 | 294 | 0.2857 | 20.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | invalid | 70 | 294 | 0.0143 | 1.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | accuracy | 70 | 294 | 0.2714 | 19.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | invalid | 70 | 294 | 0.0571 | 4.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | accuracy | 70 | 294 | 0.2143 | 15.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | invalid | 70 | 294 | 0.0714 | 5.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | accuracy | 70 | 294 | 0.1714 | 12.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | invalid | 70 | 294 | 0.1571 | 11.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | accuracy | 70 | 294 | 0.1857 | 13.000 |
| mmlu_pro | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | invalid | 70 | 294 | 0.1857 | 13.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | accuracy | 294 | 294 | 0.2007 | 59.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | invalid | 294 | 294 | 0.2245 | 66.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | accuracy | 70 | 294 | 0.2857 | 20.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | invalid | 70 | 294 | 0.0143 | 1.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | accuracy | 70 | 294 | 0.2429 | 17.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | invalid | 70 | 294 | 0.0429 | 3.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | accuracy | 70 | 294 | 0.1857 | 13.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | invalid | 70 | 294 | 0.0571 | 4.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | accuracy | 70 | 294 | 0.2143 | 15.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | invalid | 70 | 294 | 0.1857 | 13.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | accuracy | 70 | 294 | 0.1429 | 10.000 |
| mmlu_pro | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | invalid | 70 | 294 | 0.2286 | 16.000 |
| mmlu_pro | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | accuracy | 294 | 294 | 0.2347 | 69.000 |
| mmlu_pro | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | invalid | 294 | 294 | 0.2381 | 70.000 |
| mmlu_pro | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | accuracy | 294 | 294 | 0.1837 | 54.000 |
| mmlu_pro | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | invalid | 294 | 294 | 0.1939 | 57.000 |
| mmlu_pro | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | accuracy | 294 | 294 | 0.2109 | 62.000 |
| mmlu_pro | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | invalid | 294 | 294 | 0.1667 | 49.000 |
| mmlu_pro | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | accuracy | 294 | 294 | 0.3095 | 91.000 |
| mmlu_pro | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | invalid | 294 | 294 | 0.0510 | 15.000 |
| mmlu_pro | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | accuracy | 294 | 294 | 0.2959 | 87.000 |
| mmlu_pro | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | invalid | 294 | 294 | 0.0374 | 11.000 |
| mmlu_pro | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | accuracy | 294 | 294 | 0.2755 | 81.000 |
| mmlu_pro | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | invalid | 294 | 294 | 0.0714 | 21.000 |
| mmlu_pro | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | accuracy | 294 | 294 | 0.2925 | 86.000 |
| mmlu_pro | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | invalid | 294 | 294 | 0.0476 | 14.000 |
| mmlu_pro | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | accuracy | 294 | 294 | 0.2993 | 88.000 |
| mmlu_pro | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | invalid | 294 | 294 | 0.0476 | 14.000 |
| mmlu_pro | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | accuracy | 294 | 294 | 0.3095 | 91.000 |
| mmlu_pro | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | invalid | 294 | 294 | 0.0510 | 15.000 |
| multifieldqa_en | Base | all | EM | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | Base | all | F1 | 150 | 150 | 0.1859 | 27.889 |
| multifieldqa_en | Base | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | Base+BM25 | all | EM | 150 | 150 | 0.1333 | 20.000 |
| multifieldqa_en | Base+BM25 | all | F1 | 150 | 150 | 0.4553 | 68.296 |
| multifieldqa_en | Base+BM25 | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | Base+E5 | all | EM | 150 | 150 | 0.1200 | 18.000 |
| multifieldqa_en | Base+E5 | all | F1 | 150 | 150 | 0.4467 | 67.009 |
| multifieldqa_en | Base+E5 | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | GA | all | EM | 150 | 150 | 0.0200 | 3.000 |
| multifieldqa_en | GA | all | F1 | 150 | 150 | 0.1924 | 28.859 |
| multifieldqa_en | GA | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | GA+BM25 | all | EM | 150 | 150 | 0.1733 | 26.000 |
| multifieldqa_en | GA+BM25 | all | F1 | 150 | 150 | 0.4657 | 69.857 |
| multifieldqa_en | GA+BM25 | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | GA+E5 | all | EM | 150 | 150 | 0.1733 | 26.000 |
| multifieldqa_en | GA+E5 | all | F1 | 150 | 150 | 0.4521 | 67.818 |
| multifieldqa_en | GA+E5 | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | ICL | all | EM | 150 | 150 | 0.1200 | 18.000 |
| multifieldqa_en | ICL | all | F1 | 150 | 150 | 0.4795 | 71.932 |
| multifieldqa_en | ICL | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | ICL-prefix-cached | all | EM | 150 | 150 | 0.1200 | 18.000 |
| multifieldqa_en | ICL-prefix-cached | all | F1 | 150 | 150 | 0.4782 | 71.733 |
| multifieldqa_en | ICL-prefix-cached | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | LIFT | all | EM | 150 | 150 | 0.1533 | 23.000 |
| multifieldqa_en | LIFT | all | F1 | 150 | 150 | 0.3985 | 59.774 |
| multifieldqa_en | LIFT | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | LIFT+BM25 | all | EM | 150 | 150 | 0.2267 | 34.000 |
| multifieldqa_en | LIFT+BM25 | all | F1 | 150 | 150 | 0.5083 | 76.248 |
| multifieldqa_en | LIFT+BM25 | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | LIFT+E5 | all | EM | 150 | 150 | 0.2133 | 32.000 |
| multifieldqa_en | LIFT+E5 | all | F1 | 150 | 150 | 0.4932 | 73.984 |
| multifieldqa_en | LIFT+E5 | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | PD | all | EM | 150 | 150 | 0.0533 | 8.000 |
| multifieldqa_en | PD | all | F1 | 150 | 150 | 0.3266 | 48.988 |
| multifieldqa_en | PD | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | PD+BM25 | all | EM | 150 | 150 | 0.1200 | 18.000 |
| multifieldqa_en | PD+BM25 | all | F1 | 150 | 150 | 0.4491 | 67.368 |
| multifieldqa_en | PD+BM25 | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| multifieldqa_en | PD+E5 | all | EM | 150 | 150 | 0.1133 | 17.000 |
| multifieldqa_en | PD+E5 | all | F1 | 150 | 150 | 0.4399 | 65.981 |
| multifieldqa_en | PD+E5 | all | invalid | 150 | 150 | 0.0000 | 0.000 |
| musique | Base | hop1 | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | Base | hop1 | F1 | 64 | 64 | 0.0317 | 2.031 |
| musique | Base | hop1-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | Base | hop1-cross-group | F1 | 32 | 32 | 0.0241 | 0.770 |
| musique | Base | hop2 | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | Base | hop2 | F1 | 64 | 64 | 0.0602 | 3.853 |
| musique | Base | hop2-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | Base | hop2-cross-group | F1 | 32 | 32 | 0.0551 | 1.765 |
| musique | Base | joint | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | Base | joint | F1 | 64 | 64 | 0.0255 | 1.632 |
| musique | Base | joint-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | Base | joint-cross-group | F1 | 32 | 32 | 0.0237 | 0.760 |
| musique | Base+evidence | hop1 | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | Base+evidence | hop1 | F1 | 64 | 64 | 0.1246 | 7.977 |
| musique | Base+evidence | hop1-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | Base+evidence | hop1-cross-group | F1 | 32 | 32 | 0.1197 | 3.831 |
| musique | Base+evidence | hop2 | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | Base+evidence | hop2 | F1 | 64 | 64 | 0.1703 | 10.896 |
| musique | Base+evidence | hop2-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | Base+evidence | hop2-cross-group | F1 | 32 | 32 | 0.1745 | 5.583 |
| musique | Base+evidence | joint | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | Base+evidence | joint | F1 | 64 | 64 | 0.1433 | 9.172 |
| musique | Base+evidence | joint-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | Base+evidence | joint-cross-group | F1 | 32 | 32 | 0.1486 | 4.754 |
| musique | GA | hop1 | EM | 64 | 64 | 0.2969 | 19.000 |
| musique | GA | hop1 | F1 | 64 | 64 | 0.3637 | 23.280 |
| musique | GA | hop1-cross-group | EM | 32 | 32 | 0.2500 | 8.000 |
| musique | GA | hop1-cross-group | F1 | 32 | 32 | 0.3150 | 10.080 |
| musique | GA | hop2 | EM | 64 | 64 | 0.3594 | 23.000 |
| musique | GA | hop2 | F1 | 64 | 64 | 0.4855 | 31.074 |
| musique | GA | hop2-cross-group | EM | 32 | 32 | 0.3438 | 11.000 |
| musique | GA | hop2-cross-group | F1 | 32 | 32 | 0.4423 | 14.155 |
| musique | GA | joint | EM | 64 | 64 | 0.0781 | 5.000 |
| musique | GA | joint | F1 | 64 | 64 | 0.1821 | 11.657 |
| musique | GA | joint-both-hops-correct | EM | 6 | conditional | 0.5000 | 3.000 |
| musique | GA | joint-both-hops-correct | F1 | 6 | conditional | 0.5833 | 3.500 |
| musique | GA | joint-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | GA | joint-cross-group | F1 | 32 | 32 | 0.1669 | 5.340 |
| musique | GA | joint-cross-group-both-hops-correct | EM | 2 | conditional | 0.5000 | 1.000 |
| musique | GA | joint-cross-group-both-hops-correct | F1 | 2 | conditional | 0.5000 | 1.000 |
| musique | GA+evidence | hop1 | EM | 64 | 64 | 0.8438 | 54.000 |
| musique | GA+evidence | hop1 | F1 | 64 | 64 | 0.8812 | 56.400 |
| musique | GA+evidence | hop1-cross-group | EM | 32 | 32 | 0.7812 | 25.000 |
| musique | GA+evidence | hop1-cross-group | F1 | 32 | 32 | 0.8063 | 25.800 |
| musique | GA+evidence | hop2 | EM | 64 | 64 | 0.6406 | 41.000 |
| musique | GA+evidence | hop2 | F1 | 64 | 64 | 0.7524 | 48.151 |
| musique | GA+evidence | hop2-cross-group | EM | 32 | 32 | 0.6562 | 21.000 |
| musique | GA+evidence | hop2-cross-group | F1 | 32 | 32 | 0.7638 | 24.443 |
| musique | GA+evidence | joint | EM | 64 | 64 | 0.5781 | 37.000 |
| musique | GA+evidence | joint | F1 | 64 | 64 | 0.6560 | 41.982 |
| musique | GA+evidence | joint-both-hops-correct | EM | 35 | conditional | 0.8286 | 29.000 |
| musique | GA+evidence | joint-both-hops-correct | F1 | 35 | conditional | 0.8476 | 29.667 |
| musique | GA+evidence | joint-cross-group | EM | 32 | 32 | 0.5625 | 18.000 |
| musique | GA+evidence | joint-cross-group | F1 | 32 | 32 | 0.6590 | 21.089 |
| musique | GA+evidence | joint-cross-group-both-hops-correct | EM | 16 | conditional | 0.7500 | 12.000 |
| musique | GA+evidence | joint-cross-group-both-hops-correct | F1 | 16 | conditional | 0.7917 | 12.667 |
| musique | GA-A | hop1 | EM | 64 | 64 | 0.2969 | 19.000 |
| musique | GA-A | hop1 | F1 | 64 | 64 | 0.3575 | 22.882 |
| musique | GA-A | hop1-cross-group | EM | 32 | 32 | 0.2188 | 7.000 |
| musique | GA-A | hop1-cross-group | F1 | 32 | 32 | 0.2651 | 8.482 |
| musique | GA-A | hop2 | EM | 64 | 64 | 0.3281 | 21.000 |
| musique | GA-A | hop2 | F1 | 64 | 64 | 0.4407 | 28.207 |
| musique | GA-A | hop2-cross-group | EM | 32 | 32 | 0.3125 | 10.000 |
| musique | GA-A | hop2-cross-group | F1 | 32 | 32 | 0.4411 | 14.117 |
| musique | GA-A | joint | EM | 64 | 64 | 0.1094 | 7.000 |
| musique | GA-A | joint | F1 | 64 | 64 | 0.1896 | 12.133 |
| musique | GA-A | joint-both-hops-correct | EM | 9 | conditional | 0.3333 | 3.000 |
| musique | GA-A | joint-both-hops-correct | F1 | 9 | conditional | 0.3889 | 3.500 |
| musique | GA-A | joint-cross-group | EM | 32 | 32 | 0.1250 | 4.000 |
| musique | GA-A | joint-cross-group | F1 | 32 | 32 | 0.2417 | 7.733 |
| musique | GA-A | joint-cross-group-both-hops-correct | EM | 3 | conditional | 0.3333 | 1.000 |
| musique | GA-A | joint-cross-group-both-hops-correct | F1 | 3 | conditional | 0.3333 | 1.000 |
| musique | GA-B | hop1 | EM | 64 | 64 | 0.3594 | 23.000 |
| musique | GA-B | hop1 | F1 | 64 | 64 | 0.3750 | 24.000 |
| musique | GA-B | hop1-cross-group | EM | 32 | 32 | 0.3125 | 10.000 |
| musique | GA-B | hop1-cross-group | F1 | 32 | 32 | 0.3125 | 10.000 |
| musique | GA-B | hop2 | EM | 64 | 64 | 0.2500 | 16.000 |
| musique | GA-B | hop2 | F1 | 64 | 64 | 0.3546 | 22.695 |
| musique | GA-B | hop2-cross-group | EM | 32 | 32 | 0.2500 | 8.000 |
| musique | GA-B | hop2-cross-group | F1 | 32 | 32 | 0.3536 | 11.314 |
| musique | GA-B | joint | EM | 64 | 64 | 0.1250 | 8.000 |
| musique | GA-B | joint | F1 | 64 | 64 | 0.2141 | 13.703 |
| musique | GA-B | joint-both-hops-correct | EM | 8 | conditional | 0.5000 | 4.000 |
| musique | GA-B | joint-both-hops-correct | F1 | 8 | conditional | 0.6250 | 5.000 |
| musique | GA-B | joint-cross-group | EM | 32 | 32 | 0.0938 | 3.000 |
| musique | GA-B | joint-cross-group | F1 | 32 | 32 | 0.1776 | 5.684 |
| musique | GA-B | joint-cross-group-both-hops-correct | EM | 3 | conditional | 0.6667 | 2.000 |
| musique | GA-B | joint-cross-group-both-hops-correct | F1 | 3 | conditional | 0.6667 | 2.000 |
| musique | GA-TIES | hop1 | EM | 64 | 64 | 0.4062 | 26.000 |
| musique | GA-TIES | hop1 | F1 | 64 | 64 | 0.4486 | 28.711 |
| musique | GA-TIES | hop1-cross-group | EM | 32 | 32 | 0.3750 | 12.000 |
| musique | GA-TIES | hop1-cross-group | F1 | 32 | 32 | 0.4035 | 12.911 |
| musique | GA-TIES | hop2 | EM | 64 | 64 | 0.2969 | 19.000 |
| musique | GA-TIES | hop2 | F1 | 64 | 64 | 0.4421 | 28.294 |
| musique | GA-TIES | hop2-cross-group | EM | 32 | 32 | 0.2812 | 9.000 |
| musique | GA-TIES | hop2-cross-group | F1 | 32 | 32 | 0.4261 | 13.634 |
| musique | GA-TIES | joint | EM | 64 | 64 | 0.1094 | 7.000 |
| musique | GA-TIES | joint | F1 | 64 | 64 | 0.1809 | 11.576 |
| musique | GA-TIES | joint-both-hops-correct | EM | 9 | conditional | 0.2222 | 2.000 |
| musique | GA-TIES | joint-both-hops-correct | F1 | 9 | conditional | 0.2778 | 2.500 |
| musique | GA-TIES | joint-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | GA-TIES | joint-cross-group | F1 | 32 | 32 | 0.1810 | 5.790 |
| musique | GA-TIES | joint-cross-group-both-hops-correct | EM | 4 | conditional | 0.2500 | 1.000 |
| musique | GA-TIES | joint-cross-group-both-hops-correct | F1 | 4 | conditional | 0.2500 | 1.000 |
| musique | GA-TIES+evidence | hop1 | EM | 64 | 64 | 0.8438 | 54.000 |
| musique | GA-TIES+evidence | hop1 | F1 | 64 | 64 | 0.8828 | 56.500 |
| musique | GA-TIES+evidence | hop1-cross-group | EM | 32 | 32 | 0.7500 | 24.000 |
| musique | GA-TIES+evidence | hop1-cross-group | F1 | 32 | 32 | 0.7781 | 24.900 |
| musique | GA-TIES+evidence | hop2 | EM | 64 | 64 | 0.6719 | 43.000 |
| musique | GA-TIES+evidence | hop2 | F1 | 64 | 64 | 0.7557 | 48.362 |
| musique | GA-TIES+evidence | hop2-cross-group | EM | 32 | 32 | 0.7188 | 23.000 |
| musique | GA-TIES+evidence | hop2-cross-group | F1 | 32 | 32 | 0.8052 | 25.766 |
| musique | GA-TIES+evidence | joint | EM | 64 | 64 | 0.5781 | 37.000 |
| musique | GA-TIES+evidence | joint | F1 | 64 | 64 | 0.6563 | 42.006 |
| musique | GA-TIES+evidence | joint-both-hops-correct | EM | 36 | conditional | 0.8056 | 29.000 |
| musique | GA-TIES+evidence | joint-both-hops-correct | F1 | 36 | conditional | 0.8241 | 29.667 |
| musique | GA-TIES+evidence | joint-cross-group | EM | 32 | 32 | 0.5938 | 19.000 |
| musique | GA-TIES+evidence | joint-cross-group | F1 | 32 | 32 | 0.7048 | 22.554 |
| musique | GA-TIES+evidence | joint-cross-group-both-hops-correct | EM | 17 | conditional | 0.7647 | 13.000 |
| musique | GA-TIES+evidence | joint-cross-group-both-hops-correct | F1 | 17 | conditional | 0.8039 | 13.667 |
| musique | GA-mean | hop1 | EM | 64 | 64 | 0.3750 | 24.000 |
| musique | GA-mean | hop1 | F1 | 64 | 64 | 0.4198 | 26.867 |
| musique | GA-mean | hop1-cross-group | EM | 32 | 32 | 0.3125 | 10.000 |
| musique | GA-mean | hop1-cross-group | F1 | 32 | 32 | 0.3583 | 11.467 |
| musique | GA-mean | hop2 | EM | 64 | 64 | 0.2969 | 19.000 |
| musique | GA-mean | hop2 | F1 | 64 | 64 | 0.4525 | 28.963 |
| musique | GA-mean | hop2-cross-group | EM | 32 | 32 | 0.2812 | 9.000 |
| musique | GA-mean | hop2-cross-group | F1 | 32 | 32 | 0.4427 | 14.168 |
| musique | GA-mean | joint | EM | 64 | 64 | 0.1250 | 8.000 |
| musique | GA-mean | joint | F1 | 64 | 64 | 0.1948 | 12.467 |
| musique | GA-mean | joint-both-hops-correct | EM | 8 | conditional | 0.3750 | 3.000 |
| musique | GA-mean | joint-both-hops-correct | F1 | 8 | conditional | 0.4375 | 3.500 |
| musique | GA-mean | joint-cross-group | EM | 32 | 32 | 0.0938 | 3.000 |
| musique | GA-mean | joint-cross-group | F1 | 32 | 32 | 0.2052 | 6.567 |
| musique | GA-mean | joint-cross-group-both-hops-correct | EM | 3 | conditional | 0.3333 | 1.000 |
| musique | GA-mean | joint-cross-group-both-hops-correct | F1 | 3 | conditional | 0.3333 | 1.000 |
| musique | GA-mean+evidence | hop1 | EM | 64 | 64 | 0.8281 | 53.000 |
| musique | GA-mean+evidence | hop1 | F1 | 64 | 64 | 0.8672 | 55.500 |
| musique | GA-mean+evidence | hop1-cross-group | EM | 32 | 32 | 0.7188 | 23.000 |
| musique | GA-mean+evidence | hop1-cross-group | F1 | 32 | 32 | 0.7469 | 23.900 |
| musique | GA-mean+evidence | hop2 | EM | 64 | 64 | 0.6719 | 43.000 |
| musique | GA-mean+evidence | hop2 | F1 | 64 | 64 | 0.7574 | 48.477 |
| musique | GA-mean+evidence | hop2-cross-group | EM | 32 | 32 | 0.7188 | 23.000 |
| musique | GA-mean+evidence | hop2-cross-group | F1 | 32 | 32 | 0.8088 | 25.881 |
| musique | GA-mean+evidence | joint | EM | 64 | 64 | 0.5938 | 38.000 |
| musique | GA-mean+evidence | joint | F1 | 64 | 64 | 0.6854 | 43.863 |
| musique | GA-mean+evidence | joint-both-hops-correct | EM | 35 | conditional | 0.8000 | 28.000 |
| musique | GA-mean+evidence | joint-both-hops-correct | F1 | 35 | conditional | 0.8190 | 28.667 |
| musique | GA-mean+evidence | joint-cross-group | EM | 32 | 32 | 0.6250 | 20.000 |
| musique | GA-mean+evidence | joint-cross-group | F1 | 32 | 32 | 0.7360 | 23.554 |
| musique | GA-mean+evidence | joint-cross-group-both-hops-correct | EM | 16 | conditional | 0.7500 | 12.000 |
| musique | GA-mean+evidence | joint-cross-group-both-hops-correct | F1 | 16 | conditional | 0.7917 | 12.667 |
| musique | GA-sequential | hop1 | EM | 64 | 64 | 0.3438 | 22.000 |
| musique | GA-sequential | hop1 | F1 | 64 | 64 | 0.3833 | 24.533 |
| musique | GA-sequential | hop1-cross-group | EM | 32 | 32 | 0.2812 | 9.000 |
| musique | GA-sequential | hop1-cross-group | F1 | 32 | 32 | 0.3354 | 10.733 |
| musique | GA-sequential | hop2 | EM | 64 | 64 | 0.2969 | 19.000 |
| musique | GA-sequential | hop2 | F1 | 64 | 64 | 0.4436 | 28.390 |
| musique | GA-sequential | hop2-cross-group | EM | 32 | 32 | 0.2812 | 9.000 |
| musique | GA-sequential | hop2-cross-group | F1 | 32 | 32 | 0.4375 | 13.999 |
| musique | GA-sequential | joint | EM | 64 | 64 | 0.0938 | 6.000 |
| musique | GA-sequential | joint | F1 | 64 | 64 | 0.2033 | 13.012 |
| musique | GA-sequential | joint-both-hops-correct | EM | 7 | conditional | 0.4286 | 3.000 |
| musique | GA-sequential | joint-both-hops-correct | F1 | 7 | conditional | 0.5000 | 3.500 |
| musique | GA-sequential | joint-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | GA-sequential | joint-cross-group | F1 | 32 | 32 | 0.1500 | 4.802 |
| musique | GA-sequential | joint-cross-group-both-hops-correct | EM | 2 | conditional | 0.5000 | 1.000 |
| musique | GA-sequential | joint-cross-group-both-hops-correct | F1 | 2 | conditional | 0.5000 | 1.000 |
| musique | GA-sum | hop1 | EM | 64 | 64 | 0.0625 | 4.000 |
| musique | GA-sum | hop1 | F1 | 64 | 64 | 0.1000 | 6.400 |
| musique | GA-sum | hop1-cross-group | EM | 32 | 32 | 0.0938 | 3.000 |
| musique | GA-sum | hop1-cross-group | F1 | 32 | 32 | 0.1146 | 3.667 |
| musique | GA-sum | hop2 | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | GA-sum | hop2 | F1 | 64 | 64 | 0.0552 | 3.533 |
| musique | GA-sum | hop2-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | GA-sum | hop2-cross-group | F1 | 32 | 32 | 0.0646 | 2.067 |
| musique | GA-sum | joint | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | GA-sum | joint | F1 | 64 | 64 | 0.0503 | 3.222 |
| musique | GA-sum | joint-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | GA-sum | joint-cross-group | F1 | 32 | 32 | 0.0486 | 1.556 |
| musique | GA-sum+evidence | hop1 | EM | 64 | 64 | 0.0312 | 2.000 |
| musique | GA-sum+evidence | hop1 | F1 | 64 | 64 | 0.0375 | 2.400 |
| musique | GA-sum+evidence | hop1-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | GA-sum+evidence | hop1-cross-group | F1 | 32 | 32 | 0.0312 | 1.000 |
| musique | GA-sum+evidence | hop2 | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | GA-sum+evidence | hop2 | F1 | 64 | 64 | 0.0000 | 0.000 |
| musique | GA-sum+evidence | hop2-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | GA-sum+evidence | hop2-cross-group | F1 | 32 | 32 | 0.0000 | 0.000 |
| musique | GA-sum+evidence | joint | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | GA-sum+evidence | joint | F1 | 64 | 64 | 0.0156 | 1.000 |
| musique | GA-sum+evidence | joint-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | GA-sum+evidence | joint-cross-group | F1 | 32 | 32 | 0.0312 | 1.000 |
| musique | ICL | hop1 | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | ICL | hop1 | F1 | 64 | 64 | 0.1704 | 10.908 |
| musique | ICL | hop1-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | ICL | hop1-cross-group | F1 | 32 | 32 | 0.1677 | 5.365 |
| musique | ICL | hop2 | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | ICL | hop2 | F1 | 64 | 64 | 0.1845 | 11.808 |
| musique | ICL | hop2-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | ICL | hop2-cross-group | F1 | 32 | 32 | 0.1902 | 6.086 |
| musique | ICL | joint | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | ICL | joint | F1 | 64 | 64 | 0.1409 | 9.020 |
| musique | ICL | joint-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | ICL | joint-cross-group | F1 | 32 | 32 | 0.1582 | 5.063 |
| musique | LIFT | hop1 | EM | 64 | 64 | 0.4375 | 28.000 |
| musique | LIFT | hop1 | F1 | 64 | 64 | 0.5665 | 36.259 |
| musique | LIFT | hop1-cross-group | EM | 32 | 32 | 0.4375 | 14.000 |
| musique | LIFT | hop1-cross-group | F1 | 32 | 32 | 0.5299 | 16.957 |
| musique | LIFT | hop2 | EM | 64 | 64 | 0.4531 | 29.000 |
| musique | LIFT | hop2 | F1 | 64 | 64 | 0.5959 | 38.140 |
| musique | LIFT | hop2-cross-group | EM | 32 | 32 | 0.4375 | 14.000 |
| musique | LIFT | hop2-cross-group | F1 | 32 | 32 | 0.5953 | 19.049 |
| musique | LIFT | joint | EM | 64 | 64 | 0.1562 | 10.000 |
| musique | LIFT | joint | F1 | 64 | 64 | 0.2980 | 19.074 |
| musique | LIFT | joint-both-hops-correct | EM | 13 | conditional | 0.3077 | 4.000 |
| musique | LIFT | joint-both-hops-correct | F1 | 13 | conditional | 0.4103 | 5.333 |
| musique | LIFT | joint-cross-group | EM | 32 | 32 | 0.1562 | 5.000 |
| musique | LIFT | joint-cross-group | F1 | 32 | 32 | 0.3082 | 9.861 |
| musique | LIFT | joint-cross-group-both-hops-correct | EM | 7 | conditional | 0.2857 | 2.000 |
| musique | LIFT | joint-cross-group-both-hops-correct | F1 | 7 | conditional | 0.2857 | 2.000 |
| musique | LIFT+evidence | hop1 | EM | 64 | 64 | 0.7344 | 47.000 |
| musique | LIFT+evidence | hop1 | F1 | 64 | 64 | 0.8382 | 53.648 |
| musique | LIFT+evidence | hop1-cross-group | EM | 32 | 32 | 0.6562 | 21.000 |
| musique | LIFT+evidence | hop1-cross-group | F1 | 32 | 32 | 0.7693 | 24.619 |
| musique | LIFT+evidence | hop2 | EM | 64 | 64 | 0.5781 | 37.000 |
| musique | LIFT+evidence | hop2 | F1 | 64 | 64 | 0.7697 | 49.258 |
| musique | LIFT+evidence | hop2-cross-group | EM | 32 | 32 | 0.5938 | 19.000 |
| musique | LIFT+evidence | hop2-cross-group | F1 | 32 | 32 | 0.8050 | 25.760 |
| musique | LIFT+evidence | joint | EM | 64 | 64 | 0.4375 | 28.000 |
| musique | LIFT+evidence | joint | F1 | 64 | 64 | 0.5728 | 36.658 |
| musique | LIFT+evidence | joint-both-hops-correct | EM | 29 | conditional | 0.7241 | 21.000 |
| musique | LIFT+evidence | joint-both-hops-correct | F1 | 29 | conditional | 0.7356 | 21.333 |
| musique | LIFT+evidence | joint-cross-group | EM | 32 | 32 | 0.4062 | 13.000 |
| musique | LIFT+evidence | joint-cross-group | F1 | 32 | 32 | 0.5893 | 18.858 |
| musique | LIFT+evidence | joint-cross-group-both-hops-correct | EM | 13 | conditional | 0.6923 | 9.000 |
| musique | LIFT+evidence | joint-cross-group-both-hops-correct | F1 | 13 | conditional | 0.7179 | 9.333 |
| musique | LIFT-A | hop1 | EM | 64 | 64 | 0.3594 | 23.000 |
| musique | LIFT-A | hop1 | F1 | 64 | 64 | 0.4484 | 28.695 |
| musique | LIFT-A | hop1-cross-group | EM | 32 | 32 | 0.3125 | 10.000 |
| musique | LIFT-A | hop1-cross-group | F1 | 32 | 32 | 0.3762 | 12.038 |
| musique | LIFT-A | hop2 | EM | 64 | 64 | 0.3125 | 20.000 |
| musique | LIFT-A | hop2 | F1 | 64 | 64 | 0.4566 | 29.221 |
| musique | LIFT-A | hop2-cross-group | EM | 32 | 32 | 0.3125 | 10.000 |
| musique | LIFT-A | hop2-cross-group | F1 | 32 | 32 | 0.4648 | 14.875 |
| musique | LIFT-A | joint | EM | 64 | 64 | 0.0625 | 4.000 |
| musique | LIFT-A | joint | F1 | 64 | 64 | 0.1914 | 12.251 |
| musique | LIFT-A | joint-both-hops-correct | EM | 8 | conditional | 0.3750 | 3.000 |
| musique | LIFT-A | joint-both-hops-correct | F1 | 8 | conditional | 0.4167 | 3.333 |
| musique | LIFT-A | joint-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | LIFT-A | joint-cross-group | F1 | 32 | 32 | 0.2027 | 6.487 |
| musique | LIFT-A | joint-cross-group-both-hops-correct | EM | 3 | conditional | 0.3333 | 1.000 |
| musique | LIFT-A | joint-cross-group-both-hops-correct | F1 | 3 | conditional | 0.3333 | 1.000 |
| musique | LIFT-B | hop1 | EM | 64 | 64 | 0.3281 | 21.000 |
| musique | LIFT-B | hop1 | F1 | 64 | 64 | 0.4780 | 30.594 |
| musique | LIFT-B | hop1-cross-group | EM | 32 | 32 | 0.2812 | 9.000 |
| musique | LIFT-B | hop1-cross-group | F1 | 32 | 32 | 0.4425 | 14.162 |
| musique | LIFT-B | hop2 | EM | 64 | 64 | 0.2344 | 15.000 |
| musique | LIFT-B | hop2 | F1 | 64 | 64 | 0.4157 | 26.605 |
| musique | LIFT-B | hop2-cross-group | EM | 32 | 32 | 0.1562 | 5.000 |
| musique | LIFT-B | hop2-cross-group | F1 | 32 | 32 | 0.3263 | 10.443 |
| musique | LIFT-B | joint | EM | 64 | 64 | 0.1094 | 7.000 |
| musique | LIFT-B | joint | F1 | 64 | 64 | 0.2447 | 15.659 |
| musique | LIFT-B | joint-both-hops-correct | EM | 5 | conditional | 0.4000 | 2.000 |
| musique | LIFT-B | joint-both-hops-correct | F1 | 5 | conditional | 0.6000 | 3.000 |
| musique | LIFT-B | joint-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | LIFT-B | joint-cross-group | F1 | 32 | 32 | 0.2186 | 6.994 |
| musique | LIFT-TIES | hop1 | EM | 64 | 64 | 0.5312 | 34.000 |
| musique | LIFT-TIES | hop1 | F1 | 64 | 64 | 0.6167 | 39.471 |
| musique | LIFT-TIES | hop1-cross-group | EM | 32 | 32 | 0.4688 | 15.000 |
| musique | LIFT-TIES | hop1-cross-group | F1 | 32 | 32 | 0.5760 | 18.433 |
| musique | LIFT-TIES | hop2 | EM | 64 | 64 | 0.4062 | 26.000 |
| musique | LIFT-TIES | hop2 | F1 | 64 | 64 | 0.5500 | 35.202 |
| musique | LIFT-TIES | hop2-cross-group | EM | 32 | 32 | 0.2812 | 9.000 |
| musique | LIFT-TIES | hop2-cross-group | F1 | 32 | 32 | 0.4647 | 14.869 |
| musique | LIFT-TIES | joint | EM | 64 | 64 | 0.1250 | 8.000 |
| musique | LIFT-TIES | joint | F1 | 64 | 64 | 0.3030 | 19.392 |
| musique | LIFT-TIES | joint-both-hops-correct | EM | 18 | conditional | 0.2222 | 4.000 |
| musique | LIFT-TIES | joint-both-hops-correct | F1 | 18 | conditional | 0.3635 | 6.542 |
| musique | LIFT-TIES | joint-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | LIFT-TIES | joint-cross-group | F1 | 32 | 32 | 0.2803 | 8.969 |
| musique | LIFT-TIES | joint-cross-group-both-hops-correct | EM | 7 | conditional | 0.0000 | 0.000 |
| musique | LIFT-TIES | joint-cross-group-both-hops-correct | F1 | 7 | conditional | 0.1775 | 1.242 |
| musique | LIFT-TIES+evidence | hop1 | EM | 64 | 64 | 0.7500 | 48.000 |
| musique | LIFT-TIES+evidence | hop1 | F1 | 64 | 64 | 0.8340 | 53.376 |
| musique | LIFT-TIES+evidence | hop1-cross-group | EM | 32 | 32 | 0.6562 | 21.000 |
| musique | LIFT-TIES+evidence | hop1-cross-group | F1 | 32 | 32 | 0.7606 | 24.338 |
| musique | LIFT-TIES+evidence | hop2 | EM | 64 | 64 | 0.5938 | 38.000 |
| musique | LIFT-TIES+evidence | hop2 | F1 | 64 | 64 | 0.7384 | 47.258 |
| musique | LIFT-TIES+evidence | hop2-cross-group | EM | 32 | 32 | 0.5938 | 19.000 |
| musique | LIFT-TIES+evidence | hop2-cross-group | F1 | 32 | 32 | 0.7737 | 24.759 |
| musique | LIFT-TIES+evidence | joint | EM | 64 | 64 | 0.5312 | 34.000 |
| musique | LIFT-TIES+evidence | joint | F1 | 64 | 64 | 0.6873 | 43.987 |
| musique | LIFT-TIES+evidence | joint-both-hops-correct | EM | 32 | conditional | 0.7812 | 25.000 |
| musique | LIFT-TIES+evidence | joint-both-hops-correct | F1 | 32 | conditional | 0.8407 | 26.903 |
| musique | LIFT-TIES+evidence | joint-cross-group | EM | 32 | 32 | 0.4688 | 15.000 |
| musique | LIFT-TIES+evidence | joint-cross-group | F1 | 32 | 32 | 0.6703 | 21.451 |
| musique | LIFT-TIES+evidence | joint-cross-group-both-hops-correct | EM | 14 | conditional | 0.6429 | 9.000 |
| musique | LIFT-TIES+evidence | joint-cross-group-both-hops-correct | F1 | 14 | conditional | 0.7216 | 10.103 |
| musique | LIFT-mean | hop1 | EM | 64 | 64 | 0.4844 | 31.000 |
| musique | LIFT-mean | hop1 | F1 | 64 | 64 | 0.5812 | 37.195 |
| musique | LIFT-mean | hop1-cross-group | EM | 32 | 32 | 0.4375 | 14.000 |
| musique | LIFT-mean | hop1-cross-group | F1 | 32 | 32 | 0.5537 | 17.719 |
| musique | LIFT-mean | hop2 | EM | 64 | 64 | 0.4219 | 27.000 |
| musique | LIFT-mean | hop2 | F1 | 64 | 64 | 0.5843 | 37.394 |
| musique | LIFT-mean | hop2-cross-group | EM | 32 | 32 | 0.3438 | 11.000 |
| musique | LIFT-mean | hop2-cross-group | F1 | 32 | 32 | 0.5353 | 17.129 |
| musique | LIFT-mean | joint | EM | 64 | 64 | 0.1406 | 9.000 |
| musique | LIFT-mean | joint | F1 | 64 | 64 | 0.3219 | 20.603 |
| musique | LIFT-mean | joint-both-hops-correct | EM | 15 | conditional | 0.2667 | 4.000 |
| musique | LIFT-mean | joint-both-hops-correct | F1 | 15 | conditional | 0.4473 | 6.709 |
| musique | LIFT-mean | joint-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | LIFT-mean | joint-cross-group | F1 | 32 | 32 | 0.2786 | 8.916 |
| musique | LIFT-mean | joint-cross-group-both-hops-correct | EM | 6 | conditional | 0.0000 | 0.000 |
| musique | LIFT-mean | joint-cross-group-both-hops-correct | F1 | 6 | conditional | 0.1515 | 0.909 |
| musique | LIFT-mean+evidence | hop1 | EM | 64 | 64 | 0.7344 | 47.000 |
| musique | LIFT-mean+evidence | hop1 | F1 | 64 | 64 | 0.8396 | 53.733 |
| musique | LIFT-mean+evidence | hop1-cross-group | EM | 32 | 32 | 0.6562 | 21.000 |
| musique | LIFT-mean+evidence | hop1-cross-group | F1 | 32 | 32 | 0.7762 | 24.838 |
| musique | LIFT-mean+evidence | hop2 | EM | 64 | 64 | 0.5938 | 38.000 |
| musique | LIFT-mean+evidence | hop2 | F1 | 64 | 64 | 0.7387 | 47.277 |
| musique | LIFT-mean+evidence | hop2-cross-group | EM | 32 | 32 | 0.5938 | 19.000 |
| musique | LIFT-mean+evidence | hop2-cross-group | F1 | 32 | 32 | 0.7734 | 24.750 |
| musique | LIFT-mean+evidence | joint | EM | 64 | 64 | 0.5312 | 34.000 |
| musique | LIFT-mean+evidence | joint | F1 | 64 | 64 | 0.6985 | 44.704 |
| musique | LIFT-mean+evidence | joint-both-hops-correct | EM | 31 | conditional | 0.8387 | 26.000 |
| musique | LIFT-mean+evidence | joint-both-hops-correct | F1 | 31 | conditional | 0.8764 | 27.169 |
| musique | LIFT-mean+evidence | joint-cross-group | EM | 32 | 32 | 0.4688 | 15.000 |
| musique | LIFT-mean+evidence | joint-cross-group | F1 | 32 | 32 | 0.6802 | 21.768 |
| musique | LIFT-mean+evidence | joint-cross-group-both-hops-correct | EM | 14 | conditional | 0.7143 | 10.000 |
| musique | LIFT-mean+evidence | joint-cross-group-both-hops-correct | F1 | 14 | conditional | 0.7978 | 11.169 |
| musique | LIFT-sequential | hop1 | EM | 64 | 64 | 0.4375 | 28.000 |
| musique | LIFT-sequential | hop1 | F1 | 64 | 64 | 0.5634 | 36.055 |
| musique | LIFT-sequential | hop1-cross-group | EM | 32 | 32 | 0.3125 | 10.000 |
| musique | LIFT-sequential | hop1-cross-group | F1 | 32 | 32 | 0.5229 | 16.733 |
| musique | LIFT-sequential | hop2 | EM | 64 | 64 | 0.3750 | 24.000 |
| musique | LIFT-sequential | hop2 | F1 | 64 | 64 | 0.5556 | 35.558 |
| musique | LIFT-sequential | hop2-cross-group | EM | 32 | 32 | 0.3438 | 11.000 |
| musique | LIFT-sequential | hop2-cross-group | F1 | 32 | 32 | 0.5433 | 17.384 |
| musique | LIFT-sequential | joint | EM | 64 | 64 | 0.1719 | 11.000 |
| musique | LIFT-sequential | joint | F1 | 64 | 64 | 0.2908 | 18.610 |
| musique | LIFT-sequential | joint-both-hops-correct | EM | 8 | conditional | 0.1250 | 1.000 |
| musique | LIFT-sequential | joint-both-hops-correct | F1 | 8 | conditional | 0.1875 | 1.500 |
| musique | LIFT-sequential | joint-cross-group | EM | 32 | 32 | 0.1250 | 4.000 |
| musique | LIFT-sequential | joint-cross-group | F1 | 32 | 32 | 0.2631 | 8.419 |
| musique | LIFT-sequential | joint-cross-group-both-hops-correct | EM | 3 | conditional | 0.0000 | 0.000 |
| musique | LIFT-sequential | joint-cross-group-both-hops-correct | F1 | 3 | conditional | 0.0000 | 0.000 |
| musique | LIFT-sum | hop1 | EM | 64 | 64 | 0.4844 | 31.000 |
| musique | LIFT-sum | hop1 | F1 | 64 | 64 | 0.5443 | 34.833 |
| musique | LIFT-sum | hop1-cross-group | EM | 32 | 32 | 0.4375 | 14.000 |
| musique | LIFT-sum | hop1-cross-group | F1 | 32 | 32 | 0.5198 | 16.633 |
| musique | LIFT-sum | hop2 | EM | 64 | 64 | 0.3750 | 24.000 |
| musique | LIFT-sum | hop2 | F1 | 64 | 64 | 0.5215 | 33.378 |
| musique | LIFT-sum | hop2-cross-group | EM | 32 | 32 | 0.3438 | 11.000 |
| musique | LIFT-sum | hop2-cross-group | F1 | 32 | 32 | 0.5111 | 16.354 |
| musique | LIFT-sum | joint | EM | 64 | 64 | 0.1250 | 8.000 |
| musique | LIFT-sum | joint | F1 | 64 | 64 | 0.2744 | 17.561 |
| musique | LIFT-sum | joint-both-hops-correct | EM | 14 | conditional | 0.2857 | 4.000 |
| musique | LIFT-sum | joint-both-hops-correct | F1 | 14 | conditional | 0.4792 | 6.709 |
| musique | LIFT-sum | joint-cross-group | EM | 32 | 32 | 0.0938 | 3.000 |
| musique | LIFT-sum | joint-cross-group | F1 | 32 | 32 | 0.2582 | 8.261 |
| musique | LIFT-sum | joint-cross-group-both-hops-correct | EM | 6 | conditional | 0.1667 | 1.000 |
| musique | LIFT-sum | joint-cross-group-both-hops-correct | F1 | 6 | conditional | 0.3182 | 1.909 |
| musique | LIFT-sum+evidence | hop1 | EM | 64 | 64 | 0.7656 | 49.000 |
| musique | LIFT-sum+evidence | hop1 | F1 | 64 | 64 | 0.8418 | 53.876 |
| musique | LIFT-sum+evidence | hop1-cross-group | EM | 32 | 32 | 0.7500 | 24.000 |
| musique | LIFT-sum+evidence | hop1-cross-group | F1 | 32 | 32 | 0.8137 | 26.038 |
| musique | LIFT-sum+evidence | hop2 | EM | 64 | 64 | 0.5469 | 35.000 |
| musique | LIFT-sum+evidence | hop2 | F1 | 64 | 64 | 0.7128 | 45.619 |
| musique | LIFT-sum+evidence | hop2-cross-group | EM | 32 | 32 | 0.5000 | 16.000 |
| musique | LIFT-sum+evidence | hop2-cross-group | F1 | 32 | 32 | 0.7036 | 22.515 |
| musique | LIFT-sum+evidence | joint | EM | 64 | 64 | 0.4375 | 28.000 |
| musique | LIFT-sum+evidence | joint | F1 | 64 | 64 | 0.5932 | 37.967 |
| musique | LIFT-sum+evidence | joint-both-hops-correct | EM | 29 | conditional | 0.8276 | 24.000 |
| musique | LIFT-sum+evidence | joint-both-hops-correct | F1 | 29 | conditional | 0.8667 | 25.133 |
| musique | LIFT-sum+evidence | joint-cross-group | EM | 32 | 32 | 0.3438 | 11.000 |
| musique | LIFT-sum+evidence | joint-cross-group | F1 | 32 | 32 | 0.5677 | 18.167 |
| musique | LIFT-sum+evidence | joint-cross-group-both-hops-correct | EM | 13 | conditional | 0.7692 | 10.000 |
| musique | LIFT-sum+evidence | joint-cross-group-both-hops-correct | F1 | 13 | conditional | 0.7949 | 10.333 |
| musique | PD | hop1 | EM | 64 | 64 | 0.0312 | 2.000 |
| musique | PD | hop1 | F1 | 64 | 64 | 0.1880 | 12.032 |
| musique | PD | hop1-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD | hop1-cross-group | F1 | 32 | 32 | 0.1485 | 4.752 |
| musique | PD | hop2 | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD | hop2 | F1 | 64 | 64 | 0.2190 | 14.014 |
| musique | PD | hop2-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD | hop2-cross-group | F1 | 32 | 32 | 0.2212 | 7.080 |
| musique | PD | joint | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD | joint | F1 | 64 | 64 | 0.1603 | 10.260 |
| musique | PD | joint-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD | joint-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD | joint-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD | joint-cross-group | F1 | 32 | 32 | 0.1574 | 5.036 |
| musique | PD | joint-cross-group-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD+evidence | hop1 | EM | 64 | 64 | 0.1094 | 7.000 |
| musique | PD+evidence | hop1 | F1 | 64 | 64 | 0.3474 | 22.231 |
| musique | PD+evidence | hop1-cross-group | EM | 32 | 32 | 0.1250 | 4.000 |
| musique | PD+evidence | hop1-cross-group | F1 | 32 | 32 | 0.3281 | 10.499 |
| musique | PD+evidence | hop2 | EM | 64 | 64 | 0.0469 | 3.000 |
| musique | PD+evidence | hop2 | F1 | 64 | 64 | 0.2809 | 17.981 |
| musique | PD+evidence | hop2-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | PD+evidence | hop2-cross-group | F1 | 32 | 32 | 0.3077 | 9.845 |
| musique | PD+evidence | joint | EM | 64 | 64 | 0.0469 | 3.000 |
| musique | PD+evidence | joint | F1 | 64 | 64 | 0.2796 | 17.894 |
| musique | PD+evidence | joint-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD+evidence | joint-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD+evidence | joint-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | PD+evidence | joint-cross-group | F1 | 32 | 32 | 0.2954 | 9.451 |
| musique | PD+evidence | joint-cross-group-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD+evidence | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-A | hop1 | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD-A | hop1 | F1 | 64 | 64 | 0.1430 | 9.153 |
| musique | PD-A | hop1-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-A | hop1-cross-group | F1 | 32 | 32 | 0.1195 | 3.825 |
| musique | PD-A | hop2 | EM | 64 | 64 | 0.0312 | 2.000 |
| musique | PD-A | hop2 | F1 | 64 | 64 | 0.2155 | 13.794 |
| musique | PD-A | hop2-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | PD-A | hop2-cross-group | F1 | 32 | 32 | 0.1718 | 5.499 |
| musique | PD-A | joint | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | PD-A | joint | F1 | 64 | 64 | 0.1217 | 7.790 |
| musique | PD-A | joint-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | PD-A | joint-cross-group | F1 | 32 | 32 | 0.1098 | 3.513 |
| musique | PD-B | hop1 | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | PD-B | hop1 | F1 | 64 | 64 | 0.1673 | 10.708 |
| musique | PD-B | hop1-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | PD-B | hop1-cross-group | F1 | 32 | 32 | 0.1284 | 4.107 |
| musique | PD-B | hop2 | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD-B | hop2 | F1 | 64 | 64 | 0.1689 | 10.813 |
| musique | PD-B | hop2-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-B | hop2-cross-group | F1 | 32 | 32 | 0.1454 | 4.652 |
| musique | PD-B | joint | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | PD-B | joint | F1 | 64 | 64 | 0.1074 | 6.874 |
| musique | PD-B | joint-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | PD-B | joint-cross-group | F1 | 32 | 32 | 0.1045 | 3.345 |
| musique | PD-TIES | hop1 | EM | 64 | 64 | 0.0469 | 3.000 |
| musique | PD-TIES | hop1 | F1 | 64 | 64 | 0.2095 | 13.406 |
| musique | PD-TIES | hop1-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-TIES | hop1-cross-group | F1 | 32 | 32 | 0.1705 | 5.454 |
| musique | PD-TIES | hop2 | EM | 64 | 64 | 0.0469 | 3.000 |
| musique | PD-TIES | hop2 | F1 | 64 | 64 | 0.2413 | 15.444 |
| musique | PD-TIES | hop2-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-TIES | hop2-cross-group | F1 | 32 | 32 | 0.2290 | 7.328 |
| musique | PD-TIES | joint | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD-TIES | joint | F1 | 64 | 64 | 0.1344 | 8.599 |
| musique | PD-TIES | joint-both-hops-correct | EM | 1 | conditional | 0.0000 | 0.000 |
| musique | PD-TIES | joint-both-hops-correct | F1 | 1 | conditional | 0.2857 | 0.286 |
| musique | PD-TIES | joint-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-TIES | joint-cross-group | F1 | 32 | 32 | 0.1223 | 3.913 |
| musique | PD-TIES | joint-cross-group-both-hops-correct | EM | 1 | conditional | 0.0000 | 0.000 |
| musique | PD-TIES | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 0.2857 | 0.286 |
| musique | PD-TIES+evidence | hop1 | EM | 64 | 64 | 0.0781 | 5.000 |
| musique | PD-TIES+evidence | hop1 | F1 | 64 | 64 | 0.3312 | 21.195 |
| musique | PD-TIES+evidence | hop1-cross-group | EM | 32 | 32 | 0.1250 | 4.000 |
| musique | PD-TIES+evidence | hop1-cross-group | F1 | 32 | 32 | 0.3357 | 10.743 |
| musique | PD-TIES+evidence | hop2 | EM | 64 | 64 | 0.0625 | 4.000 |
| musique | PD-TIES+evidence | hop2 | F1 | 64 | 64 | 0.3026 | 19.364 |
| musique | PD-TIES+evidence | hop2-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | PD-TIES+evidence | hop2-cross-group | F1 | 32 | 32 | 0.3287 | 10.519 |
| musique | PD-TIES+evidence | joint | EM | 64 | 64 | 0.0938 | 6.000 |
| musique | PD-TIES+evidence | joint | F1 | 64 | 64 | 0.3251 | 20.806 |
| musique | PD-TIES+evidence | joint-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-TIES+evidence | joint-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-TIES+evidence | joint-cross-group | EM | 32 | 32 | 0.1250 | 4.000 |
| musique | PD-TIES+evidence | joint-cross-group | F1 | 32 | 32 | 0.3412 | 10.918 |
| musique | PD-TIES+evidence | joint-cross-group-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-TIES+evidence | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-mean | hop1 | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD-mean | hop1 | F1 | 64 | 64 | 0.1708 | 10.929 |
| musique | PD-mean | hop1-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-mean | hop1-cross-group | F1 | 32 | 32 | 0.1499 | 4.798 |
| musique | PD-mean | hop2 | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD-mean | hop2 | F1 | 64 | 64 | 0.1936 | 12.388 |
| musique | PD-mean | hop2-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-mean | hop2-cross-group | F1 | 32 | 32 | 0.1832 | 5.862 |
| musique | PD-mean | joint | EM | 64 | 64 | 0.0000 | 0.000 |
| musique | PD-mean | joint | F1 | 64 | 64 | 0.1043 | 6.674 |
| musique | PD-mean | joint-both-hops-correct | EM | 1 | conditional | 0.0000 | 0.000 |
| musique | PD-mean | joint-both-hops-correct | F1 | 1 | conditional | 0.2857 | 0.286 |
| musique | PD-mean | joint-cross-group | EM | 32 | 32 | 0.0000 | 0.000 |
| musique | PD-mean | joint-cross-group | F1 | 32 | 32 | 0.0806 | 2.579 |
| musique | PD-mean | joint-cross-group-both-hops-correct | EM | 1 | conditional | 0.0000 | 0.000 |
| musique | PD-mean | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 0.2857 | 0.286 |
| musique | PD-mean+evidence | hop1 | EM | 64 | 64 | 0.0781 | 5.000 |
| musique | PD-mean+evidence | hop1 | F1 | 64 | 64 | 0.3265 | 20.893 |
| musique | PD-mean+evidence | hop1-cross-group | EM | 32 | 32 | 0.1250 | 4.000 |
| musique | PD-mean+evidence | hop1-cross-group | F1 | 32 | 32 | 0.3391 | 10.851 |
| musique | PD-mean+evidence | hop2 | EM | 64 | 64 | 0.0469 | 3.000 |
| musique | PD-mean+evidence | hop2 | F1 | 64 | 64 | 0.2886 | 18.473 |
| musique | PD-mean+evidence | hop2-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | PD-mean+evidence | hop2-cross-group | F1 | 32 | 32 | 0.3059 | 9.789 |
| musique | PD-mean+evidence | joint | EM | 64 | 64 | 0.0938 | 6.000 |
| musique | PD-mean+evidence | joint | F1 | 64 | 64 | 0.3019 | 19.323 |
| musique | PD-mean+evidence | joint-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-mean+evidence | joint-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-mean+evidence | joint-cross-group | EM | 32 | 32 | 0.1250 | 4.000 |
| musique | PD-mean+evidence | joint-cross-group | F1 | 32 | 32 | 0.3040 | 9.727 |
| musique | PD-mean+evidence | joint-cross-group-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-mean+evidence | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-sequential | hop1 | EM | 64 | 64 | 0.0312 | 2.000 |
| musique | PD-sequential | hop1 | F1 | 64 | 64 | 0.2160 | 13.824 |
| musique | PD-sequential | hop1-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | PD-sequential | hop1-cross-group | F1 | 32 | 32 | 0.2070 | 6.625 |
| musique | PD-sequential | hop2 | EM | 64 | 64 | 0.0469 | 3.000 |
| musique | PD-sequential | hop2 | F1 | 64 | 64 | 0.2273 | 14.549 |
| musique | PD-sequential | hop2-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-sequential | hop2-cross-group | F1 | 32 | 32 | 0.1811 | 5.794 |
| musique | PD-sequential | joint | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD-sequential | joint | F1 | 64 | 64 | 0.1249 | 7.991 |
| musique | PD-sequential | joint-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-sequential | joint-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-sequential | joint-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-sequential | joint-cross-group | F1 | 32 | 32 | 0.1192 | 3.815 |
| musique | PD-sequential | joint-cross-group-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-sequential | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-sum | hop1 | EM | 64 | 64 | 0.0625 | 4.000 |
| musique | PD-sum | hop1 | F1 | 64 | 64 | 0.2521 | 16.131 |
| musique | PD-sum | hop1-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | PD-sum | hop1-cross-group | F1 | 32 | 32 | 0.2275 | 7.279 |
| musique | PD-sum | hop2 | EM | 64 | 64 | 0.0781 | 5.000 |
| musique | PD-sum | hop2 | F1 | 64 | 64 | 0.2832 | 18.124 |
| musique | PD-sum | hop2-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | PD-sum | hop2-cross-group | F1 | 32 | 32 | 0.2586 | 8.274 |
| musique | PD-sum | joint | EM | 64 | 64 | 0.0156 | 1.000 |
| musique | PD-sum | joint | F1 | 64 | 64 | 0.1285 | 8.227 |
| musique | PD-sum | joint-both-hops-correct | EM | 1 | conditional | 0.0000 | 0.000 |
| musique | PD-sum | joint-both-hops-correct | F1 | 1 | conditional | 0.2857 | 0.286 |
| musique | PD-sum | joint-cross-group | EM | 32 | 32 | 0.0312 | 1.000 |
| musique | PD-sum | joint-cross-group | F1 | 32 | 32 | 0.1327 | 4.245 |
| musique | PD-sum | joint-cross-group-both-hops-correct | EM | 1 | conditional | 0.0000 | 0.000 |
| musique | PD-sum | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 0.2857 | 0.286 |
| musique | PD-sum+evidence | hop1 | EM | 64 | 64 | 0.1406 | 9.000 |
| musique | PD-sum+evidence | hop1 | F1 | 64 | 64 | 0.3815 | 24.417 |
| musique | PD-sum+evidence | hop1-cross-group | EM | 32 | 32 | 0.2188 | 7.000 |
| musique | PD-sum+evidence | hop1-cross-group | F1 | 32 | 32 | 0.4228 | 13.529 |
| musique | PD-sum+evidence | hop2 | EM | 64 | 64 | 0.0781 | 5.000 |
| musique | PD-sum+evidence | hop2 | F1 | 64 | 64 | 0.3363 | 21.521 |
| musique | PD-sum+evidence | hop2-cross-group | EM | 32 | 32 | 0.0625 | 2.000 |
| musique | PD-sum+evidence | hop2-cross-group | F1 | 32 | 32 | 0.3362 | 10.757 |
| musique | PD-sum+evidence | joint | EM | 64 | 64 | 0.0938 | 6.000 |
| musique | PD-sum+evidence | joint | F1 | 64 | 64 | 0.3191 | 20.422 |
| musique | PD-sum+evidence | joint-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-sum+evidence | joint-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-sum+evidence | joint-cross-group | EM | 32 | 32 | 0.0938 | 3.000 |
| musique | PD-sum+evidence | joint-cross-group | F1 | 32 | 32 | 0.3306 | 10.578 |
| musique | PD-sum+evidence | joint-cross-group-both-hops-correct | EM | 1 | conditional | 1.0000 | 1.000 |
| musique | PD-sum+evidence | joint-cross-group-both-hops-correct | F1 | 1 | conditional | 1.0000 | 1.000 |
| platinum | Base | all | flexible | 300 | 300 | 0.4733 | 142.000 |
| platinum | Base | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base | all | strict | 300 | 300 | 0.3867 | 116.000 |
| platinum | Base | all | strict_invalid | 300 | 300 | 0.2567 | 77.000 |
| platinum | Base | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | flexible | 300 | 300 | 0.4133 | 124.000 |
| platinum | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | strict | 300 | 300 | 0.2367 | 71.000 |
| platinum | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | strict_invalid | 300 | 300 | 0.4967 | 149.000 |
| platinum | Base+article@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | flexible | 300 | 300 | 0.3900 | 117.000 |
| platinum | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | strict | 300 | 300 | 0.1667 | 50.000 |
| platinum | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | strict_invalid | 300 | 300 | 0.6167 | 185.000 |
| platinum | Base+article@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | flexible | 300 | 300 | 0.4467 | 134.000 |
| platinum | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | strict | 300 | 300 | 0.2700 | 81.000 |
| platinum | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | strict_invalid | 300 | 300 | 0.4267 | 128.000 |
| platinum | Base+article@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | flexible | 300 | 300 | 0.3867 | 116.000 |
| platinum | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | strict | 300 | 300 | 0.1733 | 52.000 |
| platinum | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | strict_invalid | 300 | 300 | 0.6367 | 191.000 |
| platinum | Base+article@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | flexible | 300 | 300 | 0.4433 | 133.000 |
| platinum | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | strict | 300 | 300 | 0.1467 | 44.000 |
| platinum | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | strict_invalid | 300 | 300 | 0.7367 | 221.000 |
| platinum | Base+article@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | flexible | 300 | 300 | 0.3933 | 118.000 |
| platinum | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | strict | 300 | 300 | 0.1833 | 55.000 |
| platinum | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | strict_invalid | 300 | 300 | 0.5633 | 169.000 |
| platinum | Base+article@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | truncated | 300 | 300 | 0.0033 | 1.000 |
| platinum | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | flexible | 300 | 300 | 0.2967 | 89.000 |
| platinum | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | strict | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | strict_invalid | 300 | 300 | 0.9933 | 298.000 |
| platinum | GA@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | truncated | 300 | 300 | 0.0333 | 10.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | flexible | 300 | 300 | 0.2700 | 81.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | strict | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | strict_invalid | 300 | 300 | 0.9933 | 298.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | truncated | 300 | 300 | 0.0367 | 11.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | flexible | 50 | 300 | 0.6000 | 30.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | strict | 50 | 300 | 0.4400 | 22.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | strict_invalid | 50 | 300 | 0.2800 | 14.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | flexible | 50 | 300 | 0.4800 | 24.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | strict | 50 | 300 | 0.3800 | 19.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | strict_invalid | 50 | 300 | 0.3600 | 18.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | flexible | 50 | 300 | 0.4400 | 22.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | strict | 50 | 300 | 0.2600 | 13.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | strict_invalid | 50 | 300 | 0.5600 | 28.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | flexible | 50 | 300 | 0.3800 | 19.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | strict | 50 | 300 | 0.0200 | 1.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | strict_invalid | 50 | 300 | 0.8800 | 44.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | flexible | 50 | 300 | 0.1800 | 9.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | strict | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | strict_invalid | 50 | 300 | 1.0000 | 50.000 |
| platinum | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | truncated | 50 | 300 | 0.0400 | 2.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | flexible | 300 | 300 | 0.1700 | 51.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | strict | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | strict_invalid | 300 | 300 | 1.0000 | 300.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | truncated | 300 | 300 | 0.0267 | 8.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | flexible | 50 | 300 | 0.6200 | 31.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | strict | 50 | 300 | 0.4400 | 22.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | strict_invalid | 50 | 300 | 0.3000 | 15.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | flexible | 50 | 300 | 0.5000 | 25.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | strict | 50 | 300 | 0.3000 | 15.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | strict_invalid | 50 | 300 | 0.4000 | 20.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | flexible | 50 | 300 | 0.4600 | 23.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | strict | 50 | 300 | 0.2000 | 10.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | strict_invalid | 50 | 300 | 0.6000 | 30.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | flexible | 50 | 300 | 0.3600 | 18.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | strict | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | strict_invalid | 50 | 300 | 0.9600 | 48.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | flexible | 50 | 300 | 0.1400 | 7.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | strict | 50 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | strict_invalid | 50 | 300 | 1.0000 | 50.000 |
| platinum | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | truncated | 50 | 300 | 0.0200 | 1.000 |
| platinum | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | flexible | 300 | 300 | 0.1867 | 56.000 |
| platinum | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | strict | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | strict_invalid | 300 | 300 | 0.9933 | 298.000 |
| platinum | GA@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | truncated | 300 | 300 | 0.0300 | 9.000 |
| platinum | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | flexible | 300 | 300 | 0.2100 | 63.000 |
| platinum | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | strict | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | strict_invalid | 300 | 300 | 1.0000 | 300.000 |
| platinum | GA@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | truncated | 300 | 300 | 0.0367 | 11.000 |
| platinum | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | flexible | 300 | 300 | 0.3367 | 101.000 |
| platinum | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | flexible_invalid | 300 | 300 | 0.0033 | 1.000 |
| platinum | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | strict | 300 | 300 | 0.0000 | 0.000 |
| platinum | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | strict_invalid | 300 | 300 | 0.9933 | 298.000 |
| platinum | GA@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | truncated | 300 | 300 | 0.0267 | 8.000 |
| platinum | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | flexible | 300 | 300 | 0.2700 | 81.000 |
| platinum | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | flexible_invalid | 300 | 300 | 0.0033 | 1.000 |
| platinum | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | strict | 300 | 300 | 0.2233 | 67.000 |
| platinum | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | strict_invalid | 300 | 300 | 0.3000 | 90.000 |
| platinum | LIFT@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | flexible | 300 | 300 | 0.2733 | 82.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | strict | 300 | 300 | 0.2233 | 67.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | strict_invalid | 300 | 300 | 0.2100 | 63.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | truncated | 300 | 300 | 0.0067 | 2.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | flexible | 50 | 300 | 0.6000 | 30.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | strict | 50 | 300 | 0.4400 | 22.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | strict_invalid | 50 | 300 | 0.2800 | 14.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | flexible | 50 | 300 | 0.4200 | 21.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | strict | 50 | 300 | 0.3200 | 16.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | strict_invalid | 50 | 300 | 0.2200 | 11.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | flexible | 50 | 300 | 0.4400 | 22.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | strict | 50 | 300 | 0.4000 | 20.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | strict_invalid | 50 | 300 | 0.1600 | 8.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | flexible | 50 | 300 | 0.3600 | 18.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | strict | 50 | 300 | 0.2400 | 12.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | strict_invalid | 50 | 300 | 0.1800 | 9.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | flexible | 50 | 300 | 0.2200 | 11.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | strict | 50 | 300 | 0.1400 | 7.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | strict_invalid | 50 | 300 | 0.1800 | 9.000 |
| platinum | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | flexible | 300 | 300 | 0.3233 | 97.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | strict | 300 | 300 | 0.1833 | 55.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | strict_invalid | 300 | 300 | 0.5633 | 169.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | flexible | 50 | 300 | 0.6000 | 30.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | strict | 50 | 300 | 0.4400 | 22.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | strict_invalid | 50 | 300 | 0.2800 | 14.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | flexible | 50 | 300 | 0.4600 | 23.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | strict | 50 | 300 | 0.3400 | 17.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | strict_invalid | 50 | 300 | 0.3400 | 17.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | truncated | 50 | 300 | 0.0200 | 1.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | flexible | 50 | 300 | 0.4200 | 21.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | strict | 50 | 300 | 0.2400 | 12.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | strict_invalid | 50 | 300 | 0.4200 | 21.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | flexible | 50 | 300 | 0.3800 | 19.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | strict | 50 | 300 | 0.2400 | 12.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | strict_invalid | 50 | 300 | 0.4400 | 22.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | flexible | 50 | 300 | 0.2400 | 12.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | flexible_invalid | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | strict | 50 | 300 | 0.1600 | 8.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | strict_invalid | 50 | 300 | 0.6200 | 31.000 |
| platinum | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | truncated | 50 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | flexible | 300 | 300 | 0.3333 | 100.000 |
| platinum | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | flexible_invalid | 300 | 300 | 0.0033 | 1.000 |
| platinum | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | strict | 300 | 300 | 0.0600 | 18.000 |
| platinum | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | strict_invalid | 300 | 300 | 0.8367 | 251.000 |
| platinum | LIFT@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | flexible | 300 | 300 | 0.2467 | 74.000 |
| platinum | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | strict | 300 | 300 | 0.1533 | 46.000 |
| platinum | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | strict_invalid | 300 | 300 | 0.5533 | 166.000 |
| platinum | LIFT@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | flexible | 300 | 300 | 0.1100 | 33.000 |
| platinum | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | strict | 300 | 300 | 0.0033 | 1.000 |
| platinum | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | strict_invalid | 300 | 300 | 0.9533 | 286.000 |
| platinum | LIFT@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | truncated | 300 | 300 | 0.0067 | 2.000 |
| platinum | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | flexible | 300 | 300 | 0.4400 | 132.000 |
| platinum | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | strict | 300 | 300 | 0.3533 | 106.000 |
| platinum | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | strict_invalid | 300 | 300 | 0.2333 | 70.000 |
| platinum | PD@qasper/09a8bd3684c0edf68c736659576022a5bace0c893bc0705384a039a0cf7f53b4 | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | flexible | 300 | 300 | 0.4367 | 131.000 |
| platinum | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | strict | 300 | 300 | 0.3833 | 115.000 |
| platinum | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | strict_invalid | 300 | 300 | 0.1667 | 50.000 |
| platinum | PD@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | flexible | 300 | 300 | 0.3967 | 119.000 |
| platinum | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | strict | 300 | 300 | 0.2267 | 68.000 |
| platinum | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | strict_invalid | 300 | 300 | 0.4900 | 147.000 |
| platinum | PD@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78 | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | flexible | 300 | 300 | 0.3967 | 119.000 |
| platinum | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | strict | 300 | 300 | 0.2100 | 63.000 |
| platinum | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | strict_invalid | 300 | 300 | 0.5100 | 153.000 |
| platinum | PD@qasper/8ffb1640814f38fd28643f678c452577a3e3577fd8ed01bc8e81bd6930f1d5ab | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | flexible | 300 | 300 | 0.4100 | 123.000 |
| platinum | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | strict | 300 | 300 | 0.3300 | 99.000 |
| platinum | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | strict_invalid | 300 | 300 | 0.2433 | 73.000 |
| platinum | PD@qasper/b1a5c5c0156828adebab84fdb4cce924e2901fa77e655bcc83f6f17885497e2c | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | flexible | 300 | 300 | 0.4233 | 127.000 |
| platinum | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | flexible_invalid | 300 | 300 | 0.0000 | 0.000 |
| platinum | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | strict | 300 | 300 | 0.3967 | 119.000 |
| platinum | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | strict_invalid | 300 | 300 | 0.1267 | 38.000 |
| platinum | PD@qasper/d3ac91b457a20b96c61409bb192d21f4c5346bf726b0d24b3b0a4f237c3bb3b4 | all | truncated | 300 | 300 | 0.0000 | 0.000 |
| qasper | Base | all | EM | 200 | 200 | 0.0000 | 0.000 |
| qasper | Base | all | F1 | 200 | 200 | 0.0707 | 14.147 |
| qasper | Base | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | Base+BM25 | all | EM | 200 | 200 | 0.0150 | 3.000 |
| qasper | Base+BM25 | all | F1 | 200 | 200 | 0.2361 | 47.222 |
| qasper | Base+BM25 | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | Base+E5 | all | EM | 200 | 200 | 0.0200 | 4.000 |
| qasper | Base+E5 | all | F1 | 200 | 200 | 0.2525 | 50.509 |
| qasper | Base+E5 | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | GA | all | EM | 200 | 200 | 0.0800 | 16.000 |
| qasper | GA | all | F1 | 200 | 200 | 0.1943 | 38.851 |
| qasper | GA | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | GA+BM25 | all | EM | 200 | 200 | 0.1050 | 21.000 |
| qasper | GA+BM25 | all | F1 | 200 | 200 | 0.3265 | 65.298 |
| qasper | GA+BM25 | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | GA+E5 | all | EM | 200 | 200 | 0.1150 | 23.000 |
| qasper | GA+E5 | all | F1 | 200 | 200 | 0.3199 | 63.973 |
| qasper | GA+E5 | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | F1 | 2 | 200 | 0.0714 | 0.143 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | F1 | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | F1 | 2 | 200 | 0.0435 | 0.087 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | F1 | 2 | 200 | 0.1310 | 0.262 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | F1 | 2 | 200 | 0.3056 | 0.611 |
| qasper | GA@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | F1 | 1 | 200 | 0.1333 | 0.133 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | F1 | 1 | 200 | 0.2353 | 0.235 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | F1 | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | F1 | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | F1 | 1 | 200 | 0.0000 | 0.000 |
| qasper | GA@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | ICL | all | EM | 200 | 200 | 0.0100 | 2.000 |
| qasper | ICL | all | F1 | 200 | 200 | 0.2887 | 57.736 |
| qasper | ICL | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | ICL-prefix-cached | all | EM | 199 | 200 | 0.0101 | 2.000 |
| qasper | ICL-prefix-cached | all | F1 | 199 | 200 | 0.2942 | 58.541 |
| qasper | ICL-prefix-cached | all | invalid | 199 | 200 | 0.0000 | 0.000 |
| qasper | LIFT | all | EM | 199 | 200 | 0.0553 | 11.000 |
| qasper | LIFT | all | F1 | 199 | 200 | 0.2112 | 42.035 |
| qasper | LIFT | all | invalid | 199 | 200 | 0.0000 | 0.000 |
| qasper | LIFT+BM25 | all | EM | 199 | 200 | 0.0704 | 14.000 |
| qasper | LIFT+BM25 | all | F1 | 199 | 200 | 0.2699 | 53.704 |
| qasper | LIFT+BM25 | all | invalid | 199 | 200 | 0.0000 | 0.000 |
| qasper | LIFT+E5 | all | EM | 199 | 200 | 0.0905 | 18.000 |
| qasper | LIFT+E5 | all | F1 | 199 | 200 | 0.3162 | 62.928 |
| qasper | LIFT+E5 | all | invalid | 199 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | F1 | 2 | 200 | 0.0714 | 0.143 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | F1 | 2 | 200 | 0.0222 | 0.044 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.25 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | F1 | 2 | 200 | 0.1481 | 0.296 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.5 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | F1 | 2 | 200 | 0.2935 | 0.587 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-0.75 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | EM | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | F1 | 2 | 200 | 0.0556 | 0.111 |
| qasper | LIFT@qasper/2cc2b77f9f35b5b5df20f25b625932404afbcf932e498e05c5ada9c588a6f30d:scale-1 | all | invalid | 2 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | F1 | 1 | 200 | 0.1333 | 0.133 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | F1 | 1 | 200 | 0.2353 | 0.235 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.25 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | F1 | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.5 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | F1 | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-0.75 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | EM | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | F1 | 1 | 200 | 0.0000 | 0.000 |
| qasper | LIFT@qasper/561459edd7a994bac55eacc14384f795fb416fc11c6c9cf65bfea2fda4518b78:scale-1 | all | invalid | 1 | 200 | 0.0000 | 0.000 |
| qasper | PD | all | EM | 200 | 200 | 0.0150 | 3.000 |
| qasper | PD | all | F1 | 200 | 200 | 0.1907 | 38.146 |
| qasper | PD | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | PD+BM25 | all | EM | 200 | 200 | 0.0200 | 4.000 |
| qasper | PD+BM25 | all | F1 | 200 | 200 | 0.2572 | 51.433 |
| qasper | PD+BM25 | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper | PD+E5 | all | EM | 200 | 200 | 0.0150 | 3.000 |
| qasper | PD+E5 | all | F1 | 200 | 200 | 0.2652 | 53.032 |
| qasper | PD+E5 | all | invalid | 200 | 200 | 0.0000 | 0.000 |
| qasper_composition | Base | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | Base | 1-papers | F1 | 8 | 8 | 0.0877 | 0.702 |
| qasper_composition | Base | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | Base | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | Base | 1-papers-new | F1 | 8 | 8 | 0.0877 | 0.702 |
| qasper_composition | Base | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | Base | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | Base | 2-papers | F1 | 21 | 21 | 0.0961 | 2.018 |
| qasper_composition | Base | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | Base | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | Base | 2-papers-earlier | F1 | 8 | 8 | 0.0877 | 0.702 |
| qasper_composition | Base | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | Base | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | Base | 2-papers-new | F1 | 13 | 13 | 0.1012 | 1.316 |
| qasper_composition | Base | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | Base | 4-papers | EM | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | Base | 4-papers | F1 | 42 | 42 | 0.1055 | 4.430 |
| qasper_composition | Base | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | Base | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | Base | 4-papers-earlier | F1 | 21 | 21 | 0.0961 | 2.018 |
| qasper_composition | Base | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | Base | 4-papers-new | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | Base | 4-papers-new | F1 | 21 | 21 | 0.1149 | 2.413 |
| qasper_composition | Base | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 1-papers | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-TIES | 1-papers | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-TIES | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 1-papers-new | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-TIES | 1-papers-new | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-TIES | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 2-papers | F1 | 21 | 21 | 0.1584 | 3.325 |
| qasper_composition | GA-TIES | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 2-papers-earlier | F1 | 8 | 8 | 0.1245 | 0.996 |
| qasper_composition | GA-TIES | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 2-papers-new | F1 | 13 | 13 | 0.1792 | 2.330 |
| qasper_composition | GA-TIES | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 4-papers | EM | 42 | 42 | 0.0238 | 1.000 |
| qasper_composition | GA-TIES | 4-papers | F1 | 42 | 42 | 0.1592 | 6.685 |
| qasper_composition | GA-TIES | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 4-papers-earlier | F1 | 21 | 21 | 0.1435 | 3.014 |
| qasper_composition | GA-TIES | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-TIES | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | GA-TIES | 4-papers-new | F1 | 21 | 21 | 0.1748 | 3.672 |
| qasper_composition | GA-TIES | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 1-papers | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-independent | 1-papers | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-independent | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 1-papers-new | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-independent | 1-papers-new | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-independent | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 2-papers | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | GA-independent | 2-papers | F1 | 21 | 21 | 0.2163 | 4.542 |
| qasper_composition | GA-independent | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 2-papers-earlier | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-independent | 2-papers-earlier | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-independent | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 2-papers-new | F1 | 13 | 13 | 0.2060 | 2.678 |
| qasper_composition | GA-independent | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 4-papers | EM | 42 | 42 | 0.0476 | 2.000 |
| qasper_composition | GA-independent | 4-papers | F1 | 42 | 42 | 0.2088 | 8.768 |
| qasper_composition | GA-independent | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 4-papers-earlier | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | GA-independent | 4-papers-earlier | F1 | 21 | 21 | 0.2163 | 4.542 |
| qasper_composition | GA-independent | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-independent | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | GA-independent | 4-papers-new | F1 | 21 | 21 | 0.2012 | 4.226 |
| qasper_composition | GA-independent | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 1-papers | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-joint | 1-papers | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-joint | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 1-papers-new | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-joint | 1-papers-new | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-joint | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 2-papers | F1 | 21 | 21 | 0.1613 | 3.387 |
| qasper_composition | GA-joint | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 2-papers-earlier | F1 | 8 | 8 | 0.1343 | 1.074 |
| qasper_composition | GA-joint | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 2-papers-new | F1 | 13 | 13 | 0.1779 | 2.313 |
| qasper_composition | GA-joint | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 4-papers | EM | 42 | 42 | 0.0238 | 1.000 |
| qasper_composition | GA-joint | 4-papers | F1 | 42 | 42 | 0.1856 | 7.793 |
| qasper_composition | GA-joint | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 4-papers-earlier | F1 | 21 | 21 | 0.1651 | 3.468 |
| qasper_composition | GA-joint | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-joint | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | GA-joint | 4-papers-new | F1 | 21 | 21 | 0.2060 | 4.326 |
| qasper_composition | GA-joint | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 1-papers | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-mean | 1-papers | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-mean | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 1-papers-new | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-mean | 1-papers-new | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-mean | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 2-papers | F1 | 21 | 21 | 0.1568 | 3.292 |
| qasper_composition | GA-mean | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 2-papers-earlier | F1 | 8 | 8 | 0.1217 | 0.974 |
| qasper_composition | GA-mean | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 2-papers-new | F1 | 13 | 13 | 0.1783 | 2.318 |
| qasper_composition | GA-mean | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 4-papers | EM | 42 | 42 | 0.0238 | 1.000 |
| qasper_composition | GA-mean | 4-papers | F1 | 42 | 42 | 0.1648 | 6.920 |
| qasper_composition | GA-mean | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 4-papers-earlier | F1 | 21 | 21 | 0.1390 | 2.918 |
| qasper_composition | GA-mean | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-mean | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | GA-mean | 4-papers-new | F1 | 21 | 21 | 0.1905 | 4.001 |
| qasper_composition | GA-mean | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 1-papers | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-sequential | 1-papers | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-sequential | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 1-papers-new | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-sequential | 1-papers-new | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-sequential | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 2-papers | F1 | 21 | 21 | 0.1522 | 3.196 |
| qasper_composition | GA-sequential | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 2-papers-earlier | F1 | 8 | 8 | 0.1142 | 0.914 |
| qasper_composition | GA-sequential | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 2-papers-new | F1 | 13 | 13 | 0.1755 | 2.282 |
| qasper_composition | GA-sequential | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 4-papers | EM | 42 | 42 | 0.0238 | 1.000 |
| qasper_composition | GA-sequential | 4-papers | F1 | 42 | 42 | 0.1651 | 6.934 |
| qasper_composition | GA-sequential | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 4-papers-earlier | F1 | 21 | 21 | 0.1002 | 2.104 |
| qasper_composition | GA-sequential | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sequential | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | GA-sequential | 4-papers-new | F1 | 21 | 21 | 0.2300 | 4.830 |
| qasper_composition | GA-sequential | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 1-papers | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-sum | 1-papers | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-sum | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 1-papers-new | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | GA-sum | 1-papers-new | F1 | 8 | 8 | 0.2330 | 1.864 |
| qasper_composition | GA-sum | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 2-papers | F1 | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 2-papers | invalid | 21 | 21 | 0.4762 | 10.000 |
| qasper_composition | GA-sum | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 2-papers-earlier | F1 | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 2-papers-earlier | invalid | 8 | 8 | 0.3750 | 3.000 |
| qasper_composition | GA-sum | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 2-papers-new | F1 | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 2-papers-new | invalid | 13 | 13 | 0.5385 | 7.000 |
| qasper_composition | GA-sum | 4-papers | EM | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 4-papers | F1 | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 4-papers-earlier | F1 | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 4-papers-new | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 4-papers-new | F1 | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | GA-sum | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | ICL | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | ICL | 1-papers | F1 | 8 | 8 | 0.1222 | 0.978 |
| qasper_composition | ICL | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | ICL | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | ICL | 1-papers-new | F1 | 8 | 8 | 0.1222 | 0.978 |
| qasper_composition | ICL | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | ICL | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | ICL | 2-papers | F1 | 21 | 21 | 0.1837 | 3.857 |
| qasper_composition | ICL | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | ICL | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | ICL | 2-papers-earlier | F1 | 8 | 8 | 0.0924 | 0.739 |
| qasper_composition | ICL | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | ICL | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | ICL | 2-papers-new | F1 | 13 | 13 | 0.2398 | 3.118 |
| qasper_composition | ICL | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | ICL | 4-papers | EM | 33 | 42 | 0.0000 | 0.000 |
| qasper_composition | ICL | 4-papers | F1 | 33 | 42 | 0.1839 | 6.068 |
| qasper_composition | ICL | 4-papers | invalid | 33 | 42 | 0.0000 | 0.000 |
| qasper_composition | ICL | 4-papers-earlier | EM | 16 | 21 | 0.0000 | 0.000 |
| qasper_composition | ICL | 4-papers-earlier | F1 | 16 | 21 | 0.1922 | 3.076 |
| qasper_composition | ICL | 4-papers-earlier | invalid | 16 | 21 | 0.0000 | 0.000 |
| qasper_composition | ICL | 4-papers-new | EM | 17 | 21 | 0.0000 | 0.000 |
| qasper_composition | ICL | 4-papers-new | F1 | 17 | 21 | 0.1760 | 2.993 |
| qasper_composition | ICL | 4-papers-new | invalid | 17 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 1-papers | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-TIES | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 1-papers-new | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-TIES | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 2-papers | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-TIES | 2-papers | F1 | 21 | 21 | 0.2692 | 5.653 |
| qasper_composition | LIFT-TIES | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 2-papers-earlier | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | LIFT-TIES | 2-papers-earlier | F1 | 8 | 8 | 0.2406 | 1.925 |
| qasper_composition | LIFT-TIES | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 2-papers-new | F1 | 13 | 13 | 0.2868 | 3.728 |
| qasper_composition | LIFT-TIES | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 4-papers | EM | 42 | 42 | 0.0476 | 2.000 |
| qasper_composition | LIFT-TIES | 4-papers | F1 | 42 | 42 | 0.1382 | 5.806 |
| qasper_composition | LIFT-TIES | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 4-papers-earlier | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-TIES | 4-papers-earlier | F1 | 21 | 21 | 0.1499 | 3.148 |
| qasper_composition | LIFT-TIES | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-TIES | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-TIES | 4-papers-new | F1 | 21 | 21 | 0.1266 | 2.658 |
| qasper_composition | LIFT-TIES | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 1-papers | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-independent | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 1-papers-new | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-independent | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 2-papers | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-independent | 2-papers | F1 | 21 | 21 | 0.2103 | 4.417 |
| qasper_composition | LIFT-independent | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 2-papers-earlier | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-independent | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 2-papers-new | EM | 13 | 13 | 0.0769 | 1.000 |
| qasper_composition | LIFT-independent | 2-papers-new | F1 | 13 | 13 | 0.2558 | 3.326 |
| qasper_composition | LIFT-independent | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 4-papers | EM | 42 | 42 | 0.0476 | 2.000 |
| qasper_composition | LIFT-independent | 4-papers | F1 | 42 | 42 | 0.2242 | 9.418 |
| qasper_composition | LIFT-independent | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 4-papers-earlier | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-independent | 4-papers-earlier | F1 | 21 | 21 | 0.2103 | 4.417 |
| qasper_composition | LIFT-independent | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-independent | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-independent | 4-papers-new | F1 | 21 | 21 | 0.2381 | 5.001 |
| qasper_composition | LIFT-independent | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 1-papers | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-joint | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 1-papers-new | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-joint | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 2-papers | EM | 21 | 21 | 0.0952 | 2.000 |
| qasper_composition | LIFT-joint | 2-papers | F1 | 21 | 21 | 0.2526 | 5.304 |
| qasper_composition | LIFT-joint | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 2-papers-earlier | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | LIFT-joint | 2-papers-earlier | F1 | 8 | 8 | 0.2233 | 1.787 |
| qasper_composition | LIFT-joint | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 2-papers-new | EM | 13 | 13 | 0.0769 | 1.000 |
| qasper_composition | LIFT-joint | 2-papers-new | F1 | 13 | 13 | 0.2706 | 3.518 |
| qasper_composition | LIFT-joint | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 4-papers | EM | 42 | 42 | 0.0952 | 4.000 |
| qasper_composition | LIFT-joint | 4-papers | F1 | 42 | 42 | 0.2128 | 8.937 |
| qasper_composition | LIFT-joint | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 4-papers-earlier | EM | 21 | 21 | 0.0952 | 2.000 |
| qasper_composition | LIFT-joint | 4-papers-earlier | F1 | 21 | 21 | 0.1640 | 3.445 |
| qasper_composition | LIFT-joint | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-joint | 4-papers-new | EM | 21 | 21 | 0.0952 | 2.000 |
| qasper_composition | LIFT-joint | 4-papers-new | F1 | 21 | 21 | 0.2615 | 5.492 |
| qasper_composition | LIFT-joint | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 1-papers | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-mean | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 1-papers-new | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-mean | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 2-papers | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-mean | 2-papers | F1 | 21 | 21 | 0.2194 | 4.607 |
| qasper_composition | LIFT-mean | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 2-papers-earlier | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | LIFT-mean | 2-papers-earlier | F1 | 8 | 8 | 0.2517 | 2.013 |
| qasper_composition | LIFT-mean | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 2-papers-new | F1 | 13 | 13 | 0.1995 | 2.594 |
| qasper_composition | LIFT-mean | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 4-papers | EM | 42 | 42 | 0.0476 | 2.000 |
| qasper_composition | LIFT-mean | 4-papers | F1 | 42 | 42 | 0.1910 | 8.021 |
| qasper_composition | LIFT-mean | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 4-papers-earlier | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-mean | 4-papers-earlier | F1 | 21 | 21 | 0.2151 | 4.518 |
| qasper_composition | LIFT-mean | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-mean | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-mean | 4-papers-new | F1 | 21 | 21 | 0.1668 | 3.503 |
| qasper_composition | LIFT-mean | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 1-papers | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-sequential | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 1-papers-new | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-sequential | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 2-papers | F1 | 21 | 21 | 0.1404 | 2.947 |
| qasper_composition | LIFT-sequential | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 2-papers-earlier | F1 | 8 | 8 | 0.1043 | 0.835 |
| qasper_composition | LIFT-sequential | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 2-papers-new | F1 | 13 | 13 | 0.1625 | 2.113 |
| qasper_composition | LIFT-sequential | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 4-papers | EM | 42 | 42 | 0.0238 | 1.000 |
| qasper_composition | LIFT-sequential | 4-papers | F1 | 42 | 42 | 0.1243 | 5.219 |
| qasper_composition | LIFT-sequential | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 4-papers-earlier | F1 | 21 | 21 | 0.1039 | 2.181 |
| qasper_composition | LIFT-sequential | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sequential | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-sequential | 4-papers-new | F1 | 21 | 21 | 0.1447 | 3.038 |
| qasper_composition | LIFT-sequential | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 1-papers | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-sum | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 1-papers-new | F1 | 8 | 8 | 0.1364 | 1.091 |
| qasper_composition | LIFT-sum | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 2-papers | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-sum | 2-papers | F1 | 21 | 21 | 0.1888 | 3.965 |
| qasper_composition | LIFT-sum | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 2-papers-earlier | EM | 8 | 8 | 0.1250 | 1.000 |
| qasper_composition | LIFT-sum | 2-papers-earlier | F1 | 8 | 8 | 0.2113 | 1.690 |
| qasper_composition | LIFT-sum | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 2-papers-new | F1 | 13 | 13 | 0.1750 | 2.274 |
| qasper_composition | LIFT-sum | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | LIFT-sum | 4-papers | EM | 42 | 42 | 0.0476 | 2.000 |
| qasper_composition | LIFT-sum | 4-papers | F1 | 42 | 42 | 0.0842 | 3.537 |
| qasper_composition | LIFT-sum | 4-papers | invalid | 42 | 42 | 0.2143 | 9.000 |
| qasper_composition | LIFT-sum | 4-papers-earlier | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-sum | 4-papers-earlier | F1 | 21 | 21 | 0.0712 | 1.496 |
| qasper_composition | LIFT-sum | 4-papers-earlier | invalid | 21 | 21 | 0.2381 | 5.000 |
| qasper_composition | LIFT-sum | 4-papers-new | EM | 21 | 21 | 0.0476 | 1.000 |
| qasper_composition | LIFT-sum | 4-papers-new | F1 | 21 | 21 | 0.0972 | 2.041 |
| qasper_composition | LIFT-sum | 4-papers-new | invalid | 21 | 21 | 0.1905 | 4.000 |
| qasper_composition | PD-TIES | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 1-papers | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-TIES | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 1-papers-new | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-TIES | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 2-papers | F1 | 21 | 21 | 0.1812 | 3.806 |
| qasper_composition | PD-TIES | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 2-papers-earlier | F1 | 8 | 8 | 0.1398 | 1.118 |
| qasper_composition | PD-TIES | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 2-papers-new | F1 | 13 | 13 | 0.2068 | 2.688 |
| qasper_composition | PD-TIES | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 4-papers | EM | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 4-papers | F1 | 42 | 42 | 0.1552 | 6.518 |
| qasper_composition | PD-TIES | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 4-papers-earlier | F1 | 21 | 21 | 0.1706 | 3.582 |
| qasper_composition | PD-TIES | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 4-papers-new | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-TIES | 4-papers-new | F1 | 21 | 21 | 0.1398 | 2.937 |
| qasper_composition | PD-TIES | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 1-papers | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-independent | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 1-papers-new | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-independent | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 2-papers | F1 | 21 | 21 | 0.1860 | 3.907 |
| qasper_composition | PD-independent | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 2-papers-earlier | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-independent | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 2-papers-new | F1 | 13 | 13 | 0.2149 | 2.794 |
| qasper_composition | PD-independent | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 4-papers | EM | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 4-papers | F1 | 42 | 42 | 0.1868 | 7.848 |
| qasper_composition | PD-independent | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 4-papers-earlier | F1 | 21 | 21 | 0.1860 | 3.907 |
| qasper_composition | PD-independent | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 4-papers-new | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-independent | 4-papers-new | F1 | 21 | 21 | 0.1877 | 3.941 |
| qasper_composition | PD-independent | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 1-papers | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-joint | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 1-papers-new | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-joint | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 2-papers | F1 | 21 | 21 | 0.1580 | 3.318 |
| qasper_composition | PD-joint | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 2-papers-earlier | F1 | 8 | 8 | 0.1215 | 0.972 |
| qasper_composition | PD-joint | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 2-papers-new | F1 | 13 | 13 | 0.1805 | 2.346 |
| qasper_composition | PD-joint | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 4-papers | EM | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 4-papers | F1 | 42 | 42 | 0.1821 | 7.647 |
| qasper_composition | PD-joint | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 4-papers-earlier | F1 | 21 | 21 | 0.1751 | 3.677 |
| qasper_composition | PD-joint | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 4-papers-new | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-joint | 4-papers-new | F1 | 21 | 21 | 0.1890 | 3.970 |
| qasper_composition | PD-joint | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 1-papers | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-mean | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 1-papers-new | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-mean | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 2-papers | F1 | 21 | 21 | 0.1615 | 3.392 |
| qasper_composition | PD-mean | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 2-papers-earlier | F1 | 8 | 8 | 0.1244 | 0.995 |
| qasper_composition | PD-mean | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 2-papers-new | F1 | 13 | 13 | 0.1844 | 2.397 |
| qasper_composition | PD-mean | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 4-papers | EM | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 4-papers | F1 | 42 | 42 | 0.1525 | 6.407 |
| qasper_composition | PD-mean | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 4-papers-earlier | F1 | 21 | 21 | 0.1672 | 3.510 |
| qasper_composition | PD-mean | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 4-papers-new | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-mean | 4-papers-new | F1 | 21 | 21 | 0.1379 | 2.896 |
| qasper_composition | PD-mean | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 1-papers | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-sequential | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 1-papers-new | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-sequential | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 2-papers | F1 | 21 | 21 | 0.1771 | 3.718 |
| qasper_composition | PD-sequential | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 2-papers-earlier | F1 | 8 | 8 | 0.0933 | 0.746 |
| qasper_composition | PD-sequential | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 2-papers-new | F1 | 13 | 13 | 0.2286 | 2.972 |
| qasper_composition | PD-sequential | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 4-papers | EM | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 4-papers | F1 | 42 | 42 | 0.1308 | 5.493 |
| qasper_composition | PD-sequential | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 4-papers-earlier | F1 | 21 | 21 | 0.1117 | 2.345 |
| qasper_composition | PD-sequential | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 4-papers-new | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sequential | 4-papers-new | F1 | 21 | 21 | 0.1499 | 3.148 |
| qasper_composition | PD-sequential | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 1-papers | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 1-papers | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-sum | 1-papers | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 1-papers-new | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 1-papers-new | F1 | 8 | 8 | 0.1391 | 1.113 |
| qasper_composition | PD-sum | 1-papers-new | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 2-papers | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 2-papers | F1 | 21 | 21 | 0.1308 | 2.747 |
| qasper_composition | PD-sum | 2-papers | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 2-papers-earlier | EM | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 2-papers-earlier | F1 | 8 | 8 | 0.1186 | 0.949 |
| qasper_composition | PD-sum | 2-papers-earlier | invalid | 8 | 8 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 2-papers-new | EM | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 2-papers-new | F1 | 13 | 13 | 0.1383 | 1.798 |
| qasper_composition | PD-sum | 2-papers-new | invalid | 13 | 13 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 4-papers | EM | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 4-papers | F1 | 42 | 42 | 0.0618 | 2.597 |
| qasper_composition | PD-sum | 4-papers | invalid | 42 | 42 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 4-papers-earlier | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 4-papers-earlier | F1 | 21 | 21 | 0.0763 | 1.602 |
| qasper_composition | PD-sum | 4-papers-earlier | invalid | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 4-papers-new | EM | 21 | 21 | 0.0000 | 0.000 |
| qasper_composition | PD-sum | 4-papers-new | F1 | 21 | 21 | 0.0474 | 0.996 |
| qasper_composition | PD-sum | 4-papers-new | invalid | 21 | 21 | 0.0000 | 0.000 |
| revision | Base | target | EM | 56 | 112 | 0.0000 | 0.000 |
| revision | Base | target | F1 | 56 | 112 | 0.0314 | 1.760 |
| revision | Base | target | neither | 56 | 112 | 1.0000 | 56.000 |
| revision | Base | target | new | 56 | 112 | 0.0000 | 0.000 |
| revision | Base | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | Base | target-revised | EM | 56 | 56 | 0.0000 | 0.000 |
| revision | Base | target-revised | F1 | 56 | 56 | 0.0314 | 1.760 |
| revision | Base | target-revised | neither | 56 | 56 | 1.0000 | 56.000 |
| revision | Base | target-revised | new | 56 | 56 | 0.0000 | 0.000 |
| revision | Base | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | Base | unaffected | EM | 60 | 120 | 0.0000 | 0.000 |
| revision | Base | unaffected | F1 | 60 | 120 | 0.0507 | 3.040 |
| revision | Base | unaffected-revised | EM | 60 | 60 | 0.0000 | 0.000 |
| revision | Base | unaffected-revised | F1 | 60 | 60 | 0.0507 | 3.040 |
| revision | GA-forward | target | EM | 56 | 112 | 0.0179 | 1.000 |
| revision | GA-forward | target | F1 | 56 | 112 | 0.2187 | 12.249 |
| revision | GA-forward | target | neither | 56 | 112 | 0.9821 | 55.000 |
| revision | GA-forward | target | new | 56 | 112 | 0.0179 | 1.000 |
| revision | GA-forward | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | GA-forward | target-revised | EM | 56 | 56 | 0.0179 | 1.000 |
| revision | GA-forward | target-revised | F1 | 56 | 56 | 0.2187 | 12.249 |
| revision | GA-forward | target-revised | neither | 56 | 56 | 0.9821 | 55.000 |
| revision | GA-forward | target-revised | new | 56 | 56 | 0.0179 | 1.000 |
| revision | GA-forward | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | GA-forward | unaffected | EM | 60 | 120 | 0.0500 | 3.000 |
| revision | GA-forward | unaffected | F1 | 60 | 120 | 0.3175 | 19.049 |
| revision | GA-forward | unaffected-revised | EM | 60 | 60 | 0.0500 | 3.000 |
| revision | GA-forward | unaffected-revised | F1 | 60 | 60 | 0.3175 | 19.049 |
| revision | GA-independent-original | target | EM | 56 | 112 | 0.1786 | 10.000 |
| revision | GA-independent-original | target | F1 | 56 | 112 | 0.4185 | 23.438 |
| revision | GA-independent-original | target | neither | 56 | 112 | 0.8214 | 46.000 |
| revision | GA-independent-original | target | new | 56 | 112 | 0.0000 | 0.000 |
| revision | GA-independent-original | target | old | 56 | 112 | 0.1786 | 10.000 |
| revision | GA-independent-original | target-original | EM | 56 | 56 | 0.1786 | 10.000 |
| revision | GA-independent-original | target-original | F1 | 56 | 56 | 0.4185 | 23.438 |
| revision | GA-independent-original | target-original | neither | 56 | 56 | 0.8214 | 46.000 |
| revision | GA-independent-original | target-original | new | 56 | 56 | 0.0000 | 0.000 |
| revision | GA-independent-original | target-original | old | 56 | 56 | 0.1786 | 10.000 |
| revision | GA-independent-original | unaffected | EM | 60 | 120 | 0.0500 | 3.000 |
| revision | GA-independent-original | unaffected | F1 | 60 | 120 | 0.3476 | 20.858 |
| revision | GA-independent-original | unaffected-original | EM | 60 | 60 | 0.0500 | 3.000 |
| revision | GA-independent-original | unaffected-original | F1 | 60 | 60 | 0.3476 | 20.858 |
| revision | GA-independent-revised | target | EM | 56 | 112 | 0.2143 | 12.000 |
| revision | GA-independent-revised | target | F1 | 56 | 112 | 0.4648 | 26.030 |
| revision | GA-independent-revised | target | neither | 56 | 112 | 0.7857 | 44.000 |
| revision | GA-independent-revised | target | new | 56 | 112 | 0.2143 | 12.000 |
| revision | GA-independent-revised | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | GA-independent-revised | target-revised | EM | 56 | 56 | 0.2143 | 12.000 |
| revision | GA-independent-revised | target-revised | F1 | 56 | 56 | 0.4648 | 26.030 |
| revision | GA-independent-revised | target-revised | neither | 56 | 56 | 0.7857 | 44.000 |
| revision | GA-independent-revised | target-revised | new | 56 | 56 | 0.2143 | 12.000 |
| revision | GA-independent-revised | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | GA-independent-revised | unaffected | EM | 60 | 120 | 0.0167 | 1.000 |
| revision | GA-independent-revised | unaffected | F1 | 60 | 120 | 0.2951 | 17.704 |
| revision | GA-independent-revised | unaffected-revised | EM | 60 | 60 | 0.0167 | 1.000 |
| revision | GA-independent-revised | unaffected-revised | F1 | 60 | 60 | 0.2951 | 17.704 |
| revision | GA-reverse | target | EM | 56 | 112 | 0.0357 | 2.000 |
| revision | GA-reverse | target | F1 | 56 | 112 | 0.2041 | 11.431 |
| revision | GA-reverse | target | neither | 56 | 112 | 0.9464 | 53.000 |
| revision | GA-reverse | target | new | 56 | 112 | 0.0357 | 2.000 |
| revision | GA-reverse | target | old | 56 | 112 | 0.0179 | 1.000 |
| revision | GA-reverse | target-revised | EM | 56 | 56 | 0.0357 | 2.000 |
| revision | GA-reverse | target-revised | F1 | 56 | 56 | 0.2041 | 11.431 |
| revision | GA-reverse | target-revised | neither | 56 | 56 | 0.9464 | 53.000 |
| revision | GA-reverse | target-revised | new | 56 | 56 | 0.0357 | 2.000 |
| revision | GA-reverse | target-revised | old | 56 | 56 | 0.0179 | 1.000 |
| revision | GA-reverse | unaffected | EM | 60 | 120 | 0.0500 | 3.000 |
| revision | GA-reverse | unaffected | F1 | 60 | 120 | 0.3259 | 19.554 |
| revision | GA-reverse | unaffected-revised | EM | 60 | 60 | 0.0500 | 3.000 |
| revision | GA-reverse | unaffected-revised | F1 | 60 | 60 | 0.3259 | 19.554 |
| revision | ICL-forward | target | EM | 56 | 112 | 0.0179 | 1.000 |
| revision | ICL-forward | target | F1 | 56 | 112 | 0.4125 | 23.101 |
| revision | ICL-forward | target | neither | 56 | 112 | 0.9821 | 55.000 |
| revision | ICL-forward | target | new | 56 | 112 | 0.0179 | 1.000 |
| revision | ICL-forward | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | ICL-forward | target-revised | EM | 56 | 56 | 0.0179 | 1.000 |
| revision | ICL-forward | target-revised | F1 | 56 | 56 | 0.4125 | 23.101 |
| revision | ICL-forward | target-revised | neither | 56 | 56 | 0.9821 | 55.000 |
| revision | ICL-forward | target-revised | new | 56 | 56 | 0.0179 | 1.000 |
| revision | ICL-forward | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | ICL-forward | unaffected | EM | 60 | 120 | 0.0833 | 5.000 |
| revision | ICL-forward | unaffected | F1 | 60 | 120 | 0.3879 | 23.276 |
| revision | ICL-forward | unaffected-revised | EM | 60 | 60 | 0.0833 | 5.000 |
| revision | ICL-forward | unaffected-revised | F1 | 60 | 60 | 0.3879 | 23.276 |
| revision | ICL-reverse | target | EM | 56 | 112 | 0.0000 | 0.000 |
| revision | ICL-reverse | target | F1 | 56 | 112 | 0.2332 | 13.060 |
| revision | ICL-reverse | target | neither | 56 | 112 | 1.0000 | 56.000 |
| revision | ICL-reverse | target | new | 56 | 112 | 0.0000 | 0.000 |
| revision | ICL-reverse | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | ICL-reverse | target-revised | EM | 56 | 56 | 0.0000 | 0.000 |
| revision | ICL-reverse | target-revised | F1 | 56 | 56 | 0.2332 | 13.060 |
| revision | ICL-reverse | target-revised | neither | 56 | 56 | 1.0000 | 56.000 |
| revision | ICL-reverse | target-revised | new | 56 | 56 | 0.0000 | 0.000 |
| revision | ICL-reverse | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | ICL-reverse | unaffected | EM | 60 | 120 | 0.0667 | 4.000 |
| revision | ICL-reverse | unaffected | F1 | 60 | 120 | 0.3894 | 23.365 |
| revision | ICL-reverse | unaffected-revised | EM | 60 | 60 | 0.0667 | 4.000 |
| revision | ICL-reverse | unaffected-revised | F1 | 60 | 60 | 0.3894 | 23.365 |
| revision | LIFT-forward | target | EM | 56 | 112 | 0.4286 | 24.000 |
| revision | LIFT-forward | target | F1 | 56 | 112 | 0.6717 | 37.613 |
| revision | LIFT-forward | target | neither | 56 | 112 | 0.5714 | 32.000 |
| revision | LIFT-forward | target | new | 56 | 112 | 0.4286 | 24.000 |
| revision | LIFT-forward | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | LIFT-forward | target-revised | EM | 56 | 56 | 0.4286 | 24.000 |
| revision | LIFT-forward | target-revised | F1 | 56 | 56 | 0.6717 | 37.613 |
| revision | LIFT-forward | target-revised | neither | 56 | 56 | 0.5714 | 32.000 |
| revision | LIFT-forward | target-revised | new | 56 | 56 | 0.4286 | 24.000 |
| revision | LIFT-forward | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | LIFT-forward | unaffected | EM | 60 | 120 | 0.1500 | 9.000 |
| revision | LIFT-forward | unaffected | F1 | 60 | 120 | 0.4953 | 29.717 |
| revision | LIFT-forward | unaffected-revised | EM | 60 | 60 | 0.1500 | 9.000 |
| revision | LIFT-forward | unaffected-revised | F1 | 60 | 60 | 0.4953 | 29.717 |
| revision | LIFT-independent-original | target | EM | 56 | 112 | 0.2679 | 15.000 |
| revision | LIFT-independent-original | target | F1 | 56 | 112 | 0.4883 | 27.342 |
| revision | LIFT-independent-original | target | neither | 56 | 112 | 0.7321 | 41.000 |
| revision | LIFT-independent-original | target | new | 56 | 112 | 0.0000 | 0.000 |
| revision | LIFT-independent-original | target | old | 56 | 112 | 0.2679 | 15.000 |
| revision | LIFT-independent-original | target-original | EM | 56 | 56 | 0.2679 | 15.000 |
| revision | LIFT-independent-original | target-original | F1 | 56 | 56 | 0.4883 | 27.342 |
| revision | LIFT-independent-original | target-original | neither | 56 | 56 | 0.7321 | 41.000 |
| revision | LIFT-independent-original | target-original | new | 56 | 56 | 0.0000 | 0.000 |
| revision | LIFT-independent-original | target-original | old | 56 | 56 | 0.2679 | 15.000 |
| revision | LIFT-independent-original | unaffected | EM | 60 | 120 | 0.1500 | 9.000 |
| revision | LIFT-independent-original | unaffected | F1 | 60 | 120 | 0.4080 | 24.478 |
| revision | LIFT-independent-original | unaffected-original | EM | 60 | 60 | 0.1500 | 9.000 |
| revision | LIFT-independent-original | unaffected-original | F1 | 60 | 60 | 0.4080 | 24.478 |
| revision | LIFT-independent-revised | target | EM | 56 | 112 | 0.3214 | 18.000 |
| revision | LIFT-independent-revised | target | F1 | 56 | 112 | 0.4741 | 26.549 |
| revision | LIFT-independent-revised | target | neither | 56 | 112 | 0.6786 | 38.000 |
| revision | LIFT-independent-revised | target | new | 56 | 112 | 0.3214 | 18.000 |
| revision | LIFT-independent-revised | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | LIFT-independent-revised | target-revised | EM | 56 | 56 | 0.3214 | 18.000 |
| revision | LIFT-independent-revised | target-revised | F1 | 56 | 56 | 0.4741 | 26.549 |
| revision | LIFT-independent-revised | target-revised | neither | 56 | 56 | 0.6786 | 38.000 |
| revision | LIFT-independent-revised | target-revised | new | 56 | 56 | 0.3214 | 18.000 |
| revision | LIFT-independent-revised | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | LIFT-independent-revised | unaffected | EM | 60 | 120 | 0.2000 | 12.000 |
| revision | LIFT-independent-revised | unaffected | F1 | 60 | 120 | 0.4629 | 27.774 |
| revision | LIFT-independent-revised | unaffected-revised | EM | 60 | 60 | 0.2000 | 12.000 |
| revision | LIFT-independent-revised | unaffected-revised | F1 | 60 | 60 | 0.4629 | 27.774 |
| revision | LIFT-reverse | target | EM | 56 | 112 | 0.0000 | 0.000 |
| revision | LIFT-reverse | target | F1 | 56 | 112 | 0.1973 | 11.050 |
| revision | LIFT-reverse | target | neither | 56 | 112 | 0.6607 | 37.000 |
| revision | LIFT-reverse | target | new | 56 | 112 | 0.0000 | 0.000 |
| revision | LIFT-reverse | target | old | 56 | 112 | 0.3393 | 19.000 |
| revision | LIFT-reverse | target-revised | EM | 56 | 56 | 0.0000 | 0.000 |
| revision | LIFT-reverse | target-revised | F1 | 56 | 56 | 0.1973 | 11.050 |
| revision | LIFT-reverse | target-revised | neither | 56 | 56 | 0.6607 | 37.000 |
| revision | LIFT-reverse | target-revised | new | 56 | 56 | 0.0000 | 0.000 |
| revision | LIFT-reverse | target-revised | old | 56 | 56 | 0.3393 | 19.000 |
| revision | LIFT-reverse | unaffected | EM | 60 | 120 | 0.1667 | 10.000 |
| revision | LIFT-reverse | unaffected | F1 | 60 | 120 | 0.4112 | 24.671 |
| revision | LIFT-reverse | unaffected-revised | EM | 60 | 60 | 0.1667 | 10.000 |
| revision | LIFT-reverse | unaffected-revised | F1 | 60 | 60 | 0.4112 | 24.671 |
| revision | PD-forward | target | EM | 56 | 112 | 0.0179 | 1.000 |
| revision | PD-forward | target | F1 | 56 | 112 | 0.3904 | 21.861 |
| revision | PD-forward | target | neither | 56 | 112 | 0.9821 | 55.000 |
| revision | PD-forward | target | new | 56 | 112 | 0.0179 | 1.000 |
| revision | PD-forward | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | PD-forward | target-revised | EM | 56 | 56 | 0.0179 | 1.000 |
| revision | PD-forward | target-revised | F1 | 56 | 56 | 0.3904 | 21.861 |
| revision | PD-forward | target-revised | neither | 56 | 56 | 0.9821 | 55.000 |
| revision | PD-forward | target-revised | new | 56 | 56 | 0.0179 | 1.000 |
| revision | PD-forward | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | PD-forward | unaffected | EM | 60 | 120 | 0.0333 | 2.000 |
| revision | PD-forward | unaffected | F1 | 60 | 120 | 0.3668 | 22.008 |
| revision | PD-forward | unaffected-revised | EM | 60 | 60 | 0.0333 | 2.000 |
| revision | PD-forward | unaffected-revised | F1 | 60 | 60 | 0.3668 | 22.008 |
| revision | PD-independent-original | target | EM | 56 | 112 | 0.0179 | 1.000 |
| revision | PD-independent-original | target | F1 | 56 | 112 | 0.3677 | 20.592 |
| revision | PD-independent-original | target | neither | 56 | 112 | 0.9821 | 55.000 |
| revision | PD-independent-original | target | new | 56 | 112 | 0.0000 | 0.000 |
| revision | PD-independent-original | target | old | 56 | 112 | 0.0179 | 1.000 |
| revision | PD-independent-original | target-original | EM | 56 | 56 | 0.0179 | 1.000 |
| revision | PD-independent-original | target-original | F1 | 56 | 56 | 0.3677 | 20.592 |
| revision | PD-independent-original | target-original | neither | 56 | 56 | 0.9821 | 55.000 |
| revision | PD-independent-original | target-original | new | 56 | 56 | 0.0000 | 0.000 |
| revision | PD-independent-original | target-original | old | 56 | 56 | 0.0179 | 1.000 |
| revision | PD-independent-original | unaffected | EM | 60 | 120 | 0.0500 | 3.000 |
| revision | PD-independent-original | unaffected | F1 | 60 | 120 | 0.3550 | 21.301 |
| revision | PD-independent-original | unaffected-original | EM | 60 | 60 | 0.0500 | 3.000 |
| revision | PD-independent-original | unaffected-original | F1 | 60 | 60 | 0.3550 | 21.301 |
| revision | PD-independent-revised | target | EM | 56 | 112 | 0.0179 | 1.000 |
| revision | PD-independent-revised | target | F1 | 56 | 112 | 0.3785 | 21.198 |
| revision | PD-independent-revised | target | neither | 56 | 112 | 0.9821 | 55.000 |
| revision | PD-independent-revised | target | new | 56 | 112 | 0.0179 | 1.000 |
| revision | PD-independent-revised | target | old | 56 | 112 | 0.0000 | 0.000 |
| revision | PD-independent-revised | target-revised | EM | 56 | 56 | 0.0179 | 1.000 |
| revision | PD-independent-revised | target-revised | F1 | 56 | 56 | 0.3785 | 21.198 |
| revision | PD-independent-revised | target-revised | neither | 56 | 56 | 0.9821 | 55.000 |
| revision | PD-independent-revised | target-revised | new | 56 | 56 | 0.0179 | 1.000 |
| revision | PD-independent-revised | target-revised | old | 56 | 56 | 0.0000 | 0.000 |
| revision | PD-independent-revised | unaffected | EM | 60 | 120 | 0.0833 | 5.000 |
| revision | PD-independent-revised | unaffected | F1 | 60 | 120 | 0.3781 | 22.683 |
| revision | PD-independent-revised | unaffected-revised | EM | 60 | 60 | 0.0833 | 5.000 |
| revision | PD-independent-revised | unaffected-revised | F1 | 60 | 60 | 0.3781 | 22.683 |
| revision | PD-reverse | target | EM | 56 | 112 | 0.0000 | 0.000 |
| revision | PD-reverse | target | F1 | 56 | 112 | 0.2006 | 11.234 |
| revision | PD-reverse | target | neither | 56 | 112 | 0.9821 | 55.000 |
| revision | PD-reverse | target | new | 56 | 112 | 0.0000 | 0.000 |
| revision | PD-reverse | target | old | 56 | 112 | 0.0179 | 1.000 |
| revision | PD-reverse | target-revised | EM | 56 | 56 | 0.0000 | 0.000 |
| revision | PD-reverse | target-revised | F1 | 56 | 56 | 0.2006 | 11.234 |
| revision | PD-reverse | target-revised | neither | 56 | 56 | 0.9821 | 55.000 |
| revision | PD-reverse | target-revised | new | 56 | 56 | 0.0000 | 0.000 |
| revision | PD-reverse | target-revised | old | 56 | 56 | 0.0179 | 1.000 |
| revision | PD-reverse | unaffected | EM | 60 | 120 | 0.0667 | 4.000 |
| revision | PD-reverse | unaffected | F1 | 60 | 120 | 0.3645 | 21.871 |
| revision | PD-reverse | unaffected-revised | EM | 60 | 60 | 0.0667 | 4.000 |
| revision | PD-reverse | unaffected-revised | F1 | 60 | 60 | 0.3645 | 21.871 |
| rulearena | Base | all | illegal operation | 179 | 179 | 0.0838 | 15.000 |
| rulearena | Base | all | official problem accuracy | 216 | 216 | 0.0694 | 15.000 |
| rulearena | Base | all | problematic team | 179 | 179 | 0.0950 | 17.000 |
| rulearena | Base | all | transaction decision | 216 | 216 | 0.1620 | 35.000 |
| rulearena | Base | all | unparsed | 216 | 216 | 0.7176 | 155.000 |
| rulearena | Base | difficulty-0 | illegal operation | 57 | 57 | 0.1754 | 10.000 |
| rulearena | Base | difficulty-0 | official problem accuracy | 81 | 81 | 0.1605 | 13.000 |
| rulearena | Base | difficulty-0 | problematic team | 57 | 57 | 0.2632 | 15.000 |
| rulearena | Base | difficulty-0 | transaction decision | 81 | 81 | 0.2593 | 21.000 |
| rulearena | Base | difficulty-0 | unparsed | 81 | 81 | 0.4938 | 40.000 |
| rulearena | Base | difficulty-1 | illegal operation | 77 | 77 | 0.0649 | 5.000 |
| rulearena | Base | difficulty-1 | official problem accuracy | 89 | 89 | 0.0225 | 2.000 |
| rulearena | Base | difficulty-1 | problematic team | 77 | 77 | 0.0260 | 2.000 |
| rulearena | Base | difficulty-1 | transaction decision | 89 | 89 | 0.1461 | 13.000 |
| rulearena | Base | difficulty-1 | unparsed | 89 | 89 | 0.7865 | 70.000 |
| rulearena | Base | difficulty-2 | illegal operation | 45 | 45 | 0.0000 | 0.000 |
| rulearena | Base | difficulty-2 | official problem accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | Base | difficulty-2 | problematic team | 45 | 45 | 0.0000 | 0.000 |
| rulearena | Base | difficulty-2 | transaction decision | 46 | 46 | 0.0217 | 1.000 |
| rulearena | Base | difficulty-2 | unparsed | 46 | 46 | 0.9783 | 45.000 |
| rulearena | Base@4096 | all | illegal operation | 179 | 179 | 0.2682 | 48.000 |
| rulearena | Base@4096 | all | length cap | 216 | 216 | 0.0787 | 17.000 |
| rulearena | Base@4096 | all | official problem accuracy | 216 | 216 | 0.2130 | 46.000 |
| rulearena | Base@4096 | all | problematic team | 179 | 179 | 0.2905 | 52.000 |
| rulearena | Base@4096 | all | same run short accuracy | 216 | 216 | 0.0787 | 17.000 |
| rulearena | Base@4096 | all | transaction decision | 216 | 216 | 0.5556 | 120.000 |
| rulearena | Base@4096 | all | unparsed | 216 | 216 | 0.0833 | 18.000 |
| rulearena | Base@4096 | difficulty-0 | illegal operation | 57 | 57 | 0.4211 | 24.000 |
| rulearena | Base@4096 | difficulty-0 | length cap | 81 | 81 | 0.0123 | 1.000 |
| rulearena | Base@4096 | difficulty-0 | official problem accuracy | 81 | 81 | 0.3210 | 26.000 |
| rulearena | Base@4096 | difficulty-0 | problematic team | 57 | 57 | 0.5088 | 29.000 |
| rulearena | Base@4096 | difficulty-0 | same run short accuracy | 81 | 81 | 0.1852 | 15.000 |
| rulearena | Base@4096 | difficulty-0 | transaction decision | 81 | 81 | 0.5432 | 44.000 |
| rulearena | Base@4096 | difficulty-0 | unparsed | 81 | 81 | 0.0247 | 2.000 |
| rulearena | Base@4096 | difficulty-1 | illegal operation | 77 | 77 | 0.2597 | 20.000 |
| rulearena | Base@4096 | difficulty-1 | length cap | 89 | 89 | 0.0674 | 6.000 |
| rulearena | Base@4096 | difficulty-1 | official problem accuracy | 89 | 89 | 0.1798 | 16.000 |
| rulearena | Base@4096 | difficulty-1 | problematic team | 77 | 77 | 0.2078 | 16.000 |
| rulearena | Base@4096 | difficulty-1 | same run short accuracy | 89 | 89 | 0.0225 | 2.000 |
| rulearena | Base@4096 | difficulty-1 | transaction decision | 89 | 89 | 0.5955 | 53.000 |
| rulearena | Base@4096 | difficulty-1 | unparsed | 89 | 89 | 0.0674 | 6.000 |
| rulearena | Base@4096 | difficulty-2 | illegal operation | 45 | 45 | 0.0889 | 4.000 |
| rulearena | Base@4096 | difficulty-2 | length cap | 46 | 46 | 0.2174 | 10.000 |
| rulearena | Base@4096 | difficulty-2 | official problem accuracy | 46 | 46 | 0.0870 | 4.000 |
| rulearena | Base@4096 | difficulty-2 | problematic team | 45 | 45 | 0.1556 | 7.000 |
| rulearena | Base@4096 | difficulty-2 | same run short accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | Base@4096 | difficulty-2 | transaction decision | 46 | 46 | 0.5000 | 23.000 |
| rulearena | Base@4096 | difficulty-2 | unparsed | 46 | 46 | 0.2174 | 10.000 |
| rulearena | GA | all | illegal operation | 179 | 179 | 0.5363 | 96.000 |
| rulearena | GA | all | official problem accuracy | 216 | 216 | 0.2963 | 64.000 |
| rulearena | GA | all | problematic team | 179 | 179 | 0.5475 | 98.000 |
| rulearena | GA | all | transaction decision | 216 | 216 | 0.8102 | 175.000 |
| rulearena | GA | all | unparsed | 216 | 216 | 0.0185 | 4.000 |
| rulearena | GA | difficulty-0 | illegal operation | 57 | 57 | 0.7193 | 41.000 |
| rulearena | GA | difficulty-0 | official problem accuracy | 81 | 81 | 0.3333 | 27.000 |
| rulearena | GA | difficulty-0 | problematic team | 57 | 57 | 0.5965 | 34.000 |
| rulearena | GA | difficulty-0 | transaction decision | 81 | 81 | 0.7037 | 57.000 |
| rulearena | GA | difficulty-0 | unparsed | 81 | 81 | 0.0000 | 0.000 |
| rulearena | GA | difficulty-1 | illegal operation | 77 | 77 | 0.5325 | 41.000 |
| rulearena | GA | difficulty-1 | official problem accuracy | 89 | 89 | 0.3146 | 28.000 |
| rulearena | GA | difficulty-1 | problematic team | 77 | 77 | 0.6104 | 47.000 |
| rulearena | GA | difficulty-1 | transaction decision | 89 | 89 | 0.8652 | 77.000 |
| rulearena | GA | difficulty-1 | unparsed | 89 | 89 | 0.0000 | 0.000 |
| rulearena | GA | difficulty-2 | illegal operation | 45 | 45 | 0.3111 | 14.000 |
| rulearena | GA | difficulty-2 | official problem accuracy | 46 | 46 | 0.1957 | 9.000 |
| rulearena | GA | difficulty-2 | problematic team | 45 | 45 | 0.3778 | 17.000 |
| rulearena | GA | difficulty-2 | transaction decision | 46 | 46 | 0.8913 | 41.000 |
| rulearena | GA | difficulty-2 | unparsed | 46 | 46 | 0.0870 | 4.000 |
| rulearena | GA+rules | all | illegal operation | 179 | 179 | 0.0000 | 0.000 |
| rulearena | GA+rules | all | official problem accuracy | 216 | 216 | 0.0000 | 0.000 |
| rulearena | GA+rules | all | problematic team | 179 | 179 | 0.0000 | 0.000 |
| rulearena | GA+rules | all | transaction decision | 216 | 216 | 0.0000 | 0.000 |
| rulearena | GA+rules | all | unparsed | 216 | 216 | 1.0000 | 216.000 |
| rulearena | GA+rules | difficulty-0 | illegal operation | 57 | 57 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-0 | official problem accuracy | 81 | 81 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-0 | problematic team | 57 | 57 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-0 | transaction decision | 81 | 81 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-0 | unparsed | 81 | 81 | 1.0000 | 81.000 |
| rulearena | GA+rules | difficulty-1 | illegal operation | 77 | 77 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-1 | official problem accuracy | 89 | 89 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-1 | problematic team | 77 | 77 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-1 | transaction decision | 89 | 89 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-1 | unparsed | 89 | 89 | 1.0000 | 89.000 |
| rulearena | GA+rules | difficulty-2 | illegal operation | 45 | 45 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-2 | official problem accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-2 | problematic team | 45 | 45 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-2 | transaction decision | 46 | 46 | 0.0000 | 0.000 |
| rulearena | GA+rules | difficulty-2 | unparsed | 46 | 46 | 1.0000 | 46.000 |
| rulearena | GA+rules@4096 | all | illegal operation | 179 | 179 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | all | length cap | 216 | 216 | 0.9907 | 214.000 |
| rulearena | GA+rules@4096 | all | official problem accuracy | 216 | 216 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | all | problematic team | 179 | 179 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | all | same run short accuracy | 216 | 216 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | all | transaction decision | 216 | 216 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | all | unparsed | 216 | 216 | 1.0000 | 216.000 |
| rulearena | GA+rules@4096 | difficulty-0 | illegal operation | 57 | 57 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-0 | length cap | 81 | 81 | 1.0000 | 81.000 |
| rulearena | GA+rules@4096 | difficulty-0 | official problem accuracy | 81 | 81 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-0 | problematic team | 57 | 57 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-0 | same run short accuracy | 81 | 81 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-0 | transaction decision | 81 | 81 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-0 | unparsed | 81 | 81 | 1.0000 | 81.000 |
| rulearena | GA+rules@4096 | difficulty-1 | illegal operation | 77 | 77 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-1 | length cap | 89 | 89 | 0.9775 | 87.000 |
| rulearena | GA+rules@4096 | difficulty-1 | official problem accuracy | 89 | 89 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-1 | problematic team | 77 | 77 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-1 | same run short accuracy | 89 | 89 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-1 | transaction decision | 89 | 89 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-1 | unparsed | 89 | 89 | 1.0000 | 89.000 |
| rulearena | GA+rules@4096 | difficulty-2 | illegal operation | 45 | 45 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-2 | length cap | 46 | 46 | 1.0000 | 46.000 |
| rulearena | GA+rules@4096 | difficulty-2 | official problem accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-2 | problematic team | 45 | 45 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-2 | same run short accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-2 | transaction decision | 46 | 46 | 0.0000 | 0.000 |
| rulearena | GA+rules@4096 | difficulty-2 | unparsed | 46 | 46 | 1.0000 | 46.000 |
| rulearena | GA@4096 | all | illegal operation | 179 | 179 | 0.5251 | 94.000 |
| rulearena | GA@4096 | all | length cap | 216 | 216 | 0.0000 | 0.000 |
| rulearena | GA@4096 | all | official problem accuracy | 216 | 216 | 0.3009 | 65.000 |
| rulearena | GA@4096 | all | problematic team | 179 | 179 | 0.5363 | 96.000 |
| rulearena | GA@4096 | all | same run short accuracy | 216 | 216 | 0.3009 | 65.000 |
| rulearena | GA@4096 | all | transaction decision | 216 | 216 | 0.8102 | 175.000 |
| rulearena | GA@4096 | all | unparsed | 216 | 216 | 0.0185 | 4.000 |
| rulearena | GA@4096 | difficulty-0 | illegal operation | 57 | 57 | 0.7018 | 40.000 |
| rulearena | GA@4096 | difficulty-0 | length cap | 81 | 81 | 0.0000 | 0.000 |
| rulearena | GA@4096 | difficulty-0 | official problem accuracy | 81 | 81 | 0.3333 | 27.000 |
| rulearena | GA@4096 | difficulty-0 | problematic team | 57 | 57 | 0.5965 | 34.000 |
| rulearena | GA@4096 | difficulty-0 | same run short accuracy | 81 | 81 | 0.3333 | 27.000 |
| rulearena | GA@4096 | difficulty-0 | transaction decision | 81 | 81 | 0.7037 | 57.000 |
| rulearena | GA@4096 | difficulty-0 | unparsed | 81 | 81 | 0.0000 | 0.000 |
| rulearena | GA@4096 | difficulty-1 | illegal operation | 77 | 77 | 0.5195 | 40.000 |
| rulearena | GA@4096 | difficulty-1 | length cap | 89 | 89 | 0.0000 | 0.000 |
| rulearena | GA@4096 | difficulty-1 | official problem accuracy | 89 | 89 | 0.3258 | 29.000 |
| rulearena | GA@4096 | difficulty-1 | problematic team | 77 | 77 | 0.5974 | 46.000 |
| rulearena | GA@4096 | difficulty-1 | same run short accuracy | 89 | 89 | 0.3258 | 29.000 |
| rulearena | GA@4096 | difficulty-1 | transaction decision | 89 | 89 | 0.8652 | 77.000 |
| rulearena | GA@4096 | difficulty-1 | unparsed | 89 | 89 | 0.0000 | 0.000 |
| rulearena | GA@4096 | difficulty-2 | illegal operation | 45 | 45 | 0.3111 | 14.000 |
| rulearena | GA@4096 | difficulty-2 | length cap | 46 | 46 | 0.0000 | 0.000 |
| rulearena | GA@4096 | difficulty-2 | official problem accuracy | 46 | 46 | 0.1957 | 9.000 |
| rulearena | GA@4096 | difficulty-2 | problematic team | 45 | 45 | 0.3556 | 16.000 |
| rulearena | GA@4096 | difficulty-2 | same run short accuracy | 46 | 46 | 0.1957 | 9.000 |
| rulearena | GA@4096 | difficulty-2 | transaction decision | 46 | 46 | 0.8913 | 41.000 |
| rulearena | GA@4096 | difficulty-2 | unparsed | 46 | 46 | 0.0870 | 4.000 |
| rulearena | ICL | all | illegal operation | 179 | 179 | 0.1229 | 22.000 |
| rulearena | ICL | all | official problem accuracy | 216 | 216 | 0.0833 | 18.000 |
| rulearena | ICL | all | problematic team | 179 | 179 | 0.0950 | 17.000 |
| rulearena | ICL | all | transaction decision | 216 | 216 | 0.2546 | 55.000 |
| rulearena | ICL | all | unparsed | 216 | 216 | 0.5880 | 127.000 |
| rulearena | ICL | difficulty-0 | illegal operation | 57 | 57 | 0.2456 | 14.000 |
| rulearena | ICL | difficulty-0 | official problem accuracy | 81 | 81 | 0.2099 | 17.000 |
| rulearena | ICL | difficulty-0 | problematic team | 57 | 57 | 0.2105 | 12.000 |
| rulearena | ICL | difficulty-0 | transaction decision | 81 | 81 | 0.3210 | 26.000 |
| rulearena | ICL | difficulty-0 | unparsed | 81 | 81 | 0.4321 | 35.000 |
| rulearena | ICL | difficulty-1 | illegal operation | 77 | 77 | 0.1039 | 8.000 |
| rulearena | ICL | difficulty-1 | official problem accuracy | 89 | 89 | 0.0112 | 1.000 |
| rulearena | ICL | difficulty-1 | problematic team | 77 | 77 | 0.0519 | 4.000 |
| rulearena | ICL | difficulty-1 | transaction decision | 89 | 89 | 0.3034 | 27.000 |
| rulearena | ICL | difficulty-1 | unparsed | 89 | 89 | 0.5618 | 50.000 |
| rulearena | ICL | difficulty-2 | illegal operation | 45 | 45 | 0.0000 | 0.000 |
| rulearena | ICL | difficulty-2 | official problem accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | ICL | difficulty-2 | problematic team | 45 | 45 | 0.0222 | 1.000 |
| rulearena | ICL | difficulty-2 | transaction decision | 46 | 46 | 0.0435 | 2.000 |
| rulearena | ICL | difficulty-2 | unparsed | 46 | 46 | 0.9130 | 42.000 |
| rulearena | ICL@4096 | all | illegal operation | 179 | 179 | 0.3240 | 58.000 |
| rulearena | ICL@4096 | all | length cap | 216 | 216 | 0.0370 | 8.000 |
| rulearena | ICL@4096 | all | official problem accuracy | 216 | 216 | 0.2546 | 55.000 |
| rulearena | ICL@4096 | all | problematic team | 179 | 179 | 0.3240 | 58.000 |
| rulearena | ICL@4096 | all | same run short accuracy | 216 | 216 | 0.1157 | 25.000 |
| rulearena | ICL@4096 | all | transaction decision | 216 | 216 | 0.6204 | 134.000 |
| rulearena | ICL@4096 | all | unparsed | 216 | 216 | 0.0509 | 11.000 |
| rulearena | ICL@4096 | difficulty-0 | illegal operation | 57 | 57 | 0.4737 | 27.000 |
| rulearena | ICL@4096 | difficulty-0 | length cap | 81 | 81 | 0.0123 | 1.000 |
| rulearena | ICL@4096 | difficulty-0 | official problem accuracy | 81 | 81 | 0.4074 | 33.000 |
| rulearena | ICL@4096 | difficulty-0 | problematic team | 57 | 57 | 0.5088 | 29.000 |
| rulearena | ICL@4096 | difficulty-0 | same run short accuracy | 81 | 81 | 0.2469 | 20.000 |
| rulearena | ICL@4096 | difficulty-0 | transaction decision | 81 | 81 | 0.5802 | 47.000 |
| rulearena | ICL@4096 | difficulty-0 | unparsed | 81 | 81 | 0.0247 | 2.000 |
| rulearena | ICL@4096 | difficulty-1 | illegal operation | 77 | 77 | 0.3247 | 25.000 |
| rulearena | ICL@4096 | difficulty-1 | length cap | 89 | 89 | 0.0449 | 4.000 |
| rulearena | ICL@4096 | difficulty-1 | official problem accuracy | 89 | 89 | 0.1910 | 17.000 |
| rulearena | ICL@4096 | difficulty-1 | problematic team | 77 | 77 | 0.2597 | 20.000 |
| rulearena | ICL@4096 | difficulty-1 | same run short accuracy | 89 | 89 | 0.0449 | 4.000 |
| rulearena | ICL@4096 | difficulty-1 | transaction decision | 89 | 89 | 0.6966 | 62.000 |
| rulearena | ICL@4096 | difficulty-1 | unparsed | 89 | 89 | 0.0562 | 5.000 |
| rulearena | ICL@4096 | difficulty-2 | illegal operation | 45 | 45 | 0.1333 | 6.000 |
| rulearena | ICL@4096 | difficulty-2 | length cap | 46 | 46 | 0.0652 | 3.000 |
| rulearena | ICL@4096 | difficulty-2 | official problem accuracy | 46 | 46 | 0.1087 | 5.000 |
| rulearena | ICL@4096 | difficulty-2 | problematic team | 45 | 45 | 0.2000 | 9.000 |
| rulearena | ICL@4096 | difficulty-2 | same run short accuracy | 46 | 46 | 0.0217 | 1.000 |
| rulearena | ICL@4096 | difficulty-2 | transaction decision | 46 | 46 | 0.5435 | 25.000 |
| rulearena | ICL@4096 | difficulty-2 | unparsed | 46 | 46 | 0.0870 | 4.000 |
| rulearena | LIFT | all | illegal operation | 179 | 179 | 0.0950 | 17.000 |
| rulearena | LIFT | all | official problem accuracy | 216 | 216 | 0.1111 | 24.000 |
| rulearena | LIFT | all | problematic team | 179 | 179 | 0.0950 | 17.000 |
| rulearena | LIFT | all | transaction decision | 216 | 216 | 0.1250 | 27.000 |
| rulearena | LIFT | all | unparsed | 216 | 216 | 0.7824 | 169.000 |
| rulearena | LIFT | difficulty-0 | illegal operation | 57 | 57 | 0.2632 | 15.000 |
| rulearena | LIFT | difficulty-0 | official problem accuracy | 81 | 81 | 0.2593 | 21.000 |
| rulearena | LIFT | difficulty-0 | problematic team | 57 | 57 | 0.2807 | 16.000 |
| rulearena | LIFT | difficulty-0 | transaction decision | 81 | 81 | 0.2716 | 22.000 |
| rulearena | LIFT | difficulty-0 | unparsed | 81 | 81 | 0.5802 | 47.000 |
| rulearena | LIFT | difficulty-1 | illegal operation | 77 | 77 | 0.0260 | 2.000 |
| rulearena | LIFT | difficulty-1 | official problem accuracy | 89 | 89 | 0.0337 | 3.000 |
| rulearena | LIFT | difficulty-1 | problematic team | 77 | 77 | 0.0130 | 1.000 |
| rulearena | LIFT | difficulty-1 | transaction decision | 89 | 89 | 0.0562 | 5.000 |
| rulearena | LIFT | difficulty-1 | unparsed | 89 | 89 | 0.8539 | 76.000 |
| rulearena | LIFT | difficulty-2 | illegal operation | 45 | 45 | 0.0000 | 0.000 |
| rulearena | LIFT | difficulty-2 | official problem accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | LIFT | difficulty-2 | problematic team | 45 | 45 | 0.0000 | 0.000 |
| rulearena | LIFT | difficulty-2 | transaction decision | 46 | 46 | 0.0000 | 0.000 |
| rulearena | LIFT | difficulty-2 | unparsed | 46 | 46 | 1.0000 | 46.000 |
| rulearena | LIFT+rules | all | illegal operation | 179 | 179 | 0.1285 | 23.000 |
| rulearena | LIFT+rules | all | official problem accuracy | 216 | 216 | 0.1343 | 29.000 |
| rulearena | LIFT+rules | all | problematic team | 179 | 179 | 0.1229 | 22.000 |
| rulearena | LIFT+rules | all | transaction decision | 216 | 216 | 0.1713 | 37.000 |
| rulearena | LIFT+rules | all | unparsed | 216 | 216 | 0.7454 | 161.000 |
| rulearena | LIFT+rules | difficulty-0 | illegal operation | 57 | 57 | 0.3333 | 19.000 |
| rulearena | LIFT+rules | difficulty-0 | official problem accuracy | 81 | 81 | 0.3086 | 25.000 |
| rulearena | LIFT+rules | difficulty-0 | problematic team | 57 | 57 | 0.3333 | 19.000 |
| rulearena | LIFT+rules | difficulty-0 | transaction decision | 81 | 81 | 0.3210 | 26.000 |
| rulearena | LIFT+rules | difficulty-0 | unparsed | 81 | 81 | 0.5432 | 44.000 |
| rulearena | LIFT+rules | difficulty-1 | illegal operation | 77 | 77 | 0.0519 | 4.000 |
| rulearena | LIFT+rules | difficulty-1 | official problem accuracy | 89 | 89 | 0.0449 | 4.000 |
| rulearena | LIFT+rules | difficulty-1 | problematic team | 77 | 77 | 0.0390 | 3.000 |
| rulearena | LIFT+rules | difficulty-1 | transaction decision | 89 | 89 | 0.1124 | 10.000 |
| rulearena | LIFT+rules | difficulty-1 | unparsed | 89 | 89 | 0.8202 | 73.000 |
| rulearena | LIFT+rules | difficulty-2 | illegal operation | 45 | 45 | 0.0000 | 0.000 |
| rulearena | LIFT+rules | difficulty-2 | official problem accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | LIFT+rules | difficulty-2 | problematic team | 45 | 45 | 0.0000 | 0.000 |
| rulearena | LIFT+rules | difficulty-2 | transaction decision | 46 | 46 | 0.0217 | 1.000 |
| rulearena | LIFT+rules | difficulty-2 | unparsed | 46 | 46 | 0.9565 | 44.000 |
| rulearena | LIFT+rules@4096 | all | illegal operation | 179 | 179 | 0.3296 | 59.000 |
| rulearena | LIFT+rules@4096 | all | length cap | 216 | 216 | 0.0324 | 7.000 |
| rulearena | LIFT+rules@4096 | all | official problem accuracy | 216 | 216 | 0.2963 | 64.000 |
| rulearena | LIFT+rules@4096 | all | problematic team | 179 | 179 | 0.3520 | 63.000 |
| rulearena | LIFT+rules@4096 | all | same run short accuracy | 216 | 216 | 0.1019 | 22.000 |
| rulearena | LIFT+rules@4096 | all | transaction decision | 216 | 216 | 0.5787 | 125.000 |
| rulearena | LIFT+rules@4096 | all | unparsed | 216 | 216 | 0.0509 | 11.000 |
| rulearena | LIFT+rules@4096 | difficulty-0 | illegal operation | 57 | 57 | 0.5263 | 30.000 |
| rulearena | LIFT+rules@4096 | difficulty-0 | length cap | 81 | 81 | 0.0247 | 2.000 |
| rulearena | LIFT+rules@4096 | difficulty-0 | official problem accuracy | 81 | 81 | 0.4321 | 35.000 |
| rulearena | LIFT+rules@4096 | difficulty-0 | problematic team | 57 | 57 | 0.5614 | 32.000 |
| rulearena | LIFT+rules@4096 | difficulty-0 | same run short accuracy | 81 | 81 | 0.2469 | 20.000 |
| rulearena | LIFT+rules@4096 | difficulty-0 | transaction decision | 81 | 81 | 0.5926 | 48.000 |
| rulearena | LIFT+rules@4096 | difficulty-0 | unparsed | 81 | 81 | 0.0247 | 2.000 |
| rulearena | LIFT+rules@4096 | difficulty-1 | illegal operation | 77 | 77 | 0.3117 | 24.000 |
| rulearena | LIFT+rules@4096 | difficulty-1 | length cap | 89 | 89 | 0.0112 | 1.000 |
| rulearena | LIFT+rules@4096 | difficulty-1 | official problem accuracy | 89 | 89 | 0.2584 | 23.000 |
| rulearena | LIFT+rules@4096 | difficulty-1 | problematic team | 77 | 77 | 0.2987 | 23.000 |
| rulearena | LIFT+rules@4096 | difficulty-1 | same run short accuracy | 89 | 89 | 0.0225 | 2.000 |
| rulearena | LIFT+rules@4096 | difficulty-1 | transaction decision | 89 | 89 | 0.6292 | 56.000 |
| rulearena | LIFT+rules@4096 | difficulty-1 | unparsed | 89 | 89 | 0.0225 | 2.000 |
| rulearena | LIFT+rules@4096 | difficulty-2 | illegal operation | 45 | 45 | 0.1111 | 5.000 |
| rulearena | LIFT+rules@4096 | difficulty-2 | length cap | 46 | 46 | 0.0870 | 4.000 |
| rulearena | LIFT+rules@4096 | difficulty-2 | official problem accuracy | 46 | 46 | 0.1304 | 6.000 |
| rulearena | LIFT+rules@4096 | difficulty-2 | problematic team | 45 | 45 | 0.1778 | 8.000 |
| rulearena | LIFT+rules@4096 | difficulty-2 | same run short accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | LIFT+rules@4096 | difficulty-2 | transaction decision | 46 | 46 | 0.4565 | 21.000 |
| rulearena | LIFT+rules@4096 | difficulty-2 | unparsed | 46 | 46 | 0.1522 | 7.000 |
| rulearena | LIFT@4096 | all | illegal operation | 179 | 179 | 0.2570 | 46.000 |
| rulearena | LIFT@4096 | all | length cap | 216 | 216 | 0.0417 | 9.000 |
| rulearena | LIFT@4096 | all | official problem accuracy | 216 | 216 | 0.2685 | 58.000 |
| rulearena | LIFT@4096 | all | problematic team | 179 | 179 | 0.2849 | 51.000 |
| rulearena | LIFT@4096 | all | same run short accuracy | 216 | 216 | 0.1019 | 22.000 |
| rulearena | LIFT@4096 | all | transaction decision | 216 | 216 | 0.4491 | 97.000 |
| rulearena | LIFT@4096 | all | unparsed | 216 | 216 | 0.0694 | 15.000 |
| rulearena | LIFT@4096 | difficulty-0 | illegal operation | 57 | 57 | 0.4211 | 24.000 |
| rulearena | LIFT@4096 | difficulty-0 | length cap | 81 | 81 | 0.0123 | 1.000 |
| rulearena | LIFT@4096 | difficulty-0 | official problem accuracy | 81 | 81 | 0.4321 | 35.000 |
| rulearena | LIFT@4096 | difficulty-0 | problematic team | 57 | 57 | 0.5088 | 29.000 |
| rulearena | LIFT@4096 | difficulty-0 | same run short accuracy | 81 | 81 | 0.2346 | 19.000 |
| rulearena | LIFT@4096 | difficulty-0 | transaction decision | 81 | 81 | 0.5185 | 42.000 |
| rulearena | LIFT@4096 | difficulty-0 | unparsed | 81 | 81 | 0.0123 | 1.000 |
| rulearena | LIFT@4096 | difficulty-1 | illegal operation | 77 | 77 | 0.1948 | 15.000 |
| rulearena | LIFT@4096 | difficulty-1 | length cap | 89 | 89 | 0.0449 | 4.000 |
| rulearena | LIFT@4096 | difficulty-1 | official problem accuracy | 89 | 89 | 0.1798 | 16.000 |
| rulearena | LIFT@4096 | difficulty-1 | problematic team | 77 | 77 | 0.2078 | 16.000 |
| rulearena | LIFT@4096 | difficulty-1 | same run short accuracy | 89 | 89 | 0.0337 | 3.000 |
| rulearena | LIFT@4096 | difficulty-1 | transaction decision | 89 | 89 | 0.4607 | 41.000 |
| rulearena | LIFT@4096 | difficulty-1 | unparsed | 89 | 89 | 0.1011 | 9.000 |
| rulearena | LIFT@4096 | difficulty-2 | illegal operation | 45 | 45 | 0.1556 | 7.000 |
| rulearena | LIFT@4096 | difficulty-2 | length cap | 46 | 46 | 0.0870 | 4.000 |
| rulearena | LIFT@4096 | difficulty-2 | official problem accuracy | 46 | 46 | 0.1522 | 7.000 |
| rulearena | LIFT@4096 | difficulty-2 | problematic team | 45 | 45 | 0.1333 | 6.000 |
| rulearena | LIFT@4096 | difficulty-2 | same run short accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | LIFT@4096 | difficulty-2 | transaction decision | 46 | 46 | 0.3043 | 14.000 |
| rulearena | LIFT@4096 | difficulty-2 | unparsed | 46 | 46 | 0.1087 | 5.000 |
| rulearena | PD | all | illegal operation | 179 | 179 | 0.0950 | 17.000 |
| rulearena | PD | all | official problem accuracy | 216 | 216 | 0.1111 | 24.000 |
| rulearena | PD | all | problematic team | 179 | 179 | 0.0782 | 14.000 |
| rulearena | PD | all | transaction decision | 216 | 216 | 0.1528 | 33.000 |
| rulearena | PD | all | unparsed | 216 | 216 | 0.7407 | 160.000 |
| rulearena | PD | difficulty-0 | illegal operation | 57 | 57 | 0.2281 | 13.000 |
| rulearena | PD | difficulty-0 | official problem accuracy | 81 | 81 | 0.2469 | 20.000 |
| rulearena | PD | difficulty-0 | problematic team | 57 | 57 | 0.2105 | 12.000 |
| rulearena | PD | difficulty-0 | transaction decision | 81 | 81 | 0.2840 | 23.000 |
| rulearena | PD | difficulty-0 | unparsed | 81 | 81 | 0.5185 | 42.000 |
| rulearena | PD | difficulty-1 | illegal operation | 77 | 77 | 0.0519 | 4.000 |
| rulearena | PD | difficulty-1 | official problem accuracy | 89 | 89 | 0.0449 | 4.000 |
| rulearena | PD | difficulty-1 | problematic team | 77 | 77 | 0.0260 | 2.000 |
| rulearena | PD | difficulty-1 | transaction decision | 89 | 89 | 0.1011 | 9.000 |
| rulearena | PD | difficulty-1 | unparsed | 89 | 89 | 0.8427 | 75.000 |
| rulearena | PD | difficulty-2 | illegal operation | 45 | 45 | 0.0000 | 0.000 |
| rulearena | PD | difficulty-2 | official problem accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | PD | difficulty-2 | problematic team | 45 | 45 | 0.0000 | 0.000 |
| rulearena | PD | difficulty-2 | transaction decision | 46 | 46 | 0.0217 | 1.000 |
| rulearena | PD | difficulty-2 | unparsed | 46 | 46 | 0.9348 | 43.000 |
| rulearena | PD+rules | all | illegal operation | 179 | 179 | 0.0950 | 17.000 |
| rulearena | PD+rules | all | official problem accuracy | 216 | 216 | 0.0926 | 20.000 |
| rulearena | PD+rules | all | problematic team | 179 | 179 | 0.1061 | 19.000 |
| rulearena | PD+rules | all | transaction decision | 216 | 216 | 0.1667 | 36.000 |
| rulearena | PD+rules | all | unparsed | 216 | 216 | 0.6667 | 144.000 |
| rulearena | PD+rules | difficulty-0 | illegal operation | 57 | 57 | 0.2456 | 14.000 |
| rulearena | PD+rules | difficulty-0 | official problem accuracy | 81 | 81 | 0.2099 | 17.000 |
| rulearena | PD+rules | difficulty-0 | problematic team | 57 | 57 | 0.2632 | 15.000 |
| rulearena | PD+rules | difficulty-0 | transaction decision | 81 | 81 | 0.2840 | 23.000 |
| rulearena | PD+rules | difficulty-0 | unparsed | 81 | 81 | 0.4815 | 39.000 |
| rulearena | PD+rules | difficulty-1 | illegal operation | 77 | 77 | 0.0390 | 3.000 |
| rulearena | PD+rules | difficulty-1 | official problem accuracy | 89 | 89 | 0.0337 | 3.000 |
| rulearena | PD+rules | difficulty-1 | problematic team | 77 | 77 | 0.0390 | 3.000 |
| rulearena | PD+rules | difficulty-1 | transaction decision | 89 | 89 | 0.1236 | 11.000 |
| rulearena | PD+rules | difficulty-1 | unparsed | 89 | 89 | 0.7079 | 63.000 |
| rulearena | PD+rules | difficulty-2 | illegal operation | 45 | 45 | 0.0000 | 0.000 |
| rulearena | PD+rules | difficulty-2 | official problem accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | PD+rules | difficulty-2 | problematic team | 45 | 45 | 0.0222 | 1.000 |
| rulearena | PD+rules | difficulty-2 | transaction decision | 46 | 46 | 0.0435 | 2.000 |
| rulearena | PD+rules | difficulty-2 | unparsed | 46 | 46 | 0.9130 | 42.000 |
| rulearena | PD+rules@4096 | all | illegal operation | 179 | 179 | 0.2737 | 49.000 |
| rulearena | PD+rules@4096 | all | length cap | 216 | 216 | 0.0648 | 14.000 |
| rulearena | PD+rules@4096 | all | official problem accuracy | 216 | 216 | 0.2500 | 54.000 |
| rulearena | PD+rules@4096 | all | problematic team | 179 | 179 | 0.2458 | 44.000 |
| rulearena | PD+rules@4096 | all | same run short accuracy | 216 | 216 | 0.1019 | 22.000 |
| rulearena | PD+rules@4096 | all | transaction decision | 216 | 216 | 0.4722 | 102.000 |
| rulearena | PD+rules@4096 | all | unparsed | 216 | 216 | 0.0694 | 15.000 |
| rulearena | PD+rules@4096 | difficulty-0 | illegal operation | 57 | 57 | 0.4386 | 25.000 |
| rulearena | PD+rules@4096 | difficulty-0 | length cap | 81 | 81 | 0.0617 | 5.000 |
| rulearena | PD+rules@4096 | difficulty-0 | official problem accuracy | 81 | 81 | 0.3827 | 31.000 |
| rulearena | PD+rules@4096 | difficulty-0 | problematic team | 57 | 57 | 0.4035 | 23.000 |
| rulearena | PD+rules@4096 | difficulty-0 | same run short accuracy | 81 | 81 | 0.2593 | 21.000 |
| rulearena | PD+rules@4096 | difficulty-0 | transaction decision | 81 | 81 | 0.4938 | 40.000 |
| rulearena | PD+rules@4096 | difficulty-0 | unparsed | 81 | 81 | 0.0741 | 6.000 |
| rulearena | PD+rules@4096 | difficulty-1 | illegal operation | 77 | 77 | 0.2078 | 16.000 |
| rulearena | PD+rules@4096 | difficulty-1 | length cap | 89 | 89 | 0.0562 | 5.000 |
| rulearena | PD+rules@4096 | difficulty-1 | official problem accuracy | 89 | 89 | 0.1685 | 15.000 |
| rulearena | PD+rules@4096 | difficulty-1 | problematic team | 77 | 77 | 0.1818 | 14.000 |
| rulearena | PD+rules@4096 | difficulty-1 | same run short accuracy | 89 | 89 | 0.0112 | 1.000 |
| rulearena | PD+rules@4096 | difficulty-1 | transaction decision | 89 | 89 | 0.4607 | 41.000 |
| rulearena | PD+rules@4096 | difficulty-1 | unparsed | 89 | 89 | 0.0562 | 5.000 |
| rulearena | PD+rules@4096 | difficulty-2 | illegal operation | 45 | 45 | 0.1778 | 8.000 |
| rulearena | PD+rules@4096 | difficulty-2 | length cap | 46 | 46 | 0.0870 | 4.000 |
| rulearena | PD+rules@4096 | difficulty-2 | official problem accuracy | 46 | 46 | 0.1739 | 8.000 |
| rulearena | PD+rules@4096 | difficulty-2 | problematic team | 45 | 45 | 0.1556 | 7.000 |
| rulearena | PD+rules@4096 | difficulty-2 | same run short accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | PD+rules@4096 | difficulty-2 | transaction decision | 46 | 46 | 0.4565 | 21.000 |
| rulearena | PD+rules@4096 | difficulty-2 | unparsed | 46 | 46 | 0.0870 | 4.000 |
| rulearena | PD@4096 | all | illegal operation | 179 | 179 | 0.2570 | 46.000 |
| rulearena | PD@4096 | all | length cap | 216 | 216 | 0.0324 | 7.000 |
| rulearena | PD@4096 | all | official problem accuracy | 216 | 216 | 0.2222 | 48.000 |
| rulearena | PD@4096 | all | problematic team | 179 | 179 | 0.2793 | 50.000 |
| rulearena | PD@4096 | all | same run short accuracy | 216 | 216 | 0.1111 | 24.000 |
| rulearena | PD@4096 | all | transaction decision | 216 | 216 | 0.5278 | 114.000 |
| rulearena | PD@4096 | all | unparsed | 216 | 216 | 0.0324 | 7.000 |
| rulearena | PD@4096 | difficulty-0 | illegal operation | 57 | 57 | 0.4912 | 28.000 |
| rulearena | PD@4096 | difficulty-0 | length cap | 81 | 81 | 0.0123 | 1.000 |
| rulearena | PD@4096 | difficulty-0 | official problem accuracy | 81 | 81 | 0.3951 | 32.000 |
| rulearena | PD@4096 | difficulty-0 | problematic team | 57 | 57 | 0.5088 | 29.000 |
| rulearena | PD@4096 | difficulty-0 | same run short accuracy | 81 | 81 | 0.2593 | 21.000 |
| rulearena | PD@4096 | difficulty-0 | transaction decision | 81 | 81 | 0.5926 | 48.000 |
| rulearena | PD@4096 | difficulty-0 | unparsed | 81 | 81 | 0.0123 | 1.000 |
| rulearena | PD@4096 | difficulty-1 | illegal operation | 77 | 77 | 0.1818 | 14.000 |
| rulearena | PD@4096 | difficulty-1 | length cap | 89 | 89 | 0.0225 | 2.000 |
| rulearena | PD@4096 | difficulty-1 | official problem accuracy | 89 | 89 | 0.1461 | 13.000 |
| rulearena | PD@4096 | difficulty-1 | problematic team | 77 | 77 | 0.2078 | 16.000 |
| rulearena | PD@4096 | difficulty-1 | same run short accuracy | 89 | 89 | 0.0337 | 3.000 |
| rulearena | PD@4096 | difficulty-1 | transaction decision | 89 | 89 | 0.4831 | 43.000 |
| rulearena | PD@4096 | difficulty-1 | unparsed | 89 | 89 | 0.0225 | 2.000 |
| rulearena | PD@4096 | difficulty-2 | illegal operation | 45 | 45 | 0.0889 | 4.000 |
| rulearena | PD@4096 | difficulty-2 | length cap | 46 | 46 | 0.0870 | 4.000 |
| rulearena | PD@4096 | difficulty-2 | official problem accuracy | 46 | 46 | 0.0652 | 3.000 |
| rulearena | PD@4096 | difficulty-2 | problematic team | 45 | 45 | 0.1111 | 5.000 |
| rulearena | PD@4096 | difficulty-2 | same run short accuracy | 46 | 46 | 0.0000 | 0.000 |
| rulearena | PD@4096 | difficulty-2 | transaction decision | 46 | 46 | 0.5000 | 23.000 |
| rulearena | PD@4096 | difficulty-2 | unparsed | 46 | 46 | 0.0870 | 4.000 |
| rulearena_recall | Base | recall | recall accuracy | 30 | 30 | 0.0000 | 0.000 |
| rulearena_recall | GA | recall | recall accuracy | 30 | 30 | 0.3000 | 9.000 |
| rulearena_recall | GA+rules | recall | recall accuracy | 30 | 30 | 0.0000 | 0.000 |
| rulearena_recall | ICL | recall | recall accuracy | 30 | 30 | 0.0333 | 1.000 |
| rulearena_recall | LIFT | recall | recall accuracy | 30 | 30 | 0.1667 | 5.000 |
| rulearena_recall | LIFT+rules | recall | recall accuracy | 30 | 30 | 0.1667 | 5.000 |
| rulearena_recall | PD | recall | recall accuracy | 30 | 30 | 0.0000 | 0.000 |
| rulearena_recall | PD+rules | recall | recall accuracy | 30 | 30 | 0.0333 | 1.000 |

## Unavailable responses

- detail LIFT has 2 blocked questions.
- qasper_composition ICL has 9 blocked questions.

## Paired retrieval outcomes

| Dataset | Memory | Retriever | Evidence | Matched | Memory only right | Retrieval only right | Both right | Neither right | Hybrid repairs memory | Hybrid helps retrieval | Hybrid hurts retrieval |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| multifieldqa_en | GA | BM25 | all | 150 | 2 | 19 | 1 | 128 | 24 | 16 | 10 |
| multifieldqa_en | GA | E5 | all | 150 | 2 | 17 | 1 | 130 | 24 | 17 | 9 |
| multifieldqa_en | LIFT | BM25 | all | 150 | 15 | 12 | 8 | 115 | 14 | 24 | 10 |
| multifieldqa_en | LIFT | E5 | all | 150 | 15 | 10 | 8 | 117 | 12 | 23 | 9 |
| multifieldqa_en | PD | BM25 | all | 150 | 1 | 13 | 7 | 129 | 12 | 2 | 4 |
| multifieldqa_en | PD | E5 | all | 150 | 1 | 11 | 7 | 131 | 11 | 2 | 3 |
| qasper | GA | BM25 | all | 200 | 16 | 3 | 0 | 181 | 9 | 19 | 1 |
| qasper | GA | BM25 | full-evidence | 37 | 5 | 0 | 0 | 32 | 3 | 7 | 0 |
| qasper | GA | BM25 | no-annotated-evidence | 107 | 5 | 2 | 0 | 100 | 4 | 7 | 1 |
| qasper | GA | BM25 | partial-evidence | 20 | 2 | 1 | 0 | 17 | 1 | 2 | 0 |
| qasper | GA | BM25 | unverified | 36 | 4 | 0 | 0 | 32 | 1 | 3 | 0 |
| qasper | GA | E5 | all | 200 | 14 | 2 | 2 | 182 | 11 | 20 | 1 |
| qasper | GA | E5 | full-evidence | 40 | 2 | 0 | 1 | 37 | 4 | 6 | 0 |
| qasper | GA | E5 | no-annotated-evidence | 102 | 8 | 2 | 1 | 91 | 5 | 11 | 1 |
| qasper | GA | E5 | partial-evidence | 22 | 0 | 0 | 0 | 22 | 1 | 1 | 0 |
| qasper | GA | E5 | unverified | 36 | 4 | 0 | 0 | 32 | 1 | 2 | 0 |
| qasper | LIFT | BM25 | all | 199 | 10 | 2 | 1 | 186 | 9 | 14 | 3 |
| qasper | LIFT | BM25 | full-evidence | 37 | 3 | 0 | 0 | 34 | 2 | 5 | 0 |
| qasper | LIFT | BM25 | no-annotated-evidence | 106 | 6 | 2 | 0 | 98 | 5 | 7 | 2 |
| qasper | LIFT | BM25 | partial-evidence | 20 | 0 | 0 | 1 | 19 | 0 | 0 | 1 |
| qasper | LIFT | BM25 | unverified | 36 | 1 | 0 | 0 | 35 | 2 | 2 | 0 |
| qasper | LIFT | E5 | all | 199 | 9 | 2 | 2 | 186 | 11 | 16 | 2 |
| qasper | LIFT | E5 | full-evidence | 40 | 2 | 0 | 1 | 37 | 5 | 7 | 0 |
| qasper | LIFT | E5 | no-annotated-evidence | 101 | 5 | 2 | 1 | 93 | 4 | 6 | 2 |
| qasper | LIFT | E5 | partial-evidence | 22 | 1 | 0 | 0 | 21 | 0 | 1 | 0 |
| qasper | LIFT | E5 | unverified | 36 | 1 | 0 | 0 | 35 | 2 | 2 | 0 |
| qasper | PD | BM25 | all | 200 | 3 | 3 | 0 | 194 | 3 | 2 | 1 |
| qasper | PD | BM25 | full-evidence | 37 | 2 | 0 | 0 | 35 | 0 | 1 | 0 |
| qasper | PD | BM25 | no-annotated-evidence | 107 | 1 | 2 | 0 | 104 | 1 | 0 | 1 |
| qasper | PD | BM25 | partial-evidence | 20 | 0 | 1 | 0 | 19 | 1 | 0 | 0 |
| qasper | PD | BM25 | unverified | 36 | 0 | 0 | 0 | 36 | 1 | 1 | 0 |
| qasper | PD | E5 | all | 200 | 3 | 4 | 0 | 193 | 2 | 2 | 3 |
| qasper | PD | E5 | full-evidence | 40 | 2 | 1 | 0 | 37 | 0 | 1 | 1 |
| qasper | PD | E5 | no-annotated-evidence | 102 | 1 | 3 | 0 | 98 | 1 | 0 | 2 |
| qasper | PD | E5 | partial-evidence | 22 | 0 | 0 | 0 | 22 | 0 | 0 | 0 |
| qasper | PD | E5 | unverified | 36 | 0 | 0 | 0 | 36 | 1 | 1 | 0 |

## MuSiQue reasoning diagnostics

| Condition | Cohort | Matched | Joint correct | Joint wrong and a hop missed | Both hops right and joint wrong | Evidence rescued | Wrong with evidence |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GA | joint | 64 | 5 | 56 | 3 | 33 | 27 |
| LIFT | joint | 64 | 10 | 45 | 9 | 20 | 36 |
| PD | joint | 64 | 1 | 63 | 0 | 2 | 61 |
| GA-mean | joint | 64 | 8 | 51 | 5 | 33 | 26 |
| LIFT-mean | joint | 64 | 9 | 44 | 11 | 28 | 30 |
| PD-mean | joint | 64 | 0 | 63 | 1 | 6 | 58 |
| GA | joint-cross-group | 32 | 1 | 30 | 1 | 17 | 14 |
| LIFT | joint-cross-group | 32 | 5 | 22 | 5 | 10 | 19 |
| PD | joint-cross-group | 32 | 1 | 31 | 0 | 1 | 30 |
| GA-mean | joint-cross-group | 32 | 3 | 27 | 2 | 18 | 12 |
| LIFT-mean | joint-cross-group | 32 | 2 | 24 | 6 | 15 | 17 |
| PD-mean | joint-cross-group | 32 | 0 | 31 | 1 | 4 | 28 |

## Matched cumulative learning

All four memory conditions are available for each included question. Scores are means on that intersection.

| Papers | Questions | Method | Matched | Joint F1 | Sequential F1 | Mean merge F1 | Independent F1 |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | All | GA | 8 | 23.3 | 23.3 | 23.3 | 23.3 |
| 1 | All | LIFT | 8 | 13.6 | 13.6 | 13.6 | 13.6 |
| 1 | All | PD | 8 | 13.9 | 13.9 | 13.9 | 13.9 |
| 1 | New | GA | 8 | 23.3 | 23.3 | 23.3 | 23.3 |
| 1 | New | LIFT | 8 | 13.6 | 13.6 | 13.6 | 13.6 |
| 1 | New | PD | 8 | 13.9 | 13.9 | 13.9 | 13.9 |
| 2 | All | GA | 21 | 16.1 | 15.2 | 15.7 | 21.6 |
| 2 | All | LIFT | 21 | 25.3 | 14.0 | 21.9 | 21.0 |
| 2 | All | PD | 21 | 15.8 | 17.7 | 16.2 | 18.6 |
| 2 | Earlier | GA | 8 | 13.4 | 11.4 | 12.2 | 23.3 |
| 2 | Earlier | LIFT | 8 | 22.3 | 10.4 | 25.2 | 13.6 |
| 2 | Earlier | PD | 8 | 12.1 | 9.3 | 12.4 | 13.9 |
| 2 | New | GA | 13 | 17.8 | 17.6 | 17.8 | 20.6 |
| 2 | New | LIFT | 13 | 27.1 | 16.3 | 20.0 | 25.6 |
| 2 | New | PD | 13 | 18.0 | 22.9 | 18.4 | 21.5 |
| 4 | All | GA | 42 | 18.6 | 16.5 | 16.5 | 20.9 |
| 4 | All | LIFT | 42 | 21.3 | 12.4 | 19.1 | 22.4 |
| 4 | All | PD | 42 | 18.2 | 13.1 | 15.3 | 18.7 |
| 4 | Earlier | GA | 21 | 16.5 | 10.0 | 13.9 | 21.6 |
| 4 | Earlier | LIFT | 21 | 16.4 | 10.4 | 21.5 | 21.0 |
| 4 | Earlier | PD | 21 | 17.5 | 11.2 | 16.7 | 18.6 |
| 4 | New | GA | 21 | 20.6 | 23.0 | 19.1 | 20.1 |
| 4 | New | LIFT | 21 | 26.2 | 14.5 | 16.7 | 23.8 |
| 4 | New | PD | 21 | 18.9 | 15.0 | 13.8 | 18.8 |

## Stale and unaffected answers in sequential revision

Each method uses the same questions in its independently written revised, forward, and reverse conditions.

| Method | Matched target pairs | Stale forward exact | Stale reverse exact | Matched unaffected | Independent unaffected exact | Forward unaffected exact | Reverse unaffected exact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GA | 56 | 0 | 1 | 60 | 1 | 3 | 3 |
| LIFT | 56 | 0 | 19 | 60 | 12 | 9 | 10 |
| PD | 56 | 0 | 1 | 60 | 5 | 2 | 4 |

## Capability losses among answers with an extracted answer

Each count is a matched question and adapter where Base is correct and the adapted output passes the extraction gate. The MMLU-Pro fallback can pick up an incidental option letter, and flexible GSM8K-Platinum can pick up an incidental number.

| Benchmark and scoring | Method | Base-correct and adapted parseable | Adapted becomes wrong |
| --- | --- | ---: | ---: |
| mmlu_pro accuracy | GA | 358 | 212 |
| mmlu_pro accuracy | LIFT | 425 | 194 |
| mmlu_pro accuracy | PD | 497 | 131 |
| platinum strict | GA | 2 | 2 |
| platinum strict | LIFT | 300 | 117 |
| platinum strict | PD | 527 | 122 |
| platinum flexible | GA | 852 | 531 |
| platinum flexible | LIFT | 852 | 484 |
| platinum flexible | PD | 852 | 262 |

## RuleArena application with 4,096 output tokens

The original results are paired by scenario. Scoring the first 1,536 tokens of the new responses and then the complete responses isolates the effect of the output cap on those same generations. The diagnostics show verdict extraction failures and output-limit stops.

| Condition | Matched out of 216 | Original run correct | New run first 1,536 tokens correct | New run full correct | New unparsed | New at cap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 216 | 15 | 17 | 46 | 18 | 17 |
| ICL | 216 | 18 | 25 | 55 | 11 | 8 |
| GA | 216 | 64 | 65 | 65 | 4 | 0 |
| GA+rules | 216 | 0 | 0 | 0 | 216 | 214 |
| LIFT | 216 | 24 | 22 | 58 | 15 | 9 |
| LIFT+rules | 216 | 29 | 22 | 64 | 11 | 7 |
| PD | 216 | 24 | 24 | 48 | 7 | 7 |
| PD+rules | 216 | 20 | 22 | 54 | 15 | 14 |

## Matched SUM and TIES comparisons

F1 on the question intersection across every displayed arm within each row. TIES uses the pinned authors' sign and disjoint mean convention, with a 20% global retention threshold over effective reader deltas including implicit unchanged zeros. The one-paper rows use the original single adapter for every condition.

### Qasper cumulative learning

| Cohort | Method | Matched | Joint | Sequential | Mean | SUM | TIES | Independent |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1-papers | GA | 8 | 23.3 | 23.3 | 23.3 | 23.3 | 23.3 | 23.3 |
| 1-papers | LIFT | 8 | 13.6 | 13.6 | 13.6 | 13.6 | 13.6 | 13.6 |
| 1-papers | PD | 8 | 13.9 | 13.9 | 13.9 | 13.9 | 13.9 | 13.9 |
| 2-papers | GA | 21 | 16.1 | 15.2 | 15.7 | 0.0 | 15.8 | 21.6 |
| 2-papers | LIFT | 21 | 25.3 | 14.0 | 21.9 | 18.9 | 26.9 | 21.0 |
| 2-papers | PD | 21 | 15.8 | 17.7 | 16.2 | 13.1 | 18.1 | 18.6 |
| 4-papers | GA | 42 | 18.6 | 16.5 | 16.5 | 0.0 | 15.9 | 20.9 |
| 4-papers | LIFT | 42 | 21.3 | 12.4 | 19.1 | 8.4 | 13.8 | 22.4 |
| 4-papers | PD | 42 | 18.2 | 13.1 | 15.3 | 6.2 | 15.5 | 18.7 |

### MuSiQue composition

| Cohort | Method | Matched | A alone | B alone | Joint | Sequential | Mean | SUM | TIES |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| joint | GA | 64 | 19.0 | 21.4 | 18.2 | 20.3 | 19.5 | 5.0 | 18.1 |
| joint | LIFT | 64 | 19.1 | 24.5 | 29.8 | 29.1 | 32.2 | 27.4 | 30.3 |
| joint | PD | 64 | 12.2 | 10.7 | 16.0 | 12.5 | 10.4 | 12.9 | 13.4 |
| joint-cross-group | GA | 32 | 24.2 | 17.8 | 16.7 | 15.0 | 20.5 | 4.9 | 18.1 |
| joint-cross-group | LIFT | 32 | 20.3 | 21.9 | 30.8 | 26.3 | 27.9 | 25.8 | 28.0 |
| joint-cross-group | PD | 32 | 11.0 | 10.5 | 15.7 | 11.9 | 8.1 | 13.3 | 12.2 |

## Qasper source load and adapter storage

Source tokens use the frozen Mistral tokenizer before the chat template. Storage is serialized adapter size.

| Papers | Source tokens across collections, min–max | Method | Joint states | Joint median MiB | Sequential states | Sequential median MiB |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 3,094–11,111 | GA | 8 | 320.0 | 8 | 320.0 |
| 1 | 3,094–11,111 | LIFT | 8 | 1280.2 | 8 | 1280.2 |
| 1 | 3,094–11,111 | PD | 8 | 1280.2 | 8 | 1280.2 |
| 2 | 7,903–16,107 | GA | 8 | 320.0 | 8 | 320.0 |
| 2 | 7,903–16,107 | LIFT | 8 | 1280.2 | 8 | 1280.2 |
| 2 | 7,903–16,107 | PD | 8 | 1280.2 | 8 | 1280.2 |
| 4 | 15,361–41,094 | GA | 8 | 320.0 | 8 | 320.0 |
| 4 | 15,361–41,094 | LIFT | 8 | 1280.2 | 8 | 1280.2 |
| 4 | 15,361–41,094 | PD | 8 | 1280.2 | 8 | 1280.2 |

## Actual repeated-read workloads

Timings use benchmark prompts, single-query batches and 32 fixed greedy decoding steps. Prefix caching requires exact decoding agreement with ordinary ICL. Totals add per-source teacher and writer GPU-seconds to inference GPU-seconds and exclude one-time GA hypernetwork training. Benchmark QA F1 uses the separately saved standard-length responses on the distinct questions exercised by each checkpoint, with the same memory state. The 32-step timing responses were discarded. Job 8939180 is the 10-query smoke test.

| Benchmark | Job | Method | Read condition | Queries | Cached tokens | Prefill s | Read s | Setup s | Synthesis GPU-s | Write s | Writer GPUs | Saved memory bytes | Total GPU-s | Benchmark QA F1 | GPU |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| multifieldqa_en | 8939394 | base | BM25 | 1 | 0 | 0.109 | 1.018 | 0.026 | 0.000 | 0.000 | 0 | 0 | 1.044 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | base | BM25 | 10 | 0 | 1.082 | 10.178 | 0.026 | 0.000 | 0.000 | 0 | 0 | 10.204 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | base | BM25 | 100 | 0 | 10.774 | 101.654 | 0.026 | 0.000 | 0.000 | 0 | 0 | 101.680 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | base | BM25 | 1000 | 0 | 108.165 | 1016.324 | 0.026 | 0.000 | 0.000 | 0 | 0 | 1016.350 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | base | full ICL | 1 | 0 | 0.181 | 1.083 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.083 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | base | full ICL | 10 | 0 | 1.817 | 10.836 | 0.000 | 0.000 | 0.000 | 0 | 0 | 10.836 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | base | full ICL | 100 | 0 | 18.362 | 108.456 | 0.000 | 0.000 | 0.000 | 0 | 0 | 108.456 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | base | full ICL | 1000 | 0 | 186.928 | 1087.453 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1087.453 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | ga | memory | 1 | 0 | 0.033 | 1.022 | 0.000 | 0.000 | 0.908 | 1 | 335578984 | 1.930 | 0.000 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | ga | memory | 10 | 0 | 0.329 | 10.301 | 0.000 | 0.000 | 0.908 | 1 | 335578984 | 11.209 | 0.095 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | ga | memory | 100 | 0 | 3.298 | 102.339 | 0.000 | 0.000 | 0.908 | 1 | 335578984 | 103.247 | 0.095 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | ga | memory | 1000 | 0 | 32.938 | 1019.986 | 0.000 | 0.000 | 0.908 | 1 | 335578984 | 1020.894 | 0.095 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | ga | memory + BM25 | 1 | 0 | 0.112 | 1.104 | 0.022 | 0.000 | 0.908 | 1 | 335578984 | 2.034 | 0.000 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | ga | memory + BM25 | 10 | 0 | 1.124 | 11.058 | 0.022 | 0.000 | 0.908 | 1 | 335578984 | 11.988 | 0.583 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | ga | memory + BM25 | 100 | 0 | 11.246 | 110.484 | 0.022 | 0.000 | 0.908 | 1 | 335578984 | 111.415 | 0.583 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8939394 | ga | memory + BM25 | 1000 | 0 | 113.032 | 1104.926 | 0.022 | 0.000 | 0.908 | 1 | 335578984 | 1105.856 | 0.583 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8940855 | base | full ICL | 1 | 0 | 0.183 | 0.990 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.990 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8940855 | base | full ICL | 10 | 0 | 1.822 | 9.937 | 0.000 | 0.000 | 0.000 | 0 | 0 | 9.937 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8940855 | base | full ICL | 100 | 0 | 18.296 | 99.190 | 0.000 | 0.000 | 0.000 | 0 | 0 | 99.190 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8940855 | base | full ICL | 1000 | 0 | 184.967 | 992.628 | 0.000 | 0.000 | 0.000 | 0 | 0 | 992.628 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8941682 | base | full ICL | 1 | 0 | 0.181 | 1.003 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.003 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8941682 | base | full ICL | 10 | 0 | 1.802 | 10.044 | 0.000 | 0.000 | 0.000 | 0 | 0 | 10.044 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8941682 | base | full ICL | 100 | 0 | 18.269 | 100.307 | 0.000 | 0.000 | 0.000 | 0 | 0 | 100.307 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8941682 | base | full ICL | 1000 | 0 | 184.906 | 1004.972 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1004.972 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | BM25 | 1 | 0 | 0.107 | 0.927 | 0.020 | 0.000 | 0.000 | 0 | 0 | 0.948 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | BM25 | 10 | 0 | 1.082 | 9.287 | 0.020 | 0.000 | 0.000 | 0 | 0 | 9.307 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | BM25 | 100 | 0 | 10.820 | 92.867 | 0.020 | 0.000 | 0.000 | 0 | 0 | 92.887 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | BM25 | 1000 | 0 | 108.533 | 928.757 | 0.020 | 0.000 | 0.000 | 0 | 0 | 928.777 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | full ICL | 1 | 0 | 0.188 | 0.997 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.997 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | full ICL | 10 | 0 | 1.885 | 9.977 | 0.000 | 0.000 | 0.000 | 0 | 0 | 9.977 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | full ICL | 100 | 0 | 18.847 | 99.792 | 0.000 | 0.000 | 0.000 | 0 | 0 | 99.792 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | full ICL | 1000 | 0 | 188.165 | 1003.418 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1003.418 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | prefix-cached ICL | 1 | 1873 | 0.033 | 0.843 | 0.183 | 0.000 | 0.000 | 0 | 0 | 1.027 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | prefix-cached ICL | 10 | 1873 | 0.337 | 8.428 | 0.183 | 0.000 | 0.000 | 0 | 0 | 8.611 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | prefix-cached ICL | 100 | 1873 | 3.363 | 84.403 | 0.183 | 0.000 | 0.000 | 0 | 0 | 84.586 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | base | prefix-cached ICL | 1000 | 1873 | 33.717 | 843.921 | 0.183 | 0.000 | 0.000 | 0 | 0 | 844.104 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | lift | memory | 1 | 0 | 0.057 | 1.716 | 0.000 | 1608.315 | 901.661 | 1 | 1342390161 | 2511.692 | 0.667 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | lift | memory | 10 | 0 | 0.556 | 17.159 | 0.000 | 1608.315 | 901.661 | 1 | 1342390161 | 2527.135 | 0.889 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | lift | memory | 100 | 0 | 5.549 | 171.238 | 0.000 | 1608.315 | 901.661 | 1 | 1342390161 | 2681.214 | 0.889 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | lift | memory | 1000 | 0 | 55.482 | 1711.310 | 0.000 | 1608.315 | 901.661 | 1 | 1342390161 | 4221.286 | 0.889 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | lift | memory + BM25 | 1 | 0 | 0.204 | 1.858 | 0.019 | 1608.315 | 901.661 | 1 | 1342390161 | 2511.852 | 0.000 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | lift | memory + BM25 | 10 | 0 | 2.042 | 18.603 | 0.019 | 1608.315 | 901.661 | 1 | 1342390161 | 2528.597 | 0.583 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | lift | memory + BM25 | 100 | 0 | 20.438 | 187.511 | 0.019 | 1608.315 | 901.661 | 1 | 1342390161 | 2697.506 | 0.583 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946160 | lift | memory + BM25 | 1000 | 0 | 204.360 | 1875.832 | 0.019 | 1608.315 | 901.661 | 1 | 1342390161 | 4385.827 | 0.583 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946382 | base | prefix-cached ICL | 1 | 1617 | 0.044 | 0.955 | 0.147 | 0.000 | 0.000 | 0 | 0 | 1.103 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946382 | base | prefix-cached ICL | 10 | 1617 | 0.445 | 9.601 | 0.147 | 0.000 | 0.000 | 0 | 0 | 9.749 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946382 | base | prefix-cached ICL | 100 | 1617 | 4.476 | 95.613 | 0.147 | 0.000 | 0.000 | 0 | 0 | 95.761 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8946382 | base | prefix-cached ICL | 1000 | 1617 | 44.866 | 957.515 | 0.147 | 0.000 | 0.000 | 0 | 0 | 957.662 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | BM25 | 1 | 0 | 0.105 | 0.930 | 0.021 | 0.000 | 0.000 | 0 | 0 | 0.951 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | BM25 | 10 | 0 | 1.063 | 9.318 | 0.021 | 0.000 | 0.000 | 0 | 0 | 9.339 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | BM25 | 100 | 0 | 10.619 | 93.288 | 0.021 | 0.000 | 0.000 | 0 | 0 | 93.309 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | BM25 | 1000 | 0 | 106.091 | 931.492 | 0.021 | 0.000 | 0.000 | 0 | 0 | 931.513 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | full ICL | 1 | 0 | 0.183 | 0.998 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.998 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | full ICL | 10 | 0 | 1.842 | 9.996 | 0.000 | 0.000 | 0.000 | 0 | 0 | 9.996 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | full ICL | 100 | 0 | 18.449 | 100.077 | 0.000 | 0.000 | 0.000 | 0 | 0 | 100.077 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | full ICL | 1000 | 0 | 184.566 | 999.907 | 0.000 | 0.000 | 0.000 | 0 | 0 | 999.907 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | prefix-cached ICL | 1 | 1873 | 0.034 | 0.855 | 0.182 | 0.000 | 0.000 | 0 | 0 | 1.037 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | prefix-cached ICL | 10 | 1873 | 0.344 | 8.551 | 0.182 | 0.000 | 0.000 | 0 | 0 | 8.733 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | prefix-cached ICL | 100 | 1873 | 3.408 | 85.259 | 0.182 | 0.000 | 0.000 | 0 | 0 | 85.441 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | base | prefix-cached ICL | 1000 | 1873 | 34.152 | 852.710 | 0.182 | 0.000 | 0.000 | 0 | 0 | 852.892 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | pd | memory | 1 | 0 | 0.055 | 1.716 | 0.000 | 1608.315 | 324.643 | 1 | 1342390615 | 1934.674 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | pd | memory | 10 | 0 | 0.556 | 17.177 | 0.000 | 1608.315 | 324.643 | 1 | 1342390615 | 1950.135 | 0.440 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | pd | memory | 100 | 0 | 5.550 | 171.175 | 0.000 | 1608.315 | 324.643 | 1 | 1342390615 | 2104.132 | 0.440 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | pd | memory | 1000 | 0 | 55.556 | 1712.340 | 0.000 | 1608.315 | 324.643 | 1 | 1342390615 | 3645.298 | 0.440 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | pd | memory + BM25 | 1 | 0 | 0.201 | 1.887 | 0.014 | 1608.315 | 324.643 | 1 | 1342390615 | 1934.860 | 0.286 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | pd | memory + BM25 | 10 | 0 | 2.015 | 18.830 | 0.014 | 1608.315 | 324.643 | 1 | 1342390615 | 1951.802 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | pd | memory + BM25 | 100 | 0 | 20.157 | 187.515 | 0.014 | 1608.315 | 324.643 | 1 | 1342390615 | 2120.488 | 0.679 | NVIDIA A100-PCIE-40GB |
| multifieldqa_en | 8948102 | pd | memory + BM25 | 1000 | 0 | 201.691 | 1868.194 | 0.014 | 1608.315 | 324.643 | 1 | 1342390615 | 3801.166 | 0.679 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | base | BM25 | 1 | 0 | 0.119 | 1.031 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.031 | 0.314 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | base | BM25 | 10 | 0 | 1.188 | 10.317 | 0.000 | 0.000 | 0.000 | 0 | 0 | 10.317 | 0.347 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | base | full ICL | 1 | 0 | 0.469 | 1.376 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.376 | 0.136 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | base | full ICL | 10 | 0 | 4.701 | 13.772 | 0.000 | 0.000 | 0.000 | 0 | 0 | 13.772 | 0.242 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | base | prefix-cached ICL | 1 | unknown | 0.038 | 0.941 | 0.464 | 0.000 | 0.000 | 0 | 0 | 1.405 | 0.136 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | base | prefix-cached ICL | 10 | unknown | 0.375 | 9.427 | 0.464 | 0.000 | 0.000 | 0 | 0 | 9.891 | 0.242 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | ga | memory | 1 | 0 | 0.035 | 1.047 | 0.000 | 0.000 | 1.860 | 1 | 335578984 | 2.907 | 0.214 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | ga | memory | 10 | 0 | 0.349 | 10.478 | 0.000 | 0.000 | 1.860 | 1 | 335578984 | 12.338 | 0.190 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | ga | memory + BM25 | 1 | 0 | 0.123 | 1.149 | 0.000 | 0.000 | 1.860 | 1 | 335578984 | 3.009 | 0.087 | NVIDIA A100-PCIE-40GB |
| qasper | 8939180 | ga | memory + BM25 | 10 | 0 | 1.238 | 11.471 | 0.000 | 0.000 | 1.860 | 1 | 335578984 | 13.331 | 0.106 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | base | BM25 | 1 | 0 | 0.121 | 1.057 | 0.034 | 0.000 | 0.000 | 0 | 0 | 1.091 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | base | BM25 | 10 | 0 | 1.209 | 10.550 | 0.034 | 0.000 | 0.000 | 0 | 0 | 10.584 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | base | BM25 | 100 | 0 | 12.064 | 105.475 | 0.034 | 0.000 | 0.000 | 0 | 0 | 105.509 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | base | BM25 | 1000 | 0 | 120.484 | 1054.120 | 0.034 | 0.000 | 0.000 | 0 | 0 | 1054.155 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | base | full ICL | 1 | 0 | 0.238 | 1.162 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.162 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | base | full ICL | 10 | 0 | 2.380 | 11.655 | 0.000 | 0.000 | 0.000 | 0 | 0 | 11.655 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | base | full ICL | 100 | 0 | 23.885 | 116.378 | 0.000 | 0.000 | 0.000 | 0 | 0 | 116.378 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | base | full ICL | 1000 | 0 | 240.456 | 1164.721 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1164.721 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | ga | memory | 1 | 0 | 0.035 | 1.060 | 0.000 | 0.000 | 1.183 | 1 | 335578984 | 2.243 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | ga | memory | 10 | 0 | 0.346 | 10.599 | 0.000 | 0.000 | 1.183 | 1 | 335578984 | 11.782 | 0.111 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | ga | memory | 100 | 0 | 3.451 | 105.909 | 0.000 | 0.000 | 1.183 | 1 | 335578984 | 107.092 | 0.111 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | ga | memory | 1000 | 0 | 34.489 | 1056.711 | 0.000 | 0.000 | 1.183 | 1 | 335578984 | 1057.893 | 0.111 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | ga | memory + BM25 | 1 | 0 | 0.126 | 1.161 | 0.028 | 0.000 | 1.183 | 1 | 335578984 | 2.372 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | ga | memory + BM25 | 10 | 0 | 1.260 | 11.590 | 0.028 | 0.000 | 1.183 | 1 | 335578984 | 12.802 | 0.100 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | ga | memory + BM25 | 100 | 0 | 12.613 | 115.823 | 0.028 | 0.000 | 1.183 | 1 | 335578984 | 117.034 | 0.100 | NVIDIA A100-PCIE-40GB |
| qasper | 8939393 | ga | memory + BM25 | 1000 | 0 | 126.378 | 1158.395 | 0.028 | 0.000 | 1.183 | 1 | 335578984 | 1159.606 | 0.100 | NVIDIA A100-PCIE-40GB |
| qasper | 8942267 | base | full ICL | 1 | 0 | 0.236 | 1.054 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.054 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8942267 | base | full ICL | 10 | 0 | 2.357 | 10.562 | 0.000 | 0.000 | 0.000 | 0 | 0 | 10.562 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8942267 | base | full ICL | 100 | 0 | 23.875 | 105.592 | 0.000 | 0.000 | 0.000 | 0 | 0 | 105.592 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8942267 | base | full ICL | 1000 | 0 | 243.207 | 1059.179 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1059.179 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8942794 | base | full ICL | 1 | 0 | 0.234 | 1.024 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.024 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8942794 | base | full ICL | 10 | 0 | 2.349 | 10.235 | 0.000 | 0.000 | 0.000 | 0 | 0 | 10.235 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8942794 | base | full ICL | 100 | 0 | 23.689 | 102.445 | 0.000 | 0.000 | 0.000 | 0 | 0 | 102.445 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8942794 | base | full ICL | 1000 | 0 | 239.340 | 1025.203 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1025.203 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | base | BM25 | 1 | 0 | 0.120 | 0.942 | 0.023 | 0.000 | 0.000 | 0 | 0 | 0.965 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | base | BM25 | 10 | 0 | 1.202 | 9.416 | 0.023 | 0.000 | 0.000 | 0 | 0 | 9.439 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | base | BM25 | 100 | 0 | 12.011 | 93.575 | 0.023 | 0.000 | 0.000 | 0 | 0 | 93.597 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | base | BM25 | 1000 | 0 | 120.282 | 939.370 | 0.023 | 0.000 | 0.000 | 0 | 0 | 939.392 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | base | full ICL | 1 | 0 | 0.237 | 1.046 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.046 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | base | full ICL | 10 | 0 | 2.373 | 10.470 | 0.000 | 0.000 | 0.000 | 0 | 0 | 10.470 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | base | full ICL | 100 | 0 | 23.923 | 104.720 | 0.000 | 0.000 | 0.000 | 0 | 0 | 104.720 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | base | full ICL | 1000 | 0 | 241.283 | 1048.168 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1048.168 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | lift | memory | 1 | 0 | 0.056 | 1.704 | 0.000 | 726.171 | 1074.893 | 1 | 1342390615 | 1802.768 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | lift | memory | 10 | 0 | 0.555 | 17.007 | 0.000 | 726.171 | 1074.893 | 1 | 1342390615 | 1818.071 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | lift | memory | 100 | 0 | 5.554 | 169.818 | 0.000 | 726.171 | 1074.893 | 1 | 1342390615 | 1970.882 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | lift | memory | 1000 | 0 | 55.553 | 1698.392 | 0.000 | 726.171 | 1074.893 | 1 | 1342390615 | 3499.456 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | lift | memory + BM25 | 1 | 0 | 0.220 | 1.884 | 0.021 | 726.171 | 1074.893 | 1 | 1342390615 | 1802.969 | 0.062 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | lift | memory + BM25 | 10 | 0 | 2.203 | 18.825 | 0.021 | 726.171 | 1074.893 | 1 | 1342390615 | 1819.909 | 0.231 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | lift | memory + BM25 | 100 | 0 | 22.025 | 187.935 | 0.021 | 726.171 | 1074.893 | 1 | 1342390615 | 1989.020 | 0.231 | NVIDIA A100-PCIE-40GB |
| qasper | 8946159 | lift | memory + BM25 | 1000 | 0 | 220.457 | 1877.063 | 0.021 | 726.171 | 1074.893 | 1 | 1342390615 | 3678.148 | 0.231 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | base | BM25 | 1 | 0 | 0.121 | 0.937 | 0.024 | 0.000 | 0.000 | 0 | 0 | 0.961 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | base | BM25 | 10 | 0 | 1.211 | 9.377 | 0.024 | 0.000 | 0.000 | 0 | 0 | 9.401 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | base | BM25 | 100 | 0 | 12.088 | 93.615 | 0.024 | 0.000 | 0.000 | 0 | 0 | 93.639 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | base | BM25 | 1000 | 0 | 120.659 | 935.146 | 0.024 | 0.000 | 0.000 | 0 | 0 | 935.170 | 0.088 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | base | full ICL | 1 | 0 | 0.236 | 1.038 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1.038 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | base | full ICL | 10 | 0 | 2.360 | 10.393 | 0.000 | 0.000 | 0.000 | 0 | 0 | 10.393 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | base | full ICL | 100 | 0 | 23.866 | 103.933 | 0.000 | 0.000 | 0.000 | 0 | 0 | 103.933 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | base | full ICL | 1000 | 0 | 241.011 | 1041.336 | 0.000 | 0.000 | 0.000 | 0 | 0 | 1041.336 | 0.192 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | pd | memory | 1 | 0 | 0.054 | 1.679 | 0.000 | 726.171 | 563.484 | 1 | 1342390615 | 1291.334 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | pd | memory | 10 | 0 | 0.543 | 16.743 | 0.000 | 726.171 | 563.484 | 1 | 1342390615 | 1306.398 | 0.053 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | pd | memory | 100 | 0 | 5.438 | 167.094 | 0.000 | 726.171 | 563.484 | 1 | 1342390615 | 1456.749 | 0.053 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | pd | memory | 1000 | 0 | 54.366 | 1670.654 | 0.000 | 726.171 | 563.484 | 1 | 1342390615 | 2960.309 | 0.053 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | pd | memory + BM25 | 1 | 0 | 0.219 | 1.852 | 0.021 | 726.171 | 563.484 | 1 | 1342390615 | 1291.529 | 0.000 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | pd | memory + BM25 | 10 | 0 | 2.190 | 18.560 | 0.021 | 726.171 | 563.484 | 1 | 1342390615 | 1308.236 | 0.120 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | pd | memory + BM25 | 100 | 0 | 21.901 | 185.762 | 0.021 | 726.171 | 563.484 | 1 | 1342390615 | 1475.439 | 0.120 | NVIDIA A100-PCIE-40GB |
| qasper | 8948101 | pd | memory + BM25 | 1000 | 0 | 218.904 | 1851.766 | 0.021 | 726.171 | 563.484 | 1 | 1342390615 | 3141.442 | 0.120 | NVIDIA A100-PCIE-40GB |

The standalone PD cost includes the measured Qwen cost for the shared source corpus. The joint study reuses those questions. Teacher-distribution time is included in distillation time.

| Benchmark | Question generation GPU-s | Mistral answer s | Teacher distributions s | Distillation s |
| --- | ---: | ---: | ---: | ---: |
| multifieldqa_en | 1608.315 | 166.774 | 22.181 | 157.869 |
| qasper | 726.171 | 360.248 | 34.615 | 203.236 |

Separate timing jobs are paired only for prefix caching, using identical question order, source, device, runtime, precision, batch size, and decoding budget.

| Benchmark | Memory job | Baseline job | Memory | Baseline | First measured break-even |
| --- | --- | --- | --- | --- | --- |
| multifieldqa_en | 8939394 | 8939394 | GA | full ICL | 100 |
| multifieldqa_en | 8939394 | 8946382 | GA | prefix-cached ICL | None observed through 1000 |
| multifieldqa_en | 8939394 | 8939394 | GA | BM25 | None observed through 1000 |
| multifieldqa_en | 8946160 | 8946160 | LIFT | full ICL | None observed through 1000 |
| multifieldqa_en | 8946160 | 8946160 | LIFT | prefix-cached ICL | None observed through 1000 |
| multifieldqa_en | 8946160 | 8946160 | LIFT | BM25 | None observed through 1000 |
| multifieldqa_en | 8948102 | 8948102 | PD | full ICL | None observed through 1000 |
| multifieldqa_en | 8948102 | 8948102 | PD | prefix-cached ICL | None observed through 1000 |
| multifieldqa_en | 8948102 | 8948102 | PD | BM25 | None observed through 1000 |
| qasper | 8939180 | 8939180 | GA | full ICL | 10 |
| qasper | 8939180 | 8939180 | GA | prefix-cached ICL | None observed through 10 |
| qasper | 8939180 | 8939180 | GA | BM25 | None observed through 10 |
| qasper | 8939393 | 8939393 | GA | full ICL | 100 |
| qasper | 8939393 | 8939393 | GA | BM25 | None observed through 1000 |
| qasper | 8946159 | 8946159 | LIFT | full ICL | None observed through 1000 |
| qasper | 8946159 | 8946159 | LIFT | BM25 | None observed through 1000 |
| qasper | 8948101 | 8948101 | PD | full ICL | None observed through 1000 |
| qasper | 8948101 | 8948101 | PD | BM25 | None observed through 1000 |

## Prefix-cached ICL on the matched quality cohort

Both columns use official LongBench F1 and the standard answer limits.

| Benchmark | Matched questions | Full ICL F1 | Prefix-cached ICL F1 |
| --- | ---: | ---: | ---: |
| multifieldqa_en | 150 | 47.955 | 47.822 |
| qasper | 199 | 28.726 | 29.418 |

