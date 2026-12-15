# Research progress report

Updated December 14, 2026 at 01:43 Eastern.

Original benchmark F1 and rule/classification scores are retained. Semantic accuracy credits a complete answer in prose and rejects incidental overlap. The judge receives no method labels. The report labels new generations separately from rescoring. In rate tables, brackets show 95% Wilson intervals. They are marginal and descriptive when multiple rows share a document. Paired document/collection bootstrap intervals are used where indicated.

Judge result coverage by linked output is coarse_only 220, correct 6,787, fine 428, incorrect 9,872, invalid_item 311, pending 80, uncertain 10.

## Main findings

- Qasper token F1 gave partial credit to incomplete answers and to question echoes. Semantic accuracy shows substantially less of the Base-to-ICL gap recovered by weight adaptation.
- On 59 matched original MuSiQue episodes, semantic joint accuracy was 8/59 for Base, 34/59 for ICL, 10/59 for GA, 18/59 for LIFT, 25/59 for PD. The score changes reflect answer wording and verbosity as well as correctness.
- Recalling each standalone fact left a composition gap. On those same episodes, LIFT answered 14/26 joint questions correctly when both facts were right and PD answered 16/21.
- With 84 reserve episodes available in all five conditions, pooled joint accuracy is 22/143 for Base, 80/143 for ICL, 25/143 for GA, 45/143 for LIFT, 53/143 for PD. See the sample-specific tables and item-screening sensitivity analysis below.
- Capability results use independently adapted papers and paired questions. Flexible extraction recovers many GA and LIFT math answers, while their flexible GSM8K accuracy remains below Base.
- Latency gains are most pronounced before the first token. Cached ICL is fastest end-to-end on the tested MultiFieldQA document. Adapter-only inference does not uniformly reduce total latency.

## Coverage at this report update


| Work | Coverage | Source |
| --- | --- | --- |
| Original experimental questions | All requested analysis sections below | Saved predictions and rescoring |
| MuSiQue extra | 96/96 complete output sets, 84/96 match the semantic analysis eligibility | New generations |
| FictionalQA reserve | 33/33 judged with both versions in all five arms | New generations and separately ranked MCQ |
| Qasper extra, across available loads | GA 56/57, LIFT 57/57, PD 57/57 | New reads and reused single-paper adapters |
| Qasper immediate sequential checkpoints | All three methods on the original four-paper sample | Newly evaluated checkpoints |
| Latency and decode profiles | Both benchmarks, one source per benchmark | New profiles on the same question cycles |

Coverage counts use common evaluable examples. Further details distinguish questions with unavailable runs, invalid references, or uncertain scoring. The FictionalQA reserve was limited to independent eligible benchmark events.

## 1.1 Faithful acquisition

Qasper uses the matched Base, full-context ICL, GA, LIFT and PD question set. Question repetition passes the question verbatim to the original LongBench scorer. Gap recovery is (method − Base) ÷ (ICL − Base) on the same questions.

| Qasper condition | Original F1 and 95% CI | Semantic accuracy and 95% CI | F1 gap recovered | Semantic gap recovered |
| --- | --- | --- | --- | --- |
| Base | 7.1% [5.9%, 8.4%] | 27/198 (13.6%) [9.5%, 19.1%] | 0.0% | 0.0% |
| ICL | 28.5% [24.8%, 32.5%] | 97/198 (49.0%) [42.1%, 55.9%] | 100.0% | 100.0% |
| GA | 19.6% [15.8%, 23.7%] | 29/198 (14.6%) [10.4%, 20.2%] | 58.3% | 2.9% |
| LIFT | 21.1% [16.8%, 25.2%] | 37/198 (18.7%) [13.9%, 24.7%] | 65.3% | 14.3% |
| PD | 18.9% [16.0%, 21.8%] | 43/198 (21.7%) [16.5%, 28.0%] | 55.3% | 22.9% |
| Repeat question | 7.2% [5.5%, 9.0%] | — | — | — |

The matched cohort contains 198 questions from 146 sources. Echoing the question received nonzero F1 on 82/198 questions.
The native metric gave some overlap credit to 403 semantically incorrect outputs, including 25 with F1 of at least 50%.
For example, an answer listing six of the seven requested languages, omitting Assamese, earned 93.3 F1 and failed the completeness check.

| FictionalQA condition | Continuation-likelihood accuracy | Base–ICL gap recovered |
| --- | --- | --- |
| Base | 33/144 (22.9%) [16.8%, 30.4%] | 0.0% |
| ICL | 127/144 (88.2%) [81.9%, 92.5%] | 100.0% |
| GA | 108/144 (75.0%) [67.3%, 81.4%] | 79.8% |
| LIFT | 102/144 (70.8%) [62.9%, 77.6%] | 73.4% |
| PD | 112/144 (77.8%) [70.3%, 83.8%] | 84.0% |

Replayed 720 saved candidate-score vectors. The scorer ranks the four full option strings by summed continuation log probability. Found 0 differences from saved scores, 0 ties, and 0 incomplete or invalid vectors. This readout uses a rank over option strings rather than generated-letter extraction.

## 1.2 Coarse and fine recall

The independent judge assigned each answer to fine, coarse only, or incorrect. Fine requires both frozen criteria. The common cohort requires a determinate grade in all conditions.

| Condition | Coarse | Fine | Fine given coarse | Fine − coarse | Relative drop | Original nesting violations |
| --- | --- | --- | --- | --- | --- | --- |
| Base | 28/239 (11.7%) [8.2%, 16.4%] | 6/239 (2.5%) [1.2%, 5.4%] | 6/28 (21.4%) [10.2%, 39.5%] | -9.2 pp | 78.6% | 0/240 |
| ICL | 234/239 (97.9%) [95.2%, 99.1%] | 214/239 (89.5%) [85.0%, 92.8%] | 214/234 (91.5%) [87.2%, 94.4%] | -8.4 pp | 8.5% | 0/240 |
| GA | 77/239 (32.2%) [26.6%, 38.4%] | 21/239 (8.8%) [5.8%, 13.1%] | 21/77 (27.3%) [18.6%, 38.1%] | -23.4 pp | 72.7% | 0/240 |
| LIFT | 161/239 (67.4%) [61.2%, 73.0%] | 100/239 (41.8%) [35.8%, 48.2%] | 100/161 (62.1%) [54.4%, 69.2%] | -25.5 pp | 37.9% | 0/238 |
| PD | 147/239 (61.5%) [55.2%, 67.4%] | 86/239 (36.0%) [30.2%, 42.2%] | 86/147 (58.5%) [50.4%, 66.2%] | -25.5 pp | 41.5% | 0/240 |


| Information type | Matched probes | Base | ICL | GA | LIFT | PD |
| --- | --- | --- | --- | --- | --- | --- |
| completeness | 26 | 0/3 (0.0%) | 25/26 (96.2%) | 2/8 (25.0%) | 8/16 (50.0%) | 8/18 (44.4%) |
| date | 31 | 1/2 (50.0%) | 29/30 (96.7%) | 5/11 (45.5%) | 23/26 (88.5%) | 17/21 (81.0%) |
| entity | 15 | — (0 eligible) | 15/15 (100.0%) | 5/8 (62.5%) | 7/11 (63.6%) | 9/11 (81.8%) |
| finding | 13 | 0/2 (0.0%) | 10/13 (76.9%) | 1/4 (25.0%) | 0/4 (0.0%) | 1/4 (25.0%) |
| location | 26 | 2/3 (66.7%) | 23/25 (92.0%) | 3/11 (27.3%) | 15/20 (75.0%) | 13/21 (61.9%) |
| mechanism | 34 | 2/9 (22.2%) | 26/34 (76.5%) | 2/13 (15.4%) | 6/20 (30.0%) | 8/22 (36.4%) |
| number | 46 | 0/3 (0.0%) | 45/46 (97.8%) | 2/6 (33.3%) | 26/33 (78.8%) | 13/22 (59.1%) |
| qualification | 10 | 1/3 (33.3%) | 10/10 (100.0%) | 0/4 (0.0%) | 4/8 (50.0%) | 4/6 (66.7%) |
| relationship | 9 | 0/2 (0.0%) | 6/8 (75.0%) | 0/4 (0.0%) | 1/6 (16.7%) | 5/6 (83.3%) |
| technical configuration | 29 | 0/1 (0.0%) | 25/27 (92.6%) | 1/8 (12.5%) | 10/17 (58.8%) | 8/16 (50.0%) |

The category rows report fine correctness among coarse-correct answers. Small denominators are descriptive.

| Nested metric check | Matched with original scorer | Coarse label changes | Fine label changes | Semantic fine Δ vs ICL |
| --- | --- | --- | --- | --- |
| Base | 239 | 9 | 4 | -87.0 pp [-91.1 pp, -83.1 pp] |
| ICL | 239 | 110 | 123 | +0.0 pp [+0.0 pp, +0.0 pp] |
| GA | 239 | 29 | 11 | -80.8 pp [-85.7 pp, -75.8 pp] |
| LIFT | 238 | 35 | 21 | -47.7 pp [-53.6 pp, -41.8 pp] |
| PD | 239 | 73 | 62 | -53.6 pp [-59.5 pp, -47.9 pp] |

GA has the lowest fine-given-coarse accuracy among the three memory methods (27.3%). The conditional score describes the granularity of the saved answers under each adaptation recipe.

## 1.3 Sensitivity to changing a fact

Original and revised documents were written independently. The same question was asked in both versions. The free-text obsolete rate requires the revised response to endorse the old answer and miss the new answer.

### Original sample, saved free text


| Condition | Original correct | Revised correct | Both versions correct | Revised given original correct | Obsolete answer on revised |
| --- | --- | --- | --- | --- | --- |
| Base | 0/56 (0.0%) [0.0%, 6.4%] | 0/56 (0.0%) [0.0%, 6.4%] | 0/56 (0.0%) [0.0%, 6.4%] | — (0 eligible) | 0/56 (0.0%) [0.0%, 6.4%] |
| ICL | 55/56 (98.2%) [90.6%, 99.7%] | 55/56 (98.2%) [90.6%, 99.7%] | 55/56 (98.2%) [90.6%, 99.7%] | 55/55 (100.0%) [93.5%, 100.0%] | 0/56 (0.0%) [0.0%, 6.4%] |
| GA | 22/56 (39.3%) [27.6%, 52.4%] | 21/56 (37.5%) [26.0%, 50.6%] | 14/56 (25.0%) [15.5%, 37.7%] | 14/22 (63.6%) [43.0%, 80.3%] | 0/56 (0.0%) [0.0%, 6.4%] |
| LIFT | 29/56 (51.8%) [39.0%, 64.3%] | 32/56 (57.1%) [44.1%, 69.2%] | 22/56 (39.3%) [27.6%, 52.4%] | 22/29 (75.9%) [57.9%, 87.8%] | 0/56 (0.0%) [0.0%, 6.4%] |
| PD | 45/56 (80.4%) [68.2%, 88.7%] | 47/56 (83.9%) [72.2%, 91.3%] | 43/56 (76.8%) [64.2%, 85.9%] | 43/45 (95.6%) [85.2%, 98.8%] | 1/56 (1.8%) [0.3%, 9.4%] |

56/56 independently validated source pairs have complete matched grades. Pairs with both versions scored per condition are Base 56, ICL 56, GA 56, LIFT 56, PD 56.

### Reserve sample, newly generated free text


| Condition | Original correct | Revised correct | Both versions correct | Revised given original correct | Obsolete answer on revised |
| --- | --- | --- | --- | --- | --- |
| Base | 1/33 (3.0%) [0.5%, 15.3%] | 0/33 (0.0%) [0.0%, 10.4%] | 0/33 (0.0%) [0.0%, 10.4%] | 0/1 (0.0%) [0.0%, 79.3%] | 1/33 (3.0%) [0.5%, 15.3%] |
| ICL | 33/33 (100.0%) [89.6%, 100.0%] | 33/33 (100.0%) [89.6%, 100.0%] | 33/33 (100.0%) [89.6%, 100.0%] | 33/33 (100.0%) [89.6%, 100.0%] | 0/33 (0.0%) [0.0%, 10.4%] |
| GA | 11/33 (33.3%) [19.8%, 50.4%] | 7/33 (21.2%) [10.7%, 37.8%] | 3/33 (9.1%) [3.1%, 23.6%] | 3/11 (27.3%) [9.7%, 56.6%] | 0/33 (0.0%) [0.0%, 10.4%] |
| LIFT | 23/33 (69.7%) [52.7%, 82.6%] | 24/33 (72.7%) [55.8%, 84.9%] | 20/33 (60.6%) [43.7%, 75.3%] | 20/23 (87.0%) [67.9%, 95.5%] | 0/33 (0.0%) [0.0%, 10.4%] |
| PD | 28/33 (84.8%) [69.1%, 93.3%] | 27/33 (81.8%) [65.6%, 91.4%] | 26/33 (78.8%) [62.2%, 89.3%] | 26/28 (92.9%) [77.4%, 98.0%] | 0/33 (0.0%) [0.0%, 10.4%] |

33/33 independently validated source pairs have complete matched grades. Pairs with both versions scored per condition are Base 33, ICL 33, GA 33, LIFT 33, PD 33.

### All available events, pooled free text


| Condition | Original correct | Revised correct | Both versions correct | Revised given original correct | Obsolete answer on revised |
| --- | --- | --- | --- | --- | --- |
| Base | 1/89 (1.1%) [0.2%, 6.1%] | 0/89 (0.0%) [0.0%, 4.1%] | 0/89 (0.0%) [0.0%, 4.1%] | 0/1 (0.0%) [0.0%, 79.3%] | 1/89 (1.1%) [0.2%, 6.1%] |
| ICL | 88/89 (98.9%) [93.9%, 99.8%] | 88/89 (98.9%) [93.9%, 99.8%] | 88/89 (98.9%) [93.9%, 99.8%] | 88/88 (100.0%) [95.8%, 100.0%] | 0/89 (0.0%) [0.0%, 4.1%] |
| GA | 33/89 (37.1%) [27.8%, 47.5%] | 28/89 (31.5%) [22.8%, 41.7%] | 17/89 (19.1%) [12.3%, 28.5%] | 17/33 (51.5%) [35.2%, 67.5%] | 0/89 (0.0%) [0.0%, 4.1%] |
| LIFT | 52/89 (58.4%) [48.0%, 68.1%] | 56/89 (62.9%) [52.5%, 72.2%] | 42/89 (47.2%) [37.2%, 57.5%] | 42/52 (80.8%) [68.1%, 89.2%] | 0/89 (0.0%) [0.0%, 4.1%] |
| PD | 73/89 (82.0%) [72.8%, 88.6%] | 74/89 (83.1%) [74.0%, 89.5%] | 69/89 (77.5%) [67.8%, 85.0%] | 69/73 (94.5%) [86.7%, 97.8%] | 1/89 (1.1%) [0.2%, 6.1%] |

89/89 independently validated source pairs have complete matched grades. Pairs with both versions scored per condition are Base 89, ICL 89, GA 89, LIFT 89, PD 89.
Base generated text for all 56 original items. An uncertainty-phrase scan found 16/56. Inspection found both generic guesses and requests for missing context. For example, Base offered a community mediation program when the source-specific answer was Lemonade Diplomacy.
The original runs saved free-text answers. The inherited four answer options omit the revised target in 52/56 pairs. The saved reference label still points to the original answer in both versions. The new MCQ sets keep the choices constant and correctly change the target. Base had identical prompts across versions for 56/56 original pairs. Identical no-context inputs give Base no information about which version is true.

### New constant-choice MCQ, original sample


| Condition | Original correct | Revised correct | Both versions correct | Revised given original correct | Obsolete answer on revised |
| --- | --- | --- | --- | --- | --- |
| Base | 13/56 (23.2%) [14.1%, 35.8%] | 14/56 (25.0%) [15.5%, 37.7%] | 0/56 (0.0%) [0.0%, 6.4%] | 0/13 (0.0%) [0.0%, 22.8%] | 13/56 (23.2%) [14.1%, 35.8%] |
| ICL | 53/56 (94.6%) [85.4%, 98.2%] | 53/56 (94.6%) [85.4%, 98.2%] | 52/56 (92.9%) [83.0%, 97.2%] | 52/53 (98.1%) [90.1%, 99.7%] | 1/56 (1.8%) [0.3%, 9.4%] |
| GA | 50/56 (89.3%) [78.5%, 95.0%] | 46/56 (82.1%) [70.2%, 90.0%] | 44/56 (78.6%) [66.2%, 87.3%] | 44/50 (88.0%) [76.2%, 94.4%] | 2/56 (3.6%) [1.0%, 12.1%] |
| LIFT | 42/56 (75.0%) [62.3%, 84.5%] | 47/56 (83.9%) [72.2%, 91.3%] | 41/56 (73.2%) [60.4%, 83.0%] | 41/42 (97.6%) [87.7%, 99.6%] | 1/56 (1.8%) [0.3%, 9.4%] |
| PD | 49/56 (87.5%) [76.4%, 93.8%] | 50/56 (89.3%) [78.5%, 95.0%] | 46/56 (82.1%) [70.2%, 90.0%] | 46/49 (93.9%) [83.5%, 97.9%] | 2/56 (3.6%) [1.0%, 12.1%] |

56/56 validated identical-option pairs have ranked responses from all five conditions. The ranker found 0 exact score ties and 0 invalid linked records. Pairs with both versions ranked per condition are Base 56, ICL 56, GA 56, LIFT 56, PD 56.

### New constant-choice MCQ, reserve sample


| Condition | Original correct | Revised correct | Both versions correct | Revised given original correct | Obsolete answer on revised |
| --- | --- | --- | --- | --- | --- |
| Base | 2/31 (6.5%) [1.8%, 20.7%] | 13/31 (41.9%) [26.4%, 59.2%] | 0/31 (0.0%) [0.0%, 11.0%] | 0/2 (0.0%) [0.0%, 65.8%] | 2/31 (6.5%) [1.8%, 20.7%] |
| ICL | 29/31 (93.5%) [79.3%, 98.2%] | 30/31 (96.8%) [83.8%, 99.4%] | 28/31 (90.3%) [75.1%, 96.7%] | 28/29 (96.6%) [82.8%, 99.4%] | 1/31 (3.2%) [0.6%, 16.2%] |
| GA | 23/31 (74.2%) [56.8%, 86.3%] | 21/31 (67.7%) [50.1%, 81.4%] | 18/31 (58.1%) [40.8%, 73.6%] | 18/23 (78.3%) [58.1%, 90.3%] | 3/31 (9.7%) [3.3%, 24.9%] |
| LIFT | 25/31 (80.6%) [63.7%, 90.8%] | 26/31 (83.9%) [67.4%, 92.9%] | 23/31 (74.2%) [56.8%, 86.3%] | 23/25 (92.0%) [75.0%, 97.8%] | 1/31 (3.2%) [0.6%, 16.2%] |
| PD | 23/31 (74.2%) [56.8%, 86.3%] | 25/31 (80.6%) [63.7%, 90.8%] | 20/31 (64.5%) [46.9%, 78.9%] | 20/23 (87.0%) [67.9%, 95.5%] | 2/31 (6.5%) [1.8%, 20.7%] |

31/31 validated identical-option pairs have ranked responses from all five conditions. The ranker found 0 exact score ties and 0 invalid linked records. Pairs with both versions ranked per condition are Base 31, ICL 31, GA 31, LIFT 31, PD 31.

### New constant-choice MCQ, pooled sample


| Condition | Original correct | Revised correct | Both versions correct | Revised given original correct | Obsolete answer on revised |
| --- | --- | --- | --- | --- | --- |
| Base | 15/87 (17.2%) [10.7%, 26.5%] | 27/87 (31.0%) [22.3%, 41.4%] | 0/87 (0.0%) [0.0%, 4.2%] | 0/15 (0.0%) [0.0%, 20.4%] | 15/87 (17.2%) [10.7%, 26.5%] |
| ICL | 82/87 (94.3%) [87.2%, 97.5%] | 83/87 (95.4%) [88.8%, 98.2%] | 80/87 (92.0%) [84.3%, 96.0%] | 80/82 (97.6%) [91.5%, 99.3%] | 2/87 (2.3%) [0.6%, 8.0%] |
| GA | 73/87 (83.9%) [74.8%, 90.2%] | 67/87 (77.0%) [67.1%, 84.6%] | 62/87 (71.3%) [61.0%, 79.7%] | 62/73 (84.9%) [75.0%, 91.4%] | 5/87 (5.7%) [2.5%, 12.8%] |
| LIFT | 67/87 (77.0%) [67.1%, 84.6%] | 73/87 (83.9%) [74.8%, 90.2%] | 64/87 (73.6%) [63.4%, 81.7%] | 64/67 (95.5%) [87.6%, 98.5%] | 2/87 (2.3%) [0.6%, 8.0%] |
| PD | 72/87 (82.8%) [73.5%, 89.3%] | 75/87 (86.2%) [77.4%, 91.9%] | 66/87 (75.9%) [65.9%, 83.6%] | 66/72 (91.7%) [83.0%, 96.1%] | 4/87 (4.6%) [1.8%, 11.2%] |

87/87 independently verified, constant-choice pairs with all five conditions.
The fixed choices substantially improve recognition across the adapted methods, with a smaller spread between GA, LIFT and PD than free text. PD has the highest both-correct point estimate among the adapted methods in both formats. Original and revised adapters were built independently, so this experiment measures sensitivity to changed source content.

## 2.1 Multi-hop reasoning

Each episode contributes both standalone hops and the original question. The supplied gold bridge fills the second-hop placeholder at evaluation time. Both-fact accuracy is the conjunction of the two atomic answers. Joint given both facts measures a behavioral composition gap.

### Original 64


| Condition | Episodes | Fact 1 | Fact 2 | Both facts | Joint | Joint given both facts | Joint given a missed fact | All three |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Base | 59 | 19/59 (32.2%) [21.7%, 44.9%] | 27/59 (45.8%) [33.7%, 58.3%] | 11/59 (18.6%) [10.7%, 30.4%] | 8/59 (13.6%) [7.0%, 24.5%] | 6/11 (54.5%) [28.0%, 78.7%] | 2/48 (4.2%) [1.2%, 14.0%] | 6/59 (10.2%) [4.7%, 20.5%] |
| ICL | 59 | 54/59 (91.5%) [81.6%, 96.3%] | 48/59 (81.4%) [69.6%, 89.3%] | 43/59 (72.9%) [60.4%, 82.6%] | 34/59 (57.6%) [44.9%, 69.4%] | 29/43 (67.4%) [52.5%, 79.5%] | 5/16 (31.2%) [14.2%, 55.6%] | 29/59 (49.2%) [36.8%, 61.6%] |
| GA | 59 | 26/59 (44.1%) [32.2%, 56.7%] | 32/59 (54.2%) [41.7%, 66.3%] | 15/59 (25.4%) [16.1%, 37.8%] | 10/59 (16.9%) [9.5%, 28.5%] | 9/15 (60.0%) [35.7%, 80.2%] | 1/44 (2.3%) [0.4%, 11.8%] | 9/59 (15.3%) [8.2%, 26.5%] |
| LIFT | 59 | 41/59 (69.5%) [56.9%, 79.7%] | 40/59 (67.8%) [55.1%, 78.3%] | 26/59 (44.1%) [32.2%, 56.7%] | 18/59 (30.5%) [20.3%, 43.1%] | 14/26 (53.8%) [35.5%, 71.2%] | 4/33 (12.1%) [4.8%, 27.3%] | 14/59 (23.7%) [14.7%, 36.0%] |
| PD | 59 | 38/59 (64.4%) [51.7%, 75.4%] | 37/59 (62.7%) [50.0%, 73.9%] | 21/59 (35.6%) [24.6%, 48.3%] | 25/59 (42.4%) [30.6%, 55.1%] | 16/21 (76.2%) [54.9%, 89.4%] | 9/38 (23.7%) [13.0%, 39.2%] | 16/59 (27.1%) [17.4%, 39.6%] |

59/64 fully matched episodes. Individual coverage by condition is Base 59, ICL 59, GA 59, LIFT 59, PD 59.

### Additional episodes


| Condition | Episodes | Fact 1 | Fact 2 | Both facts | Joint | Joint given both facts | Joint given a missed fact | All three |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Base | 84 | 27/84 (32.1%) [23.1%, 42.7%] | 37/84 (44.0%) [33.9%, 54.7%] | 16/84 (19.0%) [12.1%, 28.7%] | 14/84 (16.7%) [10.2%, 26.1%] | 9/16 (56.2%) [33.2%, 76.9%] | 5/68 (7.4%) [3.2%, 16.1%] | 9/84 (10.7%) [5.7%, 19.1%] |
| ICL | 84 | 73/84 (86.9%) [78.1%, 92.5%] | 73/84 (86.9%) [78.1%, 92.5%] | 63/84 (75.0%) [64.8%, 83.0%] | 46/84 (54.8%) [44.1%, 65.0%] | 37/63 (58.7%) [46.4%, 70.0%] | 9/21 (42.9%) [24.5%, 63.5%] | 37/84 (44.0%) [33.9%, 54.7%] |
| GA | 84 | 41/84 (48.8%) [38.4%, 59.3%] | 36/84 (42.9%) [32.8%, 53.5%] | 18/84 (21.4%) [14.0%, 31.3%] | 15/84 (17.9%) [11.1%, 27.4%] | 7/18 (38.9%) [20.3%, 61.4%] | 8/66 (12.1%) [6.3%, 22.1%] | 7/84 (8.3%) [4.1%, 16.2%] |
| LIFT | 84 | 67/84 (79.8%) [70.0%, 87.0%] | 55/84 (65.5%) [54.8%, 74.8%] | 44/84 (52.4%) [41.8%, 62.7%] | 27/84 (32.1%) [23.1%, 42.7%] | 19/44 (43.2%) [29.7%, 57.8%] | 8/40 (20.0%) [10.5%, 34.8%] | 19/84 (22.6%) [15.0%, 32.6%] |
| PD | 84 | 56/84 (66.7%) [56.1%, 75.8%] | 60/84 (71.4%) [61.0%, 80.0%] | 40/84 (47.6%) [37.3%, 58.2%] | 28/84 (33.3%) [24.2%, 43.9%] | 21/40 (52.5%) [37.5%, 67.1%] | 7/44 (15.9%) [7.9%, 29.4%] | 21/84 (25.0%) [17.0%, 35.2%] |

84/96 fully matched episodes. Individual coverage by condition is Base 86, ICL 87, GA 85, LIFT 87, PD 86.

| Native metrics on the same matched cases | Episodes | Fact 1 F1 | Fact 2 F1 | Joint F1 | Joint exact match |
| --- | --- | --- | --- | --- | --- |
| Base | 84 | 2.9% | 5.0% | 3.3% | 0.0% |
| ICL | 84 | 14.1% | 17.7% | 14.7% | 1.2% |
| GA | 84 | 47.3% | 43.6% | 25.9% | 14.3% |
| LIFT | 84 | 72.0% | 63.1% | 34.2% | 21.4% |
| PD | 84 | 26.5% | 25.4% | 13.9% | 0.0% |


### Pooled episodes


| Condition | Episodes | Fact 1 | Fact 2 | Both facts | Joint | Joint given both facts | Joint given a missed fact | All three |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Base | 143 | 46/143 (32.2%) [25.1%, 40.2%] | 64/143 (44.8%) [36.8%, 52.9%] | 27/143 (18.9%) [13.3%, 26.1%] | 22/143 (15.4%) [10.4%, 22.2%] | 15/27 (55.6%) [37.3%, 72.4%] | 7/116 (6.0%) [3.0%, 11.9%] | 15/143 (10.5%) [6.5%, 16.6%] |
| ICL | 143 | 127/143 (88.8%) [82.6%, 93.0%] | 121/143 (84.6%) [77.8%, 89.6%] | 106/143 (74.1%) [66.4%, 80.6%] | 80/143 (55.9%) [47.8%, 63.8%] | 66/106 (62.3%) [52.8%, 70.9%] | 14/37 (37.8%) [24.1%, 53.9%] | 66/143 (46.2%) [38.2%, 54.3%] |
| GA | 143 | 67/143 (46.9%) [38.9%, 55.0%] | 68/143 (47.6%) [39.5%, 55.7%] | 33/143 (23.1%) [16.9%, 30.6%] | 25/143 (17.5%) [12.1%, 24.5%] | 16/33 (48.5%) [32.5%, 64.8%] | 9/110 (8.2%) [4.4%, 14.8%] | 16/143 (11.2%) [7.0%, 17.4%] |
| LIFT | 143 | 108/143 (75.5%) [67.9%, 81.8%] | 95/143 (66.4%) [58.4%, 73.7%] | 70/143 (49.0%) [40.9%, 57.1%] | 45/143 (31.5%) [24.4%, 39.5%] | 33/70 (47.1%) [35.9%, 58.7%] | 12/73 (16.4%) [9.7%, 26.6%] | 33/143 (23.1%) [16.9%, 30.6%] |
| PD | 143 | 94/143 (65.7%) [57.6%, 73.0%] | 97/143 (67.8%) [59.8%, 74.9%] | 61/143 (42.7%) [34.8%, 50.9%] | 53/143 (37.1%) [29.6%, 45.2%] | 37/61 (60.7%) [48.1%, 71.9%] | 16/82 (19.5%) [12.4%, 29.4%] | 37/143 (25.9%) [19.4%, 33.6%] |

143/160 fully matched episodes. Individual coverage by condition is Base 145, ICL 146, GA 144, LIFT 146, PD 145.

| Native metrics on the same matched cases | Episodes | Fact 1 F1 | Fact 2 F1 | Joint F1 | Joint exact match |
| --- | --- | --- | --- | --- | --- |
| Base | 143 | 3.1% | 5.4% | 3.0% | 0.0% |
| ICL | 143 | 15.8% | 18.3% | 14.8% | 0.7% |
| GA | 143 | 44.1% | 46.4% | 23.1% | 11.9% |
| LIFT | 143 | 66.9% | 62.2% | 33.3% | 19.6% |
| PD | 143 | 23.8% | 23.8% | 15.2% | 0.7% |


![Joint answer accuracy by atomic fact recall with Wilson intervals](progress16_multihop.png)

The independent grading flagged 8 question texts across 5 original episodes. For example, one item asks for a paternal grandfather, while the annotated passages and answer describe another son of the father. The complete-triplet analysis excludes episodes with an uncertain, invalid, or unavailable grade in any displayed arm. Native F1 below retains the original cohort.

| Original-native reference | Fact 1 F1 | Fact 2 F1 | Joint F1 | Joint exact match | Mean joint output tokens |
| --- | --- | --- | --- | --- | --- |
| Base | 3.2% | 6.0% | 2.5% | 0.0% | 105.3 |
| ICL | 17.0% | 18.4% | 14.1% | 0.0% | 53.5 |
| GA | 36.4% | 48.6% | 18.2% | 7.8% | 5.4 |
| LIFT | 56.7% | 59.6% | 29.8% | 15.6% | 7.3 |
| PD | 18.8% | 21.9% | 16.0% | 1.6% | 30.0 |


| Condition | Semantically correct joint answers | Of those, native F1 ≤25% |
| --- | --- | --- |
| Base | 8 | 8 |
| ICL | 34 | 23 |
| GA | 10 | 0 |
| LIFT | 18 | 2 |
| PD | 25 | 14 |

Replayed 1,920 official MuSiQue metric values from the five arms, with 0 differences from the saved F1 and exact-match scores. Among original outputs with determinate semantic grades, 0 normalized exact alias matches were judged incorrect. The semantic grader also accepts faithful equivalents and answers embedded in prose. For example, ICL returned the correct age as 10 while the reference said ten, giving native F1 of zero. ICL also often answered in full sentences, which reduce token precision.

### Native exact match on all available outputs


| Condition | Episodes | Fact 1 | Fact 2 | Both facts | Joint | Joint given both facts | Joint given a missed fact | All three |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Base | 160 | 0/160 (0.0%) [0.0%, 2.3%] | 0/160 (0.0%) [0.0%, 2.3%] | 0/160 (0.0%) [0.0%, 2.3%] | 0/160 (0.0%) [0.0%, 2.3%] | — (0 eligible) | 0/160 (0.0%) [0.0%, 2.3%] | 0/160 (0.0%) [0.0%, 2.3%] |
| ICL | 160 | 1/160 (0.6%) [0.1%, 3.5%] | 1/160 (0.6%) [0.1%, 3.5%] | 0/160 (0.0%) [0.0%, 2.3%] | 1/160 (0.6%) [0.1%, 3.5%] | — (0 eligible) | 1/160 (0.6%) [0.1%, 3.5%] | 0/160 (0.0%) [0.0%, 2.3%] |
| GA | 160 | 53/160 (33.1%) [26.3%, 40.7%] | 46/160 (28.7%) [22.3%, 36.2%] | 19/160 (11.9%) [7.7%, 17.8%] | 18/160 (11.2%) [7.2%, 17.1%] | 8/19 (42.1%) [23.1%, 63.7%] | 10/141 (7.1%) [3.9%, 12.6%] | 8/160 (5.0%) [2.6%, 9.6%] |
| LIFT | 160 | 79/160 (49.4%) [41.7%, 57.0%] | 72/160 (45.0%) [37.5%, 52.7%] | 36/160 (22.5%) [16.7%, 29.6%] | 28/160 (17.5%) [12.4%, 24.1%] | 12/36 (33.3%) [20.2%, 49.7%] | 16/124 (12.9%) [8.1%, 19.9%] | 12/160 (7.5%) [4.3%, 12.7%] |
| PD | 160 | 9/160 (5.6%) [3.0%, 10.3%] | 2/160 (1.2%) [0.3%, 4.4%] | 1/160 (0.6%) [0.1%, 3.5%] | 1/160 (0.6%) [0.1%, 3.5%] | 1/1 (100.0%) [20.7%, 100.0%] | 0/159 (0.0%) [0.0%, 2.4%] | 1/160 (0.6%) [0.1%, 3.5%] |

Native exact match is available for 160/160 source episodes. This sensitivity analysis uses the released aliases and includes every episode with complete output sets. The semantic tables apply the documented validity and grade screens.

| Independent item screen | Candidate episodes | All three texts cleared | Question texts flagged invalid | Question texts uncertain | Pending texts |
| --- | --- | --- | --- | --- | --- |
| Original | 64 | 40 | 33 | 6 | 0 |
| Reserve | 96 | 61 | 57 | 6 | 0 |


| Sensitivity sample | Condition | Matched episodes | Joint accuracy | Joint given both facts |
| --- | --- | --- | --- | --- |
| Original | Base | 40 | 4/40 (10.0%) [4.0%, 23.1%] | 4/6 (66.7%) [30.0%, 90.3%] |
| Original | ICL | 40 | 25/40 (62.5%) [47.0%, 75.8%] | 20/30 (66.7%) [48.8%, 80.8%] |
| Original | GA | 40 | 8/40 (20.0%) [10.5%, 34.8%] | 8/12 (66.7%) [39.1%, 86.2%] |
| Original | LIFT | 40 | 14/40 (35.0%) [22.1%, 50.5%] | 11/17 (64.7%) [41.3%, 82.7%] |
| Original | PD | 40 | 18/40 (45.0%) [30.7%, 60.2%] | 11/14 (78.6%) [52.4%, 92.4%] |
| Reserve | Base | 61 | 11/61 (18.0%) [10.4%, 29.5%] | 7/12 (58.3%) [32.0%, 80.7%] |
| Reserve | ICL | 61 | 36/61 (59.0%) [46.5%, 70.5%] | 31/49 (63.3%) [49.3%, 75.3%] |
| Reserve | GA | 61 | 10/61 (16.4%) [9.2%, 27.6%] | 6/13 (46.2%) [23.2%, 70.9%] |
| Reserve | LIFT | 61 | 22/61 (36.1%) [25.2%, 48.6%] | 15/32 (46.9%) [30.9%, 63.6%] |
| Reserve | PD | 61 | 21/61 (34.4%) [23.7%, 47.0%] | 15/30 (50.0%) [33.2%, 66.8%] |
| Pooled | Base | 101 | 15/101 (14.9%) [9.2%, 23.1%] | 11/18 (61.1%) [38.6%, 79.7%] |
| Pooled | ICL | 101 | 61/101 (60.4%) [50.6%, 69.4%] | 51/79 (64.6%) [53.6%, 74.2%] |
| Pooled | GA | 101 | 18/101 (17.8%) [11.6%, 26.4%] | 14/25 (56.0%) [37.1%, 73.3%] |
| Pooled | LIFT | 101 | 36/101 (35.6%) [27.0%, 45.4%] | 26/49 (53.1%) [39.4%, 66.3%] |
| Pooled | PD | 101 | 39/101 (38.6%) [29.7%, 48.4%] | 26/44 (59.1%) [44.4%, 72.3%] |

The parallel screen used the question, references and annotated passages, without seeing a candidate answer. It applies an additional source-support test. Some short hop labels, e.g. who owned a sports venue, have evidence of affiliation but limited evidence of ownership. The sensitivity table keeps the primary answer labels fixed and requires all three texts to pass this stricter screen.

| Original evidence diagnostic | Joint, no passages | Joint, support passages in prompt | Recovered among initial failures | Lost among initial successes |
| --- | --- | --- | --- | --- |
| Base | 8/59 (13.6%) [7.0%, 24.5%] | 48/59 (81.4%) [69.6%, 89.3%] | 40/51 (78.4%) [65.4%, 87.5%] | 0/8 (0.0%) [0.0%, 32.4%] |
| GA | 10/59 (16.9%) [9.5%, 28.5%] | 43/59 (72.9%) [60.4%, 82.6%] | 34/49 (69.4%) [55.5%, 80.5%] | 1/10 (10.0%) [1.8%, 40.4%] |
| LIFT | 18/59 (30.5%) [20.3%, 43.1%] | 42/59 (71.2%) [58.6%, 81.2%] | 26/41 (63.4%) [48.1%, 76.4%] | 2/18 (11.1%) [3.1%, 32.8%] |
| PD | 25/59 (42.4%) [30.6%, 55.1%] | 46/59 (78.0%) [65.9%, 86.6%] | 24/34 (70.6%) [53.8%, 83.2%] | 3/25 (12.0%) [4.2%, 30.0%] |

The four support-passage conditions use identical saved prompt hashes. This holds the supplied evidence fixed and compares answers on the same valid questions. It measures the benefit of supplying annotated passages and can expose lexical-scoring differences.

## 2.2 Rule recall and application

The 30 recall probes were sampled across the rule text independently of scenario selection. 8 probes match specific criteria in the scenario annotations. Their union covers 168/216 scenarios. The general requirement to use an exception above the salary cap matches another probe, but appears in 215/216 scenarios. Including it raises the union to 215/216. The linked comparison below excludes that near-universal tag. For example, the 30-day trade waiting period for certain rookies or two-way players has a recall probe and no tagged scenario in this sample.

| Condition | Recall on linked probes | Application on shared linked scenarios | Application on scenarios with one linked probe |
| --- | --- | --- | --- |
| Base | 0/8 (0.0%) | 35/168 (20.8%) [15.4%, 27.6%] | 24/94 (25.5%) [17.8%, 35.2%] |
| ICL | 6/8 (75.0%) | 38/168 (22.6%) [16.9%, 29.5%] | 24/94 (25.5%) [17.8%, 35.2%] |
| GA | 3/8 (37.5%) | 46/168 (27.4%) [21.2%, 34.6%] | 30/94 (31.9%) [23.4%, 41.9%] |
| LIFT | 4/8 (50.0%) | 36/168 (21.4%) [15.9%, 28.2%] | 23/94 (24.5%) [16.9%, 34.0%] |
| PD | 2/8 (25.0%) | 31/168 (18.5%) [13.3%, 25.0%] | 20/94 (21.3%) [14.2%, 30.6%] |

The shared comparison counts each released scenario record once and uses the same records for every condition. The 168 linked records contain 167 distinct scenario texts after whitespace normalization. One linked probe means the recall questions cover one relevant detail. A scenario can still require other rules.
The exploratory recall-conditioned comparison below groups the linked cases separately for each method, according to whether the method answered at least one overlapping recall probe correctly.

| Condition | Recall | Overall | Legal | Illegal | ≥1 linked rule recalled | No linked rule recalled | Linked rules recalled |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Base | 3/30 (10.0%) [3.5%, 25.6%] | 46/216 (21.3%) [16.4%, 27.2%] | 8/37 (21.6%) [11.4%, 37.2%] | 38/179 (21.2%) [15.9%, 27.8%] | — (0 eligible) | 35/168 (20.8%) [15.4%, 27.6%] | 0 |
| ICL | 19/30 (63.3%) [45.5%, 78.1%] | 55/216 (25.5%) [20.1%, 31.7%] | 10/37 (27.0%) [15.4%, 43.0%] | 45/179 (25.1%) [19.4%, 32.0%] | 30/145 (20.7%) [14.9%, 28.0%] | 8/23 (34.8%) [18.8%, 55.1%] | 6 |
| GA | 9/30 (30.0%) [16.7%, 47.9%] | 65/216 (30.1%) [24.4%, 36.5%] | 0/37 (0.0%) [0.0%, 9.4%] | 65/179 (36.3%) [29.6%, 43.6%] | 29/116 (25.0%) [18.0%, 33.6%] | 17/52 (32.7%) [21.5%, 46.2%] | 3 |
| LIFT | 15/30 (50.0%) [33.2%, 66.8%] | 58/216 (26.9%) [21.4%, 33.1%] | 17/37 (45.9%) [31.0%, 61.6%] | 41/179 (22.9%) [17.4%, 29.6%] | 27/139 (19.4%) [13.7%, 26.8%] | 9/29 (31.0%) [17.3%, 49.2%] | 4 |
| PD | 7/30 (23.3%) [11.8%, 40.9%] | 48/216 (22.2%) [17.2%, 28.2%] | 10/37 (27.0%) [15.4%, 43.0%] | 38/179 (21.2%) [15.9%, 27.8%] | 1/32 (3.1%) [0.6%, 15.7%] | 30/136 (22.1%) [15.9%, 29.7%] | 2 |


| Condition | All linked rules recalled | Some linked rules recalled | No linked rules recalled | Binary legal/illegal decision |
| --- | --- | --- | --- | --- |
| Base | — (0 eligible) | — (0 eligible) | 35/168 (20.8%) [15.4%, 27.6%] | 120/216 (55.6%) [48.9%, 62.0%] |
| ICL | 26/124 (21.0%) [14.7%, 29.0%] | 4/21 (19.0%) [7.7%, 40.0%] | 8/23 (34.8%) [18.8%, 55.1%] | 134/216 (62.0%) [55.4%, 68.2%] |
| GA | 15/58 (25.9%) [16.3%, 38.4%] | 14/58 (24.1%) [15.0%, 36.5%] | 17/52 (32.7%) [21.5%, 46.2%] | 175/216 (81.0%) [75.3%, 85.7%] |
| LIFT | 14/76 (18.4%) [11.3%, 28.6%] | 13/63 (20.6%) [12.5%, 32.2%] | 9/29 (31.0%) [17.3%, 49.2%] | 97/216 (44.9%) [38.4%, 51.6%] |
| PD | 0/2 (0.0%) [0.0%, 65.8%] | 1/30 (3.3%) [0.6%, 16.7%] | 30/136 (22.1%) [15.9%, 29.7%] | 114/216 (52.8%) [46.1%, 59.3%] |


| Application output budget | Matched scenarios | Original 1,536-token run | Same 4,096-token run truncated to 1,536 | Full 4,096-token run | Hit cap at 4,096 | Unparsed final decision at 4,096 |
| --- | --- | --- | --- | --- | --- | --- |
| Base | 216 | 15/216 (6.9%) | 17/216 (7.9%) | 46/216 (21.3%) | 17/216 (7.9%) | 18/216 (8.3%) |
| ICL | 216 | 18/216 (8.3%) | 25/216 (11.6%) | 55/216 (25.5%) | 8/216 (3.7%) | 11/216 (5.1%) |
| GA | 216 | 64/216 (29.6%) | 65/216 (30.1%) | 65/216 (30.1%) | 0/216 (0.0%) | 4/216 (1.9%) |
| LIFT | 216 | 24/216 (11.1%) | 22/216 (10.2%) | 58/216 (26.9%) | 9/216 (4.2%) | 15/216 (6.9%) |
| PD | 216 | 24/216 (11.1%) | 24/216 (11.1%) | 48/216 (22.2%) | 7/216 (3.2%) | 7/216 (3.2%) |

The application scores above use the benchmark’s exact verdict and, for an illegal transaction, the required operation and team. The same-run truncation isolates the effect of giving the saved generation more answer space. Full-rule ICL leads standalone recall. GA has the highest full application point estimate at 65/216 and fails all 37 legal cases under the official score.
Of the linked scenarios, 94 had 1 linked rule, 71 had 2 linked rules, 3 had 3 linked rules. The benchmark's tags identify relevant rules. Each rule-recall probe covers one tested detail.
Always predicting a violation gives 179/216 (82.9%) on the binary decision. The modal full structured answer gives 37/216 under the official all-fields requirement. The conditional subsets differ by method and describe scenario success, rather than correct execution of each individual rule.

| Linked probe | Tagged scenarios | Base | ICL | GA | LIFT | PD |
| --- | --- | --- | --- | --- | --- | --- |
| Which Applicable Apron Level is listed in the Transaction Restrictions Table for acquiring a player using an Aggregated Standard Traded Player Exception under Section 6(j)(1)(ii)? | 25 | No, 9/25 (36.0%) | Yes, 6/25 (24.0%) | No, 10/25 (40.0%) | No, 8/25 (32.0%) | No, 6/25 (24.0%) |
| What is the maximum term, in Seasons, of a Player Contract signed pursuant to the Bi-annual Exception? | 7 | No, 0/7 (0.0%) | Yes, 0/7 (0.0%) | Yes, 0/7 (0.0%) | Yes, 0/7 (0.0%) | Yes, 0/7 (0.0%) |
| Under the Minimum Player Salary Exception, what is the maximum contract length for a player signed or acquired by assignment whose first-season Salary equals that player’s applicable Minimum Player Salary, with no bonuses of any kind? | 12 | No, 2/12 (16.7%) | Yes, 6/12 (50.0%) | Yes, 3/12 (25.0%) | Yes, 3/12 (25.0%) | No, 3/12 (25.0%) |
| What is the maximum term of a Player Contract signed pursuant to the Mid-Level Salary Exception for Room Teams? | 18 | No, 0/18 (0.0%) | No, 3/18 (16.7%) | No, 1/18 (5.6%) | No, 3/18 (16.7%) | No, 1/18 (5.6%) |
| For a Player Contract entered into, extended, or renegotiated that includes at least one Season commencing after the player reaches age 38, what minimum number of Seasons must it cover beginning with the signing date to qualify as an Over 38 Contract? | 27 | No, 5/27 (18.5%) | Yes, 8/27 (29.6%) | No, 4/27 (14.8%) | Yes, 6/27 (22.2%) | No, 5/27 (18.5%) |
| For an Offer Sheet signed by a Restricted Free Agent with one or two Years of Service, what exception amount caps Salary plus Unlikely Bonuses in the first Salary Cap Year? | 28 | No, 9/28 (32.1%) | No, 10/28 (35.7%) | No, 15/28 (53.6%) | No, 10/28 (35.7%) | No, 7/28 (25.0%) |
| Under Article VII, Section 8(a), subject to Section 2(e), what percentage of that Salary Cap Year's Salary Cap is the aggregate cash limit a Team may pay or receive across trades during the year, including reimbursements for acquired players' Compensation obligations? | 25 | No, 0/25 (0.0%) | Yes, 1/25 (4.0%) | No, 2/25 (8.0%) | No, 1/25 (4.0%) | Yes, 1/25 (4.0%) |
| Under Section 8(e)(1), what is the minimum number of Seasons, excluding any Option Year, required for a Veteran Free Agent’s contract signed with his Prior Team pursuant to an agreement for its subsequent trade? | 103 | No, 21/103 (20.4%) | Yes, 18/103 (17.5%) | Yes, 27/103 (26.2%) | Yes, 18/103 (17.5%) | No, 19/103 (18.4%) |

Each method cell pairs the recall result with whole-scenario accuracy on the same tagged cases. Scenarios can appear in multiple rows. The release identifies relevant rules and marks the illegal operation and team, with no unique violated-rule label. Use of a specific rule therefore needs an operation-level check where its tested criterion determines the answer.

### Matched application and recall on 20 rules

Nine recall questions reuse saved responses. The other eleven use the same adapter checkpoints and read settings. New rules were chosen from the released tags before reading model outputs, to maximize fully covered cases at twenty rules while retaining the eight narrow probes. One question per rule tag tests a specified criterion. All 100 recall answers were individually checked against the criterion. Application reuses the official 4,096-token whole-scenario scores.

| Condition | Reviewed rule recall | Application on any linked case (n=215) | Application with a specific link (n=214) | Application on fully covered cases (n=40) |
| --- | --- | --- | --- | --- |
| Base | 3/20 (15.0%) | 46/215 (21.4%) | 45/214 (21.0%) | 14/40 (35.0%) |
| ICL | 15/20 (75.0%) | 54/215 (25.1%) | 53/214 (24.8%) | 16/40 (40.0%) |
| GA | 5/20 (25.0%) | 65/215 (30.2%) | 65/214 (30.4%) | 18/40 (45.0%) |
| LIFT | 10/20 (50.0%) | 58/215 (27.0%) | 58/214 (27.1%) | 14/40 (35.0%) |
| PD | 9/20 (45.0%) | 47/215 (21.9%) | 47/214 (22.0%) | 12/40 (30.0%) |

The specific-link column excludes records linked solely by the general salary-cap requirement. Every released annotation on each of the 40 fully covered records has a recall probe after normalizing four spelling aliases. This subset contains 29 difficulty-0 and 11 difficulty-1 cases.

| Fully covered (n=40) | All measured rules recalled | Some measured rules recalled | No measured rules recalled |
| --- | --- | --- | --- |
| Base | — (0 eligible) | 8/34 (23.5%) | 6/6 (100.0%) |
| ICL | 0/1 (0.0%) | 16/39 (41.0%) | — (0 eligible) |
| GA | — (0 eligible) | 10/24 (41.7%) | 8/16 (50.0%) |
| LIFT | — (0 eligible) | 14/40 (35.0%) | — (0 eligible) |
| PD | — (0 eligible) | 12/40 (30.0%) | — (0 eligible) |


| Any linked case (n=215) | All measured rules recalled | Some measured rules recalled | No measured rules recalled |
| --- | --- | --- | --- |
| Base | — (0 eligible) | 33/192 (17.2%) | 13/23 (56.5%) |
| ICL | 2/8 (25.0%) | 52/207 (25.1%) | — (0 eligible) |
| GA | — (0 eligible) | 51/183 (27.9%) | 14/32 (43.8%) |
| LIFT | — (0 eligible) | 56/208 (26.9%) | 2/7 (28.6%) |
| PD | — (0 eligible) | 47/211 (22.3%) | 0/4 (0.0%) |

Only the fully covered table can test recall of every relevant annotation on a case. The other table conditions on the available probes even when additional rules are tagged. These groups can contain different cases for different methods. A zero-size group has no application estimate.

| Recall probe | Tagged scenarios | Base | ICL | GA | LIFT | PD |
| --- | --- | --- | --- | --- | --- | --- |
| Which Applicable Apron Level is listed in the Transaction Restrictions Table for acquiring a player using an Aggregated Standard Traded Player Exception under Section 6(j)(1)(ii)? | 25 | No, 9/25 (36.0%) | Yes, 6/25 (24.0%) | No, 10/25 (40.0%) | No, 8/25 (32.0%) | No, 6/25 (24.0%) |
| What is the maximum term, in Seasons, of a Player Contract signed pursuant to the Bi-annual Exception? | 7 | Yes, 0/7 (0.0%) | Yes, 0/7 (0.0%) | Yes, 0/7 (0.0%) | Yes, 0/7 (0.0%) | Yes, 0/7 (0.0%) |
| Under the Minimum Player Salary Exception, what is the maximum contract length for a player signed or acquired by assignment whose first-season Salary equals that player’s applicable Minimum Player Salary, with no bonuses of any kind? | 12 | No, 2/12 (16.7%) | Yes, 6/12 (50.0%) | Yes, 3/12 (25.0%) | Yes, 3/12 (25.0%) | No, 3/12 (25.0%) |
| What is the maximum term of a Player Contract signed pursuant to the Mid-Level Salary Exception for Room Teams? | 18 | No, 0/18 (0.0%) | Yes, 3/18 (16.7%) | No, 1/18 (5.6%) | No, 3/18 (16.7%) | Yes, 1/18 (5.6%) |
| What are the general maximum lengths of a new NBA player contract, first for an ordinary signing and then for a Qualifying Veteran Free Agent re-signing with his prior team? Give both numbers in order, in seasons, assuming no shorter limit applies. | 97 | Yes, 20/97 (20.6%) | Yes, 28/97 (28.9%) | No, 40/97 (41.2%) | Yes, 26/97 (26.8%) | Yes, 21/97 (21.6%) |
| For a Player Contract entered into, extended, or renegotiated that includes at least one Season commencing after the player reaches age 38, what minimum number of Seasons must it cover beginning with the signing date to qualify as an Over 38 Contract? | 27 | No, 5/27 (18.5%) | Yes, 8/27 (29.6%) | No, 4/27 (14.8%) | Yes, 6/27 (22.2%) | No, 5/27 (18.5%) |
| Under the Early Qualifying Veteran Free Agent Exception, which two percentages are used to calculate the first-year pay ceiling, first of last-season regular salary and then of the prior year's league-average player salary? Give the two percentages in order. | 42 | No, 1/42 (2.4%) | No, 12/42 (28.6%) | No, 17/42 (40.5%) | No, 10/42 (23.8%) | No, 8/42 (19.0%) |
| In the ordinary first-season maximum salary calculation, what percentage of the salary cap applies to a player with at least ten years of service? Give the salary-cap percentage, without the prior-salary alternative. | 62 | No, 10/62 (16.1%) | Yes, 16/62 (25.8%) | Yes, 13/62 (21.0%) | No, 15/62 (24.2%) | No, 16/62 (25.8%) |
| In the ordinary first-season maximum salary calculation, what percentage of the salary cap applies to a player with seven to nine years of service? Give the salary-cap percentage, without the prior-salary alternative. | 166 | Yes, 26/166 (15.7%) | Yes, 38/166 (22.9%) | No, 44/166 (26.5%) | No, 36/166 (21.7%) | Yes, 35/166 (21.1%) |
| In the ordinary first-season maximum salary calculation, what percentage of the salary cap applies to a player with fewer than seven years of service? Ignore special higher-max provisions and give the salary-cap percentage, without the prior-salary alternative. | 64 | No, 13/64 (20.3%) | Yes, 18/64 (28.1%) | Yes, 26/64 (40.6%) | Yes, 16/64 (25.0%) | No, 12/64 (18.8%) |
| In the 2024–25 salary cap year under the Non-Taxpayer Mid-Level Salary Exception, what percentage of the salary cap is the aggregate first-year allowance for salaries and unlikely bonuses? | 73 | No, 10/73 (13.7%) | Yes, 16/73 (21.9%) | No, 22/73 (30.1%) | Yes, 17/73 (23.3%) | Yes, 20/73 (27.4%) |
| For a restricted free agent with one or two years of service, what must an offer sheet pay in its first two years to qualify for the special, higher third-year salary limit? Give the condition in one short phrase. | 20 | No, 9/20 (45.0%) | No, 9/20 (45.0%) | No, 11/20 (55.0%) | No, 9/20 (45.0%) | No, 7/20 (35.0%) |
| When a restricted free agent offer sheet uses the special higher third-year salary allowed under the Arenas provision, what salary amount is used to check whether the offering team has room in year one? | 18 | No, 7/18 (38.9%) | Yes, 8/18 (44.4%) | No, 9/18 (50.0%) | No, 8/18 (44.4%) | No, 7/18 (38.9%) |
| For an Offer Sheet signed by a Restricted Free Agent with one or two Years of Service, what exception amount caps Salary plus Unlikely Bonuses in the first Salary Cap Year? | 28 | No, 9/28 (32.1%) | Yes, 10/28 (35.7%) | No, 15/28 (53.6%) | Yes, 10/28 (35.7%) | Yes, 7/28 (25.0%) |
| Under Article VII, Section 8(a), subject to Section 2(e), what percentage of that Salary Cap Year's Salary Cap is the aggregate cash limit a Team may pay or receive across trades during the year, including reimbursements for acquired players' Compensation obligations? | 25 | No, 0/25 (0.0%) | Yes, 1/25 (4.0%) | No, 2/25 (8.0%) | No, 1/25 (4.0%) | Yes, 1/25 (4.0%) |
| When a Qualifying Veteran Free Agent re-signs with his prior team using the Veteran Free Agent Exception, what salary limit bounds his first-year salary plus unlikely bonuses? Name the limit. | 91 | No, 19/91 (20.9%) | No, 14/91 (15.4%) | No, 21/91 (23.1%) | Yes, 21/91 (23.1%) | No, 15/91 (16.5%) |
| Under Article VII, Section 2(b)(1), what must a Team be using for its Team Salary to exceed the Salary Cap? | 215 | No, 46/215 (21.4%) | Yes, 54/215 (25.1%) | No, 65/215 (30.2%) | No, 58/215 (27.0%) | No, 47/215 (21.9%) |
| What is the maximum year-to-year change in regular salary on a standard player contract outside Qualifying and Early Qualifying Veteran Free Agent re-signings? Give the percentage of first-year regular salary. | 77 | No, 18/77 (23.4%) | No, 26/77 (33.8%) | No, 23/77 (29.9%) | No, 24/77 (31.2%) | Yes, 19/77 (24.7%) |
| What is the maximum year-to-year change in regular salary when a Qualifying or Early Qualifying Veteran Free Agent re-signs with his prior team outside the Bi-Annual, Mid-Level and sign-and-trade exceptions? Give the percentage of first-year regular salary. | 139 | No, 24/139 (17.3%) | No, 26/139 (18.7%) | No, 37/139 (26.6%) | Yes, 27/139 (19.4%) | Yes, 26/139 (18.7%) |
| Under Section 8(e)(1), what is the minimum number of Seasons, excluding any Option Year, required for a Veteran Free Agent’s contract signed with his Prior Team pursuant to an agreement for its subsequent trade? | 103 | No, 21/103 (20.4%) | Yes, 18/103 (17.5%) | Yes, 27/103 (26.2%) | Yes, 18/103 (17.5%) | No, 19/103 (18.4%) |

The per-rule rows report standalone recall and official accuracy on the same tagged cases. Tags can overlap. A correct verdict does not identify which individual rule was applied.

## 3.1 Accumulating contexts

Within each method and load, the score intersection covers all six strategies. Deltas compare each strategy to the relevant-paper-only adapter on identical questions. New reserve collections and the exploratory eight-paper pilots are shown separately.

| Sample | Method | Papers | Collections | Questions | joint | sequential | mean | sum | TIES | independent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| original | GA | 1 | 8 | 8 | 25.0% (+0.0 pp [+0.0 pp, +0.0 pp]) | 25.0% (+0.0 pp [+0.0 pp, +0.0 pp]) | 25.0% (+0.0 pp [+0.0 pp, +0.0 pp]) | 25.0% (+0.0 pp [+0.0 pp, +0.0 pp]) | 25.0% (+0.0 pp [+0.0 pp, +0.0 pp]) | 2/8 (25.0%) |
| original | LIFT | 1 | 8 | 8 | 12.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 12.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 12.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 12.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 12.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 1/8 (12.5%) |
| original | PD | 1 | 8 | 8 | 37.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 37.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 37.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 37.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 37.5% (+0.0 pp [+0.0 pp, +0.0 pp]) | 3/8 (37.5%) |
| original | GA | 2 | 8 | 21 | 19.0% (-9.5 pp [-19.2 pp, +0.0 pp]) | 19.0% (-9.5 pp [-19.2 pp, +0.0 pp]) | 23.8% (-4.8 pp [-13.0 pp, +0.0 pp]) | 0.0% (-28.6 pp [-46.2 pp, -10.0 pp]) | 23.8% (-4.8 pp [-13.0 pp, +0.0 pp]) | 6/21 (28.6%) |
| original | LIFT | 2 | 8 | 21 | 23.8% (+9.5 pp [+0.0 pp, +20.8 pp]) | 14.3% (+0.0 pp [-13.6 pp, +12.5 pp]) | 14.3% (+0.0 pp [+0.0 pp, +0.0 pp]) | 14.3% (+0.0 pp [+0.0 pp, +0.0 pp]) | 19.0% (+4.8 pp [+0.0 pp, +13.0 pp]) | 3/21 (14.3%) |
| original | PD | 2 | 8 | 21 | 28.6% (-4.8 pp [-13.0 pp, +0.0 pp]) | 38.1% (+4.8 pp [+0.0 pp, +13.0 pp]) | 28.6% (-4.8 pp [-13.0 pp, +0.0 pp]) | 23.8% (-9.5 pp [-22.2 pp, +0.0 pp]) | 23.8% (-9.5 pp [-16.7 pp, +0.0 pp]) | 7/21 (33.3%) |
| original | GA | 4 | 8 | 42 | 16.7% (-4.8 pp [-15.6 pp, +10.0 pp]) | 14.3% (-7.1 pp [-21.7 pp, +10.0 pp]) | 11.9% (-9.5 pp [-15.9 pp, -2.6 pp]) | 0.0% (-21.4 pp [-34.8 pp, -8.6 pp]) | 9.5% (-11.9 pp [-19.6 pp, -4.5 pp]) | 9/42 (21.4%) |
| original | LIFT | 4 | 8 | 42 | 16.7% (+2.4 pp [-7.7 pp, +12.2 pp]) | 7.1% (-7.1 pp [-13.0 pp, -2.2 pp]) | 16.7% (+2.4 pp [+0.0 pp, +6.7 pp]) | 7.1% (-7.1 pp [-13.5 pp, +0.0 pp]) | 9.5% (-4.8 pp [-11.4 pp, +0.0 pp]) | 6/42 (14.3%) |
| original | PD | 4 | 8 | 42 | 31.0% (-2.4 pp [-12.5 pp, +7.3 pp]) | 21.4% (-11.9 pp [-22.2 pp, +0.0 pp]) | 21.4% (-11.9 pp [-20.5 pp, -4.9 pp]) | 7.1% (-26.2 pp [-37.5 pp, -13.9 pp]) | 23.8% (-9.5 pp [-17.5 pp, +0.0 pp]) | 14/42 (33.3%) |
| reserve | GA | 2 | 4 | 13 | 7.7% (+0.0 pp [+0.0 pp, +0.0 pp]) | 23.1% (+15.4 pp [+0.0 pp, +40.0 pp]) | 7.7% (+0.0 pp [+0.0 pp, +0.0 pp]) | 7.7% (+0.0 pp [+0.0 pp, +0.0 pp]) | 7.7% (+0.0 pp [+0.0 pp, +0.0 pp]) | 1/13 (7.7%) |
| reserve | LIFT | 2 | 4 | 14 | 14.3% (+0.0 pp [+0.0 pp, +0.0 pp]) | 14.3% (+0.0 pp [+0.0 pp, +0.0 pp]) | 14.3% (+0.0 pp [+0.0 pp, +0.0 pp]) | 7.1% (-7.1 pp [-30.0 pp, +0.0 pp]) | 14.3% (+0.0 pp [+0.0 pp, +0.0 pp]) | 2/14 (14.3%) |
| reserve | PD | 2 | 4 | 14 | 14.3% (-21.4 pp [-50.0 pp, +0.0 pp]) | 14.3% (-21.4 pp [-50.0 pp, +0.0 pp]) | 14.3% (-21.4 pp [-50.0 pp, +0.0 pp]) | 14.3% (-21.4 pp [-66.7 pp, +14.3 pp]) | 28.6% (-7.1 pp [-33.3 pp, +14.3 pp]) | 5/14 (35.7%) |
| reserve | GA | 4 | 4 | 24 | 4.2% (+0.0 pp [+0.0 pp, +0.0 pp]) | 4.2% (+0.0 pp [+0.0 pp, +0.0 pp]) | 4.2% (+0.0 pp [+0.0 pp, +0.0 pp]) | 0.0% (-4.2 pp [-14.3 pp, +0.0 pp]) | 4.2% (+0.0 pp [+0.0 pp, +0.0 pp]) | 1/24 (4.2%) |
| reserve | LIFT | 4 | 4 | 24 | 12.5% (+4.2 pp [+0.0 pp, +14.3 pp]) | 12.5% (+4.2 pp [+0.0 pp, +12.5 pp]) | 8.3% (+0.0 pp [+0.0 pp, +0.0 pp]) | 4.2% (-4.2 pp [-14.3 pp, +0.0 pp]) | 8.3% (+0.0 pp [+0.0 pp, +0.0 pp]) | 2/24 (8.3%) |
| reserve | PD | 4 | 4 | 24 | 16.7% (-16.7 pp [-36.4 pp, +0.0 pp]) | 16.7% (-16.7 pp [-37.5 pp, +0.0 pp]) | 4.2% (-29.2 pp [-63.6 pp, +0.0 pp]) | 4.2% (-29.2 pp [-72.7 pp, +7.7 pp]) | 8.3% (-25.0 pp [-54.5 pp, +0.0 pp]) | 8/24 (33.3%) |
| eight-paper pilot | GA | 8 | 10 | 61 | 16.4% (-6.6 pp [-15.5 pp, +4.8 pp]) | 13.1% (-9.8 pp [-18.2 pp, +0.0 pp]) | 9.8% (-13.1 pp [-22.2 pp, -3.8 pp]) | 0.0% (-23.0 pp [-34.7 pp, -10.9 pp]) | 11.5% (-11.5 pp [-20.0 pp, -3.3 pp]) | 14/61 (23.0%) |
| eight-paper pilot | LIFT | 8 | 10 | 60 | 11.7% (-1.7 pp [-9.5 pp, +6.9 pp]) | 11.7% (-1.7 pp [-9.3 pp, +5.2 pp]) | 15.0% (+1.7 pp [-3.3 pp, +7.5 pp]) | 1.7% (-11.7 pp [-16.7 pp, -6.0 pp]) | 6.7% (-6.7 pp [-11.9 pp, -1.9 pp]) | 8/60 (13.3%) |
| eight-paper pilot | PD | 8 | 10 | 61 | 29.5% (-3.3 pp [-12.1 pp, +5.4 pp]) | 11.5% (-21.3 pp [-32.8 pp, -10.4 pp]) | 14.8% (-18.0 pp [-25.0 pp, -11.3 pp]) | 3.3% (-29.5 pp [-40.0 pp, -18.4 pp]) | 16.4% (-16.4 pp [-24.5 pp, -9.3 pp]) | 20/61 (32.8%) |


### Full-context ICL baseline

The base model sees all papers accumulated at that load in arrival order. Prompts exceeding the context window are unavailable. Accuracy uses determinate semantic grades. Comparisons use the same questions for ICL and all six adapter strategies within each row.

| Sample | Papers | Planned questions | Full-context outputs | ICL accuracy |
| --- | --- | --- | --- | --- |
| Original | 1 | 8 | 8 | 3/8 (37.5%) |
| Original | 2 | 21 | 21 | 10/21 (47.6%) |
| Original | 4 | 42 | 33 | 14/33 (42.4%) |
| Reserve | 2 | 14 | 14 | — (0 eligible) |
| Reserve | 4 | 24 | 24 | — (0 eligible) |
| Eight-paper pilot | 8 | 19 | 0 | — (0 eligible) |
| Matched eight-paper extension | 8 | 42 | 0 | — (0 eligible) |


| Sample | Papers | Method | Matched questions | ICL accuracy | joint | sequential | mean | sum | TIES | independent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original | 1 | GA | 8 | 3/8 (37.5%) | 25.0% | 25.0% | 25.0% | 25.0% | 25.0% | 25.0% |
| Original | 1 | LIFT | 8 | 3/8 (37.5%) | 12.5% | 12.5% | 12.5% | 12.5% | 12.5% | 12.5% |
| Original | 1 | PD | 8 | 3/8 (37.5%) | 37.5% | 37.5% | 37.5% | 37.5% | 37.5% | 37.5% |
| Original | 2 | GA | 21 | 10/21 (47.6%) | 19.0% | 19.0% | 23.8% | 0.0% | 23.8% | 28.6% |
| Original | 2 | LIFT | 21 | 10/21 (47.6%) | 23.8% | 14.3% | 14.3% | 14.3% | 19.0% | 14.3% |
| Original | 2 | PD | 21 | 10/21 (47.6%) | 28.6% | 38.1% | 28.6% | 23.8% | 23.8% | 33.3% |
| Original | 4 | GA | 33 | 14/33 (42.4%) | 15.2% | 15.2% | 9.1% | 0.0% | 6.1% | 18.2% |
| Original | 4 | LIFT | 33 | 14/33 (42.4%) | 18.2% | 6.1% | 15.2% | 6.1% | 9.1% | 12.1% |
| Original | 4 | PD | 33 | 14/33 (42.4%) | 33.3% | 24.2% | 24.2% | 6.1% | 24.2% | 33.3% |


### Matched four- and eight-paper capacity comparison

The same 42 questions from the original eight four-paper collections are asked at both loads. Four disjoint distractor papers extend each collection. Coverage and scores are reported as each strategy becomes available.

| Method | Strategy | Eight-paper outputs | Determinate pairs | Planned pairs |
| --- | --- | --- | --- | --- |
| GA | joint | 42 | 42 | 42 |
| GA | sequential | 42 | 42 | 42 |
| GA | mean | 42 | 42 | 42 |
| GA | sum | 42 | 42 | 42 |
| GA | TIES | 42 | 42 | 42 |
| GA | independent | 42 | 42 | 42 |
| LIFT | joint | 42 | 42 | 42 |
| LIFT | sequential | 42 | 42 | 42 |
| LIFT | mean | 42 | 42 | 42 |
| LIFT | sum | 42 | 41 | 42 |
| LIFT | TIES | 42 | 42 | 42 |
| LIFT | independent | 42 | 42 | 42 |
| PD | joint | 42 | 42 | 42 |
| PD | sequential | 42 | 42 | 42 |
| PD | mean | 42 | 42 | 42 |
| PD | sum | 42 | 42 | 42 |
| PD | TIES | 42 | 42 | 42 |
| PD | independent | 42 | 42 | 42 |


| Method | Strategy | Collections | Four papers | Eight papers | Eight minus four |
| --- | --- | --- | --- | --- | --- |
| GA | joint | 8 | 7/42 (16.7%) | 7/42 (16.7%) | +0.0 pp [+0.0 pp, +0.0 pp] |
| GA | sequential | 8 | 6/42 (14.3%) | 5/42 (11.9%) | -2.4 pp [-9.8 pp, +5.6 pp] |
| GA | mean | 8 | 5/42 (11.9%) | 4/42 (9.5%) | -2.4 pp [-6.7 pp, +0.0 pp] |
| GA | sum | 8 | 0/42 (0.0%) | 0/42 (0.0%) | +0.0 pp [+0.0 pp, +0.0 pp] |
| GA | TIES | 8 | 4/42 (9.5%) | 5/42 (11.9%) | +2.4 pp [+0.0 pp, +6.7 pp] |
| GA | independent | 8 | 9/42 (21.4%) | 9/42 (21.4%) | +0.0 pp [+0.0 pp, +0.0 pp] |
| LIFT | joint | 8 | 7/42 (16.7%) | 7/42 (16.7%) | +0.0 pp [-9.5 pp, +12.8 pp] |
| LIFT | sequential | 8 | 3/42 (7.1%) | 6/42 (14.3%) | +7.1 pp [+0.0 pp, +15.9 pp] |
| LIFT | mean | 8 | 7/42 (16.7%) | 8/42 (19.0%) | +2.4 pp [+0.0 pp, +7.5 pp] |
| LIFT | sum | 8 | 2/41 (4.9%) | 1/41 (2.4%) | -2.4 pp [-7.3 pp, +0.0 pp] |
| LIFT | TIES | 8 | 4/42 (9.5%) | 4/42 (9.5%) | +0.0 pp [+0.0 pp, +0.0 pp] |
| LIFT | independent | 8 | 6/42 (14.3%) | 6/42 (14.3%) | +0.0 pp [+0.0 pp, +0.0 pp] |
| PD | joint | 8 | 13/42 (31.0%) | 14/42 (33.3%) | +2.4 pp [+0.0 pp, +7.1 pp] |
| PD | sequential | 8 | 9/42 (21.4%) | 4/42 (9.5%) | -11.9 pp [-16.7 pp, -5.7 pp] |
| PD | mean | 8 | 9/42 (21.4%) | 7/42 (16.7%) | -4.8 pp [-15.4 pp, +0.0 pp] |
| PD | sum | 8 | 3/42 (7.1%) | 2/42 (4.8%) | -2.4 pp [-9.5 pp, +5.1 pp] |
| PD | TIES | 8 | 10/42 (23.8%) | 7/42 (16.7%) | -7.1 pp [-16.2 pp, +2.4 pp] |
| PD | independent | 8 | 14/42 (33.3%) | 14/42 (33.3%) | +0.0 pp [+0.0 pp, +0.0 pp] |

A second comparison uses the same questions at all three loads. Its planned cohort contains the 21 original two-paper questions.

| Method | Strategy | Collections | Two papers | Four papers | Eight papers |
| --- | --- | --- | --- | --- | --- |
| GA | joint | 8 | 4/21 (19.0%) | 3/21 (14.3%) | 3/21 (14.3%) |
| GA | sequential | 8 | 4/21 (19.0%) | 2/21 (9.5%) | 2/21 (9.5%) |
| GA | mean | 8 | 5/21 (23.8%) | 3/21 (14.3%) | 3/21 (14.3%) |
| GA | sum | 8 | 0/21 (0.0%) | 0/21 (0.0%) | 0/21 (0.0%) |
| GA | TIES | 8 | 5/21 (23.8%) | 3/21 (14.3%) | 3/21 (14.3%) |
| GA | independent | 8 | 6/21 (28.6%) | 6/21 (28.6%) | 6/21 (28.6%) |
| LIFT | joint | 8 | 5/21 (23.8%) | 3/21 (14.3%) | 2/21 (9.5%) |
| LIFT | sequential | 8 | 3/21 (14.3%) | 2/21 (9.5%) | 2/21 (9.5%) |
| LIFT | mean | 8 | 3/21 (14.3%) | 3/21 (14.3%) | 4/21 (19.0%) |
| LIFT | sum | 8 | 2/20 (10.0%) | 0/20 (0.0%) | 0/20 (0.0%) |
| LIFT | TIES | 8 | 4/21 (19.0%) | 2/21 (9.5%) | 2/21 (9.5%) |
| LIFT | independent | 8 | 3/21 (14.3%) | 3/21 (14.3%) | 3/21 (14.3%) |
| PD | joint | 8 | 6/21 (28.6%) | 7/21 (33.3%) | 7/21 (33.3%) |
| PD | sequential | 8 | 8/21 (38.1%) | 3/21 (14.3%) | 1/21 (4.8%) |
| PD | mean | 8 | 6/21 (28.6%) | 5/21 (23.8%) | 4/21 (19.0%) |
| PD | sum | 8 | 5/21 (23.8%) | 2/21 (9.5%) | 1/21 (4.8%) |
| PD | TIES | 8 | 5/21 (23.8%) | 4/21 (19.0%) | 3/21 (14.3%) |
| PD | independent | 8 | 7/21 (33.3%) | 7/21 (33.3%) | 7/21 (33.3%) |


| Expanded Qasper semantic coverage | Papers | joint | sequential | mean | sum | TIES | independent |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GA | 2 | 14/14 | 14/14 | 14/14 | 13/14 | 14/14 | 14/14 |
| GA | 4 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 |
| GA | 8 | 19/19 | 19/19 | 19/19 | 19/19 | 19/19 | 19/19 |
| LIFT | 2 | 14/14 | 14/14 | 14/14 | 14/14 | 14/14 | 14/14 |
| LIFT | 4 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 |
| LIFT | 8 | 19/19 | 19/19 | 19/19 | 19/19 | 19/19 | 19/19 |
| PD | 2 | 14/14 | 14/14 | 14/14 | 14/14 | 14/14 | 14/14 |
| PD | 4 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 | 24/24 |
| PD | 8 | 19/19 | 19/19 | 19/19 | 19/19 | 19/19 | 19/19 |

Coverage in this table means that the strategy and relevant-paper-only control both have determinate grades. The accuracy table requires a determinate grade for all six conditions.

| Eight-paper strategy at available coverage | Strategy | Matched questions | Accuracy | Relevant paper only | Accuracy Δ |
| --- | --- | --- | --- | --- | --- |
| GA | joint | 19 | 3/19 (15.8%) [5.5%, 37.6%] | 5/19 (26.3%) [11.8%, 48.8%] | -10.5 pp |
| GA | sequential | 19 | 3/19 (15.8%) [5.5%, 37.6%] | 5/19 (26.3%) [11.8%, 48.8%] | -10.5 pp |
| GA | mean | 19 | 2/19 (10.5%) [2.9%, 31.4%] | 5/19 (26.3%) [11.8%, 48.8%] | -15.8 pp |
| GA | sum | 19 | 0/19 (0.0%) [0.0%, 16.8%] | 5/19 (26.3%) [11.8%, 48.8%] | -26.3 pp |
| GA | TIES | 19 | 2/19 (10.5%) [2.9%, 31.4%] | 5/19 (26.3%) [11.8%, 48.8%] | -15.8 pp |
| LIFT | joint | 19 | 1/19 (5.3%) [0.9%, 24.6%] | 3/19 (15.8%) [5.5%, 37.6%] | -10.5 pp |
| LIFT | sequential | 19 | 2/19 (10.5%) [2.9%, 31.4%] | 3/19 (15.8%) [5.5%, 37.6%] | -5.3 pp |
| LIFT | mean | 19 | 2/19 (10.5%) [2.9%, 31.4%] | 3/19 (15.8%) [5.5%, 37.6%] | -5.3 pp |
| LIFT | sum | 19 | 0/19 (0.0%) [0.0%, 16.8%] | 3/19 (15.8%) [5.5%, 37.6%] | -15.8 pp |
| LIFT | TIES | 19 | 1/19 (5.3%) [0.9%, 24.6%] | 3/19 (15.8%) [5.5%, 37.6%] | -10.5 pp |
| PD | joint | 19 | 4/19 (21.1%) [8.5%, 43.3%] | 6/19 (31.6%) [15.4%, 54.0%] | -10.5 pp |
| PD | sequential | 19 | 3/19 (15.8%) [5.5%, 37.6%] | 6/19 (31.6%) [15.4%, 54.0%] | -15.8 pp |
| PD | mean | 19 | 2/19 (10.5%) [2.9%, 31.4%] | 6/19 (31.6%) [15.4%, 54.0%] | -21.1 pp |
| PD | sum | 19 | 0/19 (0.0%) [0.0%, 16.8%] | 6/19 (31.6%) [15.4%, 54.0%] | -31.6 pp |
| PD | TIES | 19 | 3/19 (15.8%) [5.5%, 37.6%] | 6/19 (31.6%) [15.4%, 54.0%] | -15.8 pp |


| Original token F1 | Papers | Questions | joint | sequential | mean | sum | TIES | independent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GA | 1 | 8 | 23.3% | 23.3% | 23.3% | 23.3% | 23.3% | 23.3% |
| GA | 2 | 21 | 16.1% | 15.2% | 15.7% | 0.0% | 15.8% | 21.6% |
| GA | 4 | 42 | 18.6% | 16.5% | 16.5% | 0.0% | 15.9% | 20.9% |
| LIFT | 1 | 8 | 13.6% | 13.6% | 13.6% | 13.6% | 13.6% | 13.6% |
| LIFT | 2 | 21 | 25.3% | 14.0% | 21.9% | 18.9% | 26.9% | 21.0% |
| LIFT | 4 | 42 | 21.3% | 12.4% | 19.1% | 8.4% | 13.8% | 22.4% |
| PD | 1 | 8 | 13.9% | 13.9% | 13.9% | 13.9% | 13.9% | 13.9% |
| PD | 2 | 21 | 15.8% | 17.7% | 16.2% | 13.1% | 18.1% | 18.6% |
| PD | 4 | 42 | 18.2% | 13.1% | 15.3% | 6.2% | 15.5% | 18.7% |


| Expanded native F1 on semantic sample | Papers | Questions | joint | sequential | mean | sum | TIES | independent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GA | 2 | 13 | 15.7% | 16.1% | 16.4% | 0.0% | 16.7% | 14.4% |
| GA | 4 | 24 | 12.6% | 12.6% | 13.7% | 0.0% | 12.6% | 14.8% |
| GA | 8 | 19 | 22.1% | 22.8% | 20.5% | 0.0% | 20.2% | 26.3% |
| LIFT | 2 | 14 | 13.9% | 22.9% | 18.0% | 8.5% | 15.0% | 20.8% |
| LIFT | 4 | 24 | 17.8% | 15.1% | 17.2% | 6.9% | 11.5% | 20.3% |
| LIFT | 8 | 19 | 9.5% | 13.4% | 18.6% | 0.0% | 8.8% | 22.4% |
| PD | 2 | 14 | 12.0% | 9.8% | 9.5% | 8.1% | 11.2% | 12.6% |
| PD | 4 | 24 | 13.9% | 10.2% | 10.0% | 4.5% | 11.4% | 15.3% |
| PD | 8 | 19 | 14.4% | 14.1% | 11.5% | 2.5% | 12.5% | 18.3% |

The eight-paper pilot extends pairs of the original collections. Several questions may share a paper or collection, so the two pilot collections are exploratory.

| Method | Position | Matched | Joint at four | Sequential at four | Sequential − Joint | Immediate checkpoint | Final on those questions | Initially correct lost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GA | 1 | 8 | 1/8 (12.5%) | 1/8 (12.5%) | +0.0 pp | 2/8 (25.0%) | 1/8 (12.5%) | 1/2 (50.0%) [9.5%, 90.5%] |
| GA | 2 | 13 | 2/13 (15.4%) | 1/13 (7.7%) | -7.7 pp | 2/13 (15.4%) | 1/13 (7.7%) | 1/2 (50.0%) [9.5%, 90.5%] |
| GA | 3 | 13 | 4/13 (30.8%) | 4/13 (30.8%) | +0.0 pp | 4/13 (30.8%) | 4/13 (30.8%) | 0/4 (0.0%) [0.0%, 49.0%] |
| GA | 4 | 8 | 0/8 (0.0%) | 0/8 (0.0%) | +0.0 pp | 0/8 (0.0%) | 0/8 (0.0%) | — (0 eligible) |
| LIFT | 1 | 8 | 2/8 (25.0%) | 1/8 (12.5%) | -12.5 pp | 1/8 (12.5%) | 1/8 (12.5%) | 0/1 (0.0%) [0.0%, 79.3%] |
| LIFT | 2 | 13 | 1/13 (7.7%) | 1/13 (7.7%) | +0.0 pp | 2/13 (15.4%) | 1/13 (7.7%) | 2/2 (100.0%) [34.2%, 100.0%] |
| LIFT | 3 | 13 | 4/13 (30.8%) | 1/13 (7.7%) | -23.1 pp | 3/13 (23.1%) | 1/13 (7.7%) | 2/3 (66.7%) [20.8%, 93.9%] |
| LIFT | 4 | 8 | 0/8 (0.0%) | 0/8 (0.0%) | +0.0 pp | 0/8 (0.0%) | 0/8 (0.0%) | — (0 eligible) |
| PD | 1 | 8 | 2/8 (25.0%) | 0/8 (0.0%) | -25.0 pp | 3/8 (37.5%) | 0/8 (0.0%) | 3/3 (100.0%) [43.9%, 100.0%] |
| PD | 2 | 13 | 5/13 (38.5%) | 3/13 (23.1%) | -15.4 pp | 6/13 (46.2%) | 3/13 (23.1%) | 4/6 (66.7%) [30.0%, 90.3%] |
| PD | 3 | 13 | 5/13 (38.5%) | 3/13 (23.1%) | -15.4 pp | 5/13 (38.5%) | 3/13 (23.1%) | 2/5 (40.0%) [11.8%, 76.9%] |
| PD | 4 | 8 | 1/8 (12.5%) | 3/8 (37.5%) | +25.0 pp | 2/8 (25.0%) | 3/8 (37.5%) | 0/2 (0.0%) [0.0%, 65.8%] |


| Sequential checkpoints at four papers | Matched questions | Immediate | Final | Initially correct lost | Initially incorrect recovered |
| --- | --- | --- | --- | --- | --- |
| GA | 42 | 8/42 (19.0%) [10.0%, 33.3%] | 6/42 (14.3%) [6.7%, 27.8%] | 2/8 (25.0%) [7.1%, 59.1%] | 0/34 (0.0%) [0.0%, 10.2%] |
| LIFT | 42 | 6/42 (14.3%) [6.7%, 27.8%] | 3/42 (7.1%) [2.5%, 19.0%] | 4/6 (66.7%) [30.0%, 90.3%] | 1/36 (2.8%) [0.5%, 14.2%] |
| PD | 42 | 16/42 (38.1%) [25.0%, 53.2%] | 9/42 (21.4%) [11.7%, 35.9%] | 9/16 (56.2%) [33.2%, 76.9%] | 2/26 (7.7%) [2.1%, 24.1%] |


### Full-context ICL at arrival versus after four papers

The ICL prompt contains all papers through the target paper's arrival, then all four papers. All methods use the same questions with determinate grades at both checkpoints. Fourth-paper questions are unchanged for ICL because their two prompts are identical.

| Method | Matched questions | At arrival | After four papers | Initially correct lost |
| --- | --- | --- | --- | --- |
| GA | 33 | 7/33 (21.2%) | 5/33 (15.2%) | 2/7 (28.6%) |
| LIFT | 33 | 5/33 (15.2%) | 2/33 (6.1%) | 4/5 (80.0%) |
| PD | 33 | 14/33 (42.4%) | 8/33 (24.2%) | 8/14 (57.1%) |
| ICL | 33 | 18/33 (54.5%) | 14/33 (42.4%) | 6/18 (33.3%) |

Matched questions by paper arrival: 1: 6, 2: 10, 3: 11, 4: 6.

| Original F1 by position | Positions | Questions | Joint | Sequential | Relevant paper only |
| --- | --- | --- | --- | --- | --- |
| GA | 1st–3rd | 34 | 22.1% | 19.4% | 24.0% |
| GA | 4th | 8 | 3.5% | 4.2% | 7.4% |
| LIFT | 1st–3rd | 34 | 23.8% | 13.2% | 23.9% |
| LIFT | 4th | 8 | 10.5% | 9.2% | 16.2% |
| PD | 1st–3rd | 34 | 19.0% | 13.0% | 21.3% |
| PD | 4th | 8 | 14.6% | 13.3% | 7.5% |

The saved four-paper aggregate uses eight collections and 42 questions. Its position breakdown has 34 earlier-paper questions and 8 fourth-paper questions, with the aggregate recovered by weighting by these counts. The intermediate checkpoint comparison uses each identical question after its own update and after the final update.
GA SUM at 2 papers produced 10/21 blank outputs and 2/21 length-capped outputs. The largest groups of identical first 50 characters contain 9, 1, 1 responses.
GA SUM at 4 papers produced 0/42 blank outputs and 37/42 length-capped outputs. The largest groups of identical first 50 characters contain 36, 2, 1 responses.

| GA parent adapters | Nonzero layer comparisons | Median SUM ÷ mean norm | Min to max |
| --- | --- | --- | --- |
| 2 | 384 | 2.0000× | 2.0000×–2.0000× |
| 4 | 384 | 4.0000× | 4.0000×–4.0000× |
| 8 | 320 | 8.0000× | 8.0000×–8.0000× |

Across the original 42 four-paper questions, LIFT and PD show the largest losses from the immediate to the final sequential checkpoint. The newest paper group has only eight questions. The reserve retention and eight-paper results are sensitive to the available paper collections.
SUM installs the unscaled sum of each adapter’s effective weight deltas. The same parent set therefore produces an update N times its arithmetic mean before the BF16 write. The 19 merge and sequential tests passed, including effective-delta arithmetic, exact restoration and global TIES. The output degeneration and norm ratios are consistent with amplification of the adapter update.

## 3.2 Combining independently written memories

The cross-group subset requires the two benchmark support passages to be in different title-based partitions. The full set also includes episodes with both supporting passages in the same partition.

### All 64 original episodes


| Condition | Episodes | Fact 1 | Fact 2 | Both facts | Joint | Joint given both facts | Joint given a missed fact | All three |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GA | 59 | 26/59 (44.1%) [32.2%, 56.7%] | 32/59 (54.2%) [41.7%, 66.3%] | 15/59 (25.4%) [16.1%, 37.8%] | 10/59 (16.9%) [9.5%, 28.5%] | 9/15 (60.0%) [35.7%, 80.2%] | 1/44 (2.3%) [0.4%, 11.8%] | 9/59 (15.3%) [8.2%, 26.5%] |
| GA-A | 59 | 24/59 (40.7%) [29.1%, 53.4%] | 25/59 (42.4%) [30.6%, 55.1%] | 14/59 (23.7%) [14.7%, 36.0%] | 9/59 (15.3%) [8.2%, 26.5%] | 4/14 (28.6%) [11.7%, 54.6%] | 5/45 (11.1%) [4.8%, 23.5%] | 4/59 (6.8%) [2.7%, 16.2%] |
| GA-B | 59 | 24/59 (40.7%) [29.1%, 53.4%] | 23/59 (39.0%) [27.6%, 51.7%] | 11/59 (18.6%) [10.7%, 30.4%] | 12/59 (20.3%) [12.0%, 32.3%] | 5/11 (45.5%) [21.3%, 72.0%] | 7/48 (14.6%) [7.2%, 27.2%] | 5/59 (8.5%) [3.7%, 18.4%] |
| GA-sequential | 59 | 27/59 (45.8%) [33.7%, 58.3%] | 26/59 (44.1%) [32.2%, 56.7%] | 15/59 (25.4%) [16.1%, 37.8%] | 11/59 (18.6%) [10.7%, 30.4%] | 6/15 (40.0%) [19.8%, 64.3%] | 5/44 (11.4%) [5.0%, 24.0%] | 6/59 (10.2%) [4.7%, 20.5%] |
| GA-mean | 59 | 27/59 (45.8%) [33.7%, 58.3%] | 26/59 (44.1%) [32.2%, 56.7%] | 15/59 (25.4%) [16.1%, 37.8%] | 12/59 (20.3%) [12.0%, 32.3%] | 4/15 (26.7%) [10.9%, 52.0%] | 8/44 (18.2%) [9.5%, 32.0%] | 4/59 (6.8%) [2.7%, 16.2%] |
| GA-sum | 59 | 4/59 (6.8%) [2.7%, 16.2%] | 1/59 (1.7%) [0.3%, 9.0%] | 0/59 (0.0%) [0.0%, 6.1%] | 2/59 (3.4%) [0.9%, 11.5%] | — (0 eligible) | 2/59 (3.4%) [0.9%, 11.5%] | 0/59 (0.0%) [0.0%, 6.1%] |
| GA-TIES | 59 | 30/59 (50.8%) [38.4%, 63.2%] | 28/59 (47.5%) [35.3%, 60.0%] | 17/59 (28.8%) [18.8%, 41.4%] | 11/59 (18.6%) [10.7%, 30.4%] | 4/17 (23.5%) [9.6%, 47.3%] | 7/42 (16.7%) [8.3%, 30.6%] | 4/59 (6.8%) [2.7%, 16.2%] |
| LIFT | 59 | 41/59 (69.5%) [56.9%, 79.7%] | 40/59 (67.8%) [55.1%, 78.3%] | 26/59 (44.1%) [32.2%, 56.7%] | 18/59 (30.5%) [20.3%, 43.1%] | 14/26 (53.8%) [35.5%, 71.2%] | 4/33 (12.1%) [4.8%, 27.3%] | 14/59 (23.7%) [14.7%, 36.0%] |
| LIFT-A | 59 | 30/59 (50.8%) [38.4%, 63.2%] | 31/59 (52.5%) [40.0%, 64.7%] | 15/59 (25.4%) [16.1%, 37.8%] | 13/59 (22.0%) [13.4%, 34.1%] | 5/15 (33.3%) [15.2%, 58.3%] | 8/44 (18.2%) [9.5%, 32.0%] | 5/59 (8.5%) [3.7%, 18.4%] |
| LIFT-B | 59 | 32/59 (54.2%) [41.7%, 66.3%] | 28/59 (47.5%) [35.3%, 60.0%] | 15/59 (25.4%) [16.1%, 37.8%] | 15/59 (25.4%) [16.1%, 37.8%] | 9/15 (60.0%) [35.7%, 80.2%] | 6/44 (13.6%) [6.4%, 26.7%] | 9/59 (15.3%) [8.2%, 26.5%] |
| LIFT-sequential | 59 | 35/59 (59.3%) [46.6%, 70.9%] | 36/59 (61.0%) [48.3%, 72.4%] | 20/59 (33.9%) [23.1%, 46.6%] | 17/59 (28.8%) [18.8%, 41.4%] | 8/20 (40.0%) [21.9%, 61.3%] | 9/39 (23.1%) [12.6%, 38.3%] | 8/59 (13.6%) [7.0%, 24.5%] |
| LIFT-mean | 59 | 41/59 (69.5%) [56.9%, 79.7%] | 39/59 (66.1%) [53.4%, 76.9%] | 28/59 (47.5%) [35.3%, 60.0%] | 19/59 (32.2%) [21.7%, 44.9%] | 11/28 (39.3%) [23.6%, 57.6%] | 8/31 (25.8%) [13.7%, 43.2%] | 11/59 (18.6%) [10.7%, 30.4%] |
| LIFT-sum | 59 | 35/59 (59.3%) [46.6%, 70.9%] | 37/59 (62.7%) [50.0%, 73.9%] | 23/59 (39.0%) [27.6%, 51.7%] | 17/59 (28.8%) [18.8%, 41.4%] | 10/23 (43.5%) [25.6%, 63.2%] | 7/36 (19.4%) [9.8%, 35.0%] | 10/59 (16.9%) [9.5%, 28.5%] |
| LIFT-TIES | 59 | 41/59 (69.5%) [56.9%, 79.7%] | 37/59 (62.7%) [50.0%, 73.9%] | 27/59 (45.8%) [33.7%, 58.3%] | 19/59 (32.2%) [21.7%, 44.9%] | 10/27 (37.0%) [21.5%, 55.8%] | 9/32 (28.1%) [15.6%, 45.4%] | 10/59 (16.9%) [9.5%, 28.5%] |
| PD | 59 | 38/59 (64.4%) [51.7%, 75.4%] | 37/59 (62.7%) [50.0%, 73.9%] | 21/59 (35.6%) [24.6%, 48.3%] | 25/59 (42.4%) [30.6%, 55.1%] | 16/21 (76.2%) [54.9%, 89.4%] | 9/38 (23.7%) [13.0%, 39.2%] | 16/59 (27.1%) [17.4%, 39.6%] |
| PD-A | 59 | 31/59 (52.5%) [40.0%, 64.7%] | 33/59 (55.9%) [43.3%, 67.8%] | 19/59 (32.2%) [21.7%, 44.9%] | 18/59 (30.5%) [20.3%, 43.1%] | 11/19 (57.9%) [36.3%, 76.9%] | 7/40 (17.5%) [8.7%, 31.9%] | 11/59 (18.6%) [10.7%, 30.4%] |
| PD-B | 59 | 31/59 (52.5%) [40.0%, 64.7%] | 29/59 (49.2%) [36.8%, 61.6%] | 18/59 (30.5%) [20.3%, 43.1%] | 18/59 (30.5%) [20.3%, 43.1%] | 12/18 (66.7%) [43.7%, 83.7%] | 6/41 (14.6%) [6.9%, 28.4%] | 12/59 (20.3%) [12.0%, 32.3%] |
| PD-sequential | 59 | 41/59 (69.5%) [56.9%, 79.7%] | 43/59 (72.9%) [60.4%, 82.6%] | 30/59 (50.8%) [38.4%, 63.2%] | 23/59 (39.0%) [27.6%, 51.7%] | 18/30 (60.0%) [42.3%, 75.4%] | 5/29 (17.2%) [7.6%, 34.5%] | 18/59 (30.5%) [20.3%, 43.1%] |
| PD-mean | 59 | 36/59 (61.0%) [48.3%, 72.4%] | 36/59 (61.0%) [48.3%, 72.4%] | 21/59 (35.6%) [24.6%, 48.3%] | 21/59 (35.6%) [24.6%, 48.3%] | 14/21 (66.7%) [45.4%, 82.8%] | 7/38 (18.4%) [9.2%, 33.4%] | 14/59 (23.7%) [14.7%, 36.0%] |
| PD-sum | 59 | 40/59 (67.8%) [55.1%, 78.3%] | 38/59 (64.4%) [51.7%, 75.4%] | 25/59 (42.4%) [30.6%, 55.1%] | 18/59 (30.5%) [20.3%, 43.1%] | 11/25 (44.0%) [26.7%, 62.9%] | 7/34 (20.6%) [10.3%, 36.8%] | 11/59 (18.6%) [10.7%, 30.4%] |
| PD-TIES | 59 | 39/59 (66.1%) [53.4%, 76.9%] | 38/59 (64.4%) [51.7%, 75.4%] | 25/59 (42.4%) [30.6%, 55.1%] | 22/59 (37.3%) [26.1%, 50.0%] | 15/25 (60.0%) [40.7%, 76.6%] | 7/34 (20.6%) [10.3%, 36.8%] | 15/59 (25.4%) [16.1%, 37.8%] |

All 21 conditions share the same 59 evaluable episodes.

### 32 cross-group episodes


| Condition | Episodes | Fact 1 | Fact 2 | Both facts | Joint | Joint given both facts | Joint given a missed fact | All three |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GA | 28 | 12/28 (42.9%) [26.5%, 60.9%] | 14/28 (50.0%) [32.6%, 67.4%] | 6/28 (21.4%) [10.2%, 39.5%] | 4/28 (14.3%) [5.7%, 31.5%] | 3/6 (50.0%) [18.8%, 81.2%] | 1/22 (4.5%) [0.8%, 21.8%] | 3/28 (10.7%) [3.7%, 27.2%] |
| GA-A | 28 | 10/28 (35.7%) [20.7%, 54.2%] | 11/28 (39.3%) [23.6%, 57.6%] | 6/28 (21.4%) [10.2%, 39.5%] | 5/28 (17.9%) [7.9%, 35.6%] | 2/6 (33.3%) [9.7%, 70.0%] | 3/22 (13.6%) [4.7%, 33.3%] | 2/28 (7.1%) [2.0%, 22.6%] |
| GA-B | 28 | 11/28 (39.3%) [23.6%, 57.6%] | 11/28 (39.3%) [23.6%, 57.6%] | 5/28 (17.9%) [7.9%, 35.6%] | 5/28 (17.9%) [7.9%, 35.6%] | 2/5 (40.0%) [11.8%, 76.9%] | 3/23 (13.0%) [4.5%, 32.1%] | 2/28 (7.1%) [2.0%, 22.6%] |
| GA-sequential | 28 | 12/28 (42.9%) [26.5%, 60.9%] | 11/28 (39.3%) [23.6%, 57.6%] | 5/28 (17.9%) [7.9%, 35.6%] | 4/28 (14.3%) [5.7%, 31.5%] | 1/5 (20.0%) [3.6%, 62.4%] | 3/23 (13.0%) [4.5%, 32.1%] | 1/28 (3.6%) [0.6%, 17.7%] |
| GA-mean | 28 | 11/28 (39.3%) [23.6%, 57.6%] | 11/28 (39.3%) [23.6%, 57.6%] | 5/28 (17.9%) [7.9%, 35.6%] | 6/28 (21.4%) [10.2%, 39.5%] | 1/5 (20.0%) [3.6%, 62.4%] | 5/23 (21.7%) [9.7%, 41.9%] | 1/28 (3.6%) [0.6%, 17.7%] |
| GA-sum | 28 | 3/28 (10.7%) [3.7%, 27.2%] | 1/28 (3.6%) [0.6%, 17.7%] | 0/28 (0.0%) [0.0%, 12.1%] | 1/28 (3.6%) [0.6%, 17.7%] | — (0 eligible) | 1/28 (3.6%) [0.6%, 17.7%] | 0/28 (0.0%) [0.0%, 12.1%] |
| GA-TIES | 28 | 14/28 (50.0%) [32.6%, 67.4%] | 11/28 (39.3%) [23.6%, 57.6%] | 6/28 (21.4%) [10.2%, 39.5%] | 5/28 (17.9%) [7.9%, 35.6%] | 1/6 (16.7%) [3.0%, 56.4%] | 4/22 (18.2%) [7.3%, 38.5%] | 1/28 (3.6%) [0.6%, 17.7%] |
| LIFT | 28 | 19/28 (67.9%) [49.3%, 82.1%] | 19/28 (67.9%) [49.3%, 82.1%] | 12/28 (42.9%) [26.5%, 60.9%] | 8/28 (28.6%) [15.3%, 47.1%] | 5/12 (41.7%) [19.3%, 68.0%] | 3/16 (18.8%) [6.6%, 43.0%] | 5/28 (17.9%) [7.9%, 35.6%] |
| LIFT-A | 28 | 13/28 (46.4%) [29.5%, 64.2%] | 16/28 (57.1%) [39.1%, 73.5%] | 6/28 (21.4%) [10.2%, 39.5%] | 8/28 (28.6%) [15.3%, 47.1%] | 1/6 (16.7%) [3.0%, 56.4%] | 7/22 (31.8%) [16.4%, 52.7%] | 1/28 (3.6%) [0.6%, 17.7%] |
| LIFT-B | 28 | 16/28 (57.1%) [39.1%, 73.5%] | 10/28 (35.7%) [20.7%, 54.2%] | 4/28 (14.3%) [5.7%, 31.5%] | 6/28 (21.4%) [10.2%, 39.5%] | 3/4 (75.0%) [30.1%, 95.4%] | 3/24 (12.5%) [4.3%, 31.0%] | 3/28 (10.7%) [3.7%, 27.2%] |
| LIFT-sequential | 28 | 17/28 (60.7%) [42.4%, 76.4%] | 17/28 (60.7%) [42.4%, 76.4%] | 10/28 (35.7%) [20.7%, 54.2%] | 6/28 (21.4%) [10.2%, 39.5%] | 3/10 (30.0%) [10.8%, 60.3%] | 3/18 (16.7%) [5.8%, 39.2%] | 3/28 (10.7%) [3.7%, 27.2%] |
| LIFT-mean | 28 | 19/28 (67.9%) [49.3%, 82.1%] | 16/28 (57.1%) [39.1%, 73.5%] | 12/28 (42.9%) [26.5%, 60.9%] | 8/28 (28.6%) [15.3%, 47.1%] | 2/12 (16.7%) [4.7%, 44.8%] | 6/16 (37.5%) [18.5%, 61.4%] | 2/28 (7.1%) [2.0%, 22.6%] |
| LIFT-sum | 28 | 16/28 (57.1%) [39.1%, 73.5%] | 18/28 (64.3%) [45.8%, 79.3%] | 10/28 (35.7%) [20.7%, 54.2%] | 8/28 (28.6%) [15.3%, 47.1%] | 3/10 (30.0%) [10.8%, 60.3%] | 5/18 (27.8%) [12.5%, 50.9%] | 3/28 (10.7%) [3.7%, 27.2%] |
| LIFT-TIES | 28 | 19/28 (67.9%) [49.3%, 82.1%] | 15/28 (53.6%) [35.8%, 70.5%] | 11/28 (39.3%) [23.6%, 57.6%] | 9/28 (32.1%) [17.9%, 50.7%] | 2/11 (18.2%) [5.1%, 47.7%] | 7/17 (41.2%) [21.6%, 64.0%] | 2/28 (7.1%) [2.0%, 22.6%] |
| PD | 28 | 16/28 (57.1%) [39.1%, 73.5%] | 16/28 (57.1%) [39.1%, 73.5%] | 8/28 (28.6%) [15.3%, 47.1%] | 12/28 (42.9%) [26.5%, 60.9%] | 6/8 (75.0%) [40.9%, 92.9%] | 6/20 (30.0%) [14.5%, 51.9%] | 6/28 (21.4%) [10.2%, 39.5%] |
| PD-A | 28 | 13/28 (46.4%) [29.5%, 64.2%] | 15/28 (53.6%) [35.8%, 70.5%] | 7/28 (25.0%) [12.7%, 43.4%] | 6/28 (21.4%) [10.2%, 39.5%] | 2/7 (28.6%) [8.2%, 64.1%] | 4/21 (19.0%) [7.7%, 40.0%] | 2/28 (7.1%) [2.0%, 22.6%] |
| PD-B | 28 | 12/28 (42.9%) [26.5%, 60.9%] | 11/28 (39.3%) [23.6%, 57.6%] | 6/28 (21.4%) [10.2%, 39.5%] | 8/28 (28.6%) [15.3%, 47.1%] | 5/6 (83.3%) [43.6%, 97.0%] | 3/22 (13.6%) [4.7%, 33.3%] | 5/28 (17.9%) [7.9%, 35.6%] |
| PD-sequential | 28 | 19/28 (67.9%) [49.3%, 82.1%] | 20/28 (71.4%) [52.9%, 84.7%] | 13/28 (46.4%) [29.5%, 64.2%] | 10/28 (35.7%) [20.7%, 54.2%] | 7/13 (53.8%) [29.1%, 76.8%] | 3/15 (20.0%) [7.0%, 45.2%] | 7/28 (25.0%) [12.7%, 43.4%] |
| PD-mean | 28 | 15/28 (53.6%) [35.8%, 70.5%] | 16/28 (57.1%) [39.1%, 73.5%] | 7/28 (25.0%) [12.7%, 43.4%] | 8/28 (28.6%) [15.3%, 47.1%] | 4/7 (57.1%) [25.0%, 84.2%] | 4/21 (19.0%) [7.7%, 40.0%] | 4/28 (14.3%) [5.7%, 31.5%] |
| PD-sum | 28 | 18/28 (64.3%) [45.8%, 79.3%] | 18/28 (64.3%) [45.8%, 79.3%] | 10/28 (35.7%) [20.7%, 54.2%] | 8/28 (28.6%) [15.3%, 47.1%] | 5/10 (50.0%) [23.7%, 76.3%] | 3/18 (16.7%) [5.8%, 39.2%] | 5/28 (17.9%) [7.9%, 35.6%] |
| PD-TIES | 28 | 17/28 (60.7%) [42.4%, 76.4%] | 18/28 (64.3%) [45.8%, 79.3%] | 11/28 (39.3%) [23.6%, 57.6%] | 8/28 (28.6%) [15.3%, 47.1%] | 4/11 (36.4%) [15.2%, 64.6%] | 4/17 (23.5%) [9.6%, 47.3%] | 4/28 (14.3%) [5.7%, 31.5%] |

All 21 conditions share the same 28 evaluable episodes.

| The same joint-adaptation outputs | Original 64 joint F1 | Cross-group 32 joint F1 |
| --- | --- | --- |
| GA | 18.2% | 16.7% |
| LIFT | 29.8% | 30.8% |
| PD | 16.0% | 15.7% |

The joint-adaptation rows reuse the same generation for an episode across these sections, including the same source, distractors, prompt and native scorer. Changing from all episodes to the cross-group episodes changes the cohort only. For PD the same generations score 16.0 F1 across 64 and 15.7 F1 on the cross-group 32. The PD merge results below are keyed to the saved condition labels.

| Saved cross-group F1 | Joint | Sequential | Mean | SUM | TIES |
| --- | --- | --- | --- | --- | --- |
| GA | 16.7% | 15.0% | 20.5% | 4.9% | 18.1% |
| LIFT | 30.8% | 26.3% | 27.9% | 25.8% | 28.0% |
| PD | 15.7% | 11.9% | 8.1% | 13.3% | 12.2% |

The saved PD mean and SUM scores are 8.1 and 13.3 F1. The pinned scorer gives 16.7 F1 for GA joint on the 32 saved outputs.

| Cross-group paired contrast | Strategy | Matched episodes | Joint accuracy Δ vs joint writing | Joint accuracy when both setups recall both hops, joint writing | Joint accuracy when both setups recall both hops, tested strategy |
| --- | --- | --- | --- | --- | --- |
| GA | mean | 28 | +7.1 pp [+0.0 pp, +17.9 pp] | 1/4 (25.0%) [4.6%, 69.9%] | 1/4 (25.0%) [4.6%, 69.9%] |
| GA | sum | 28 | -10.7 pp [-25.0 pp, +0.0 pp] | — (0 eligible) | — (0 eligible) |
| GA | TIES | 28 | +3.6 pp [+0.0 pp, +10.7 pp] | 1/4 (25.0%) [4.6%, 69.9%] | 1/4 (25.0%) [4.6%, 69.9%] |
| GA | sequential | 28 | +0.0 pp [+0.0 pp, +0.0 pp] | 1/4 (25.0%) [4.6%, 69.9%] | 1/4 (25.0%) [4.6%, 69.9%] |
| LIFT | mean | 28 | +0.0 pp [-21.4 pp, +21.4 pp] | 2/8 (25.0%) [7.1%, 59.1%] | 2/8 (25.0%) [7.1%, 59.1%] |
| LIFT | sum | 28 | +0.0 pp [-21.4 pp, +21.4 pp] | 3/8 (37.5%) [13.7%, 69.4%] | 3/8 (37.5%) [13.7%, 69.4%] |
| LIFT | TIES | 28 | +3.6 pp [-21.4 pp, +28.6 pp] | 1/7 (14.3%) [2.6%, 51.3%] | 2/7 (28.6%) [8.2%, 64.1%] |
| LIFT | sequential | 28 | -7.1 pp [-28.6 pp, +10.7 pp] | 2/4 (50.0%) [15.0%, 85.0%] | 1/4 (25.0%) [4.6%, 69.9%] |
| PD | mean | 28 | -14.3 pp [-32.1 pp, +0.0 pp] | 4/5 (80.0%) [37.6%, 96.4%] | 3/5 (60.0%) [23.1%, 88.2%] |
| PD | sum | 28 | -14.3 pp [-28.6 pp, -3.6 pp] | 4/5 (80.0%) [37.6%, 96.4%] | 3/5 (60.0%) [23.1%, 88.2%] |
| PD | TIES | 28 | -14.3 pp [-28.6 pp, -3.6 pp] | 5/6 (83.3%) [43.6%, 97.0%] | 3/6 (50.0%) [18.8%, 81.2%] |
| PD | sequential | 28 | -7.1 pp [-21.4 pp, +7.1 pp] | 6/7 (85.7%) [48.7%, 97.4%] | 5/7 (71.4%) [35.9%, 91.8%] |

The last two columns condition on both methods answering both facts on the same episode. This controls the selection of episodes in that comparison. Some intersections are very small.
For cross-group LIFT, mean merging and joint writing recall both facts on 12/28 episodes each, while joint success conditional on both facts is 2/12 and 5/12 respectively. For GA, SUM records no episodes with both hops correct. Those two observations separate poor recall from difficulty using independently accessible facts to answer the original question. Small conditional samples limit the precision of the comparison.

## 4 Selective adaptation and general capabilities

Each comparison uses the same question and Qasper anchor for all four article/adaptation arms, and the original Base answer on that question. The Base answer is reused across anchors. The delta’s 95% interval bootstraps independently adapted anchor documents.

| Benchmark | Condition | Anchors | Unique questions | Paired reads | Base | After | After − Base | Regression among Base-correct | Recovery among Base-incorrect |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MMLU-Pro | Base+article | 6 | 294 | 1764 | 29.6% | 27.3% | -2.3 pp [-4.0 pp, -0.7 pp] | 156/522 (29.9%) [26.1%, 33.9%] | 115/1242 (9.3%) [7.8%, 11.0%] |
| MMLU-Pro | GA | 6 | 294 | 1764 | 29.6% | 15.1% | -14.5 pp [-17.5 pp, -11.8 pp] | 376/522 (72.0%) [68.0%, 75.7%] | 121/1242 (9.7%) [8.2%, 11.5%] |
| MMLU-Pro | LIFT | 6 | 294 | 1764 | 29.6% | 20.9% | -8.7 pp [-10.0 pp, -7.5 pp] | 291/522 (55.7%) [51.5%, 60.0%] | 137/1242 (11.0%) [9.4%, 12.9%] |
| MMLU-Pro | PD | 6 | 294 | 1764 | 29.6% | 29.7% | +0.1 pp [-0.9 pp, +1.0 pp] | 156/522 (29.9%) [26.1%, 33.9%] | 158/1242 (12.7%) [11.0%, 14.7%] |
| IFEval prompt strict | Base+article | 6 | 300 | 1800 | 52.0% | 47.6% | -4.4 pp [-6.1 pp, -2.4 pp] | 220/936 (23.5%) [20.9%, 26.3%] | 140/864 (16.2%) [13.9%, 18.8%] |
| IFEval prompt strict | GA | 6 | 300 | 1800 | 52.0% | 33.6% | -18.4 pp [-20.1 pp, -16.8 pp] | 496/936 (53.0%) [49.8%, 56.2%] | 164/864 (19.0%) [16.5%, 21.7%] |
| IFEval prompt strict | LIFT | 6 | 300 | 1800 | 52.0% | 49.8% | -2.2 pp [-3.6 pp, -0.8 pp] | 288/936 (30.8%) [27.9%, 33.8%] | 248/864 (28.7%) [25.8%, 31.8%] |
| IFEval prompt strict | PD | 6 | 300 | 1800 | 52.0% | 48.1% | -3.9 pp [-6.3 pp, -2.2 pp] | 232/936 (24.8%) [22.1%, 27.7%] | 162/864 (18.8%) [16.3%, 21.5%] |
| IFEval prompt loose | Base+article | 6 | 300 | 1800 | 57.7% | 50.9% | -6.7 pp [-8.4 pp, -5.1 pp] | 245/1038 (23.6%) [21.1%, 26.3%] | 124/762 (16.3%) [13.8%, 19.1%] |
| IFEval prompt loose | GA | 6 | 300 | 1800 | 57.7% | 35.3% | -22.4 pp [-23.7 pp, -21.0 pp] | 553/1038 (53.3%) [50.2%, 56.3%] | 150/762 (19.7%) [17.0%, 22.7%] |
| IFEval prompt loose | LIFT | 6 | 300 | 1800 | 57.7% | 51.1% | -6.6 pp [-7.8 pp, -5.4 pp] | 319/1038 (30.7%) [28.0%, 33.6%] | 201/762 (26.4%) [23.4%, 29.6%] |
| IFEval prompt loose | PD | 6 | 300 | 1800 | 57.7% | 50.2% | -7.5 pp [-9.7 pp, -5.7 pp] | 265/1038 (25.5%) [23.0%, 28.3%] | 130/762 (17.1%) [14.6%, 19.9%] |
| GSM8K-Platinum strict | Base+article | 6 | 300 | 1800 | 38.7% | 19.6% | -19.1 pp [-22.2 pp, -15.7 pp] | 430/696 (61.8%) [58.1%, 65.3%] | 87/1104 (7.9%) [6.4%, 9.6%] |
| GSM8K-Platinum strict | GA | 6 | 300 | 1800 | 38.7% | 0.0% | -38.7 pp [-38.7 pp, -38.7 pp] | 696/696 (100.0%) [99.5%, 100.0%] | 0/1104 (0.0%) [0.0%, 0.3%] |
| GSM8K-Platinum strict | LIFT | 6 | 300 | 1800 | 38.7% | 14.1% | -24.6 pp [-31.2 pp, -18.7 pp] | 513/696 (73.7%) [70.3%, 76.8%] | 71/1104 (6.4%) [5.1%, 8.0%] |
| GSM8K-Platinum strict | PD | 6 | 300 | 1800 | 38.7% | 31.7% | -7.0 pp [-13.1 pp, -1.3 pp] | 291/696 (41.8%) [38.2%, 45.5%] | 165/1104 (14.9%) [13.0%, 17.2%] |
| GSM8K-Platinum flexible | Base+article | 6 | 300 | 1800 | 47.3% | 41.2% | -6.1 pp [-8.0 pp, -4.2 pp] | 271/852 (31.8%) [28.8%, 35.0%] | 161/948 (17.0%) [14.7%, 19.5%] |
| GSM8K-Platinum flexible | GA | 6 | 300 | 1800 | 47.3% | 24.5% | -22.8 pp [-27.4 pp, -17.9 pp] | 531/852 (62.3%) [59.0%, 65.5%] | 120/948 (12.7%) [10.7%, 14.9%] |
| GSM8K-Platinum flexible | LIFT | 6 | 300 | 1800 | 47.3% | 25.9% | -21.4 pp [-27.8 pp, -16.3 pp] | 484/852 (56.8%) [53.5%, 60.1%] | 99/948 (10.4%) [8.7%, 12.6%] |
| GSM8K-Platinum flexible | PD | 6 | 300 | 1800 | 47.3% | 41.7% | -5.6 pp [-7.0 pp, -4.2 pp] | 262/852 (30.8%) [27.7%, 33.9%] | 161/948 (17.0%) [14.7%, 19.5%] |

Each of GA, LIFT and PD was evaluated after separately adapting to six Qasper papers. The article-only baseline adds the paper to the prompt. A check on equality of the complete case sets is applied before all comparisons.

| Independent scoring replay | Checked metric values | Disagreements |
| --- | --- | --- |
| ifeval | 30000 | 0 |
| mmlu_pro | 14700 | 0 |
| platinum | 37500 | 0 |


| MMLU-Pro extraction route | Readouts |
| --- | --- |
| Answer colon fallback | 15 |
| First explicit answer | 5254 |
| Last uppercase letter fallback | 1130 |
| No extracted answer | 951 |


| MMLU errors on Base-correct items | First explicit answer | Answer colon fallback | Last uppercase letter fallback | No extracted answer |
| --- | --- | --- | --- | --- |
| Base+article | 124 | 2 | 22 | 8 |
| GA | 145 | 0 | 67 | 164 |
| LIFT | 142 | 0 | 52 | 97 |
| PD | 118 | 0 | 13 | 25 |

MMLU-Pro uses the pinned authors’ extractor. Its last-letter fallback can pick up an incidental letter. The local metric counts missing extracted choices as incorrect. The authors’ standalone evaluation script falls back to random guessing in that case. The table of regressions includes cases with an explicitly formatted answer that selected a wrong option. GSM8K-Platinum strict uses the first number following the four-hash marker. Flexible uses the final numeric match, whether or not the marker occurs. Both strip dollar signs, commas and trailing periods and count length-capped outputs as incorrect, unless a recognized textual stop precedes the cap. Removing the cap rule would rescue 0 strict and 1 flexible responses in the replay. IFEval uses the official prompt strict and loose rules. The replay also checks both instruction-level metrics.

## 5 Computational efficiency

The quality table uses natural, standard-length generations on the same questions in all eight conditions. Token counts include the complete prompt and generated token IDs, including an EOS token when present. The timing workload uses fixed 32-token decoding on one document per benchmark.

| Benchmark | Condition | Questions | Mean prompt tokens | Mean generated tokens | Mean total tokens | At generation cap | Original F1 | Semantic accuracy | Semantic Δ vs Base+BM25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| multifieldqa_en | ICL | 149 | 7924.2 | 36.6 | 7960.8 | 35/149 (23.5%) | 47.8% | 124/149 (83.2%) [76.4%, 88.4%] | +11.4 pp [+4.6 pp, +18.1 pp] |
| multifieldqa_en | Base+BM25 | 149 | 1091.3 | 36.6 | 1127.9 | 37/149 (24.8%) | 45.4% | 107/149 (71.8%) [64.1%, 78.4%] | +0.0 pp [+0.0 pp, +0.0 pp] |
| multifieldqa_en | GA | 149 | 56.2 | 14.1 | 70.2 | 3/149 (2.0%) | 19.3% | 27/149 (18.1%) [12.8%, 25.1%] | -53.7 pp [-61.9 pp, -44.8 pp] |
| multifieldqa_en | LIFT | 149 | 56.2 | 11.1 | 67.2 | 0/149 (0.0%) | 40.0% | 66/149 (44.3%) [36.6%, 52.3%] | -27.5 pp [-35.8 pp, -18.1 pp] |
| multifieldqa_en | PD | 149 | 56.2 | 36.2 | 92.4 | 32/149 (21.5%) | 32.5% | 64/149 (43.0%) [35.3%, 51.0%] | -28.9 pp [-37.9 pp, -19.5 pp] |
| multifieldqa_en | GA+BM25 | 149 | 1091.3 | 20.1 | 1111.4 | 9/149 (6.0%) | 46.5% | 94/149 (63.1%) [55.1%, 70.4%] | -8.7 pp [-15.5 pp, -2.1 pp] |
| multifieldqa_en | LIFT+BM25 | 149 | 1091.3 | 15.2 | 1106.5 | 1/149 (0.7%) | 50.8% | 98/149 (65.8%) [57.8%, 72.9%] | -6.0 pp [-10.9 pp, -1.4 pp] |
| multifieldqa_en | PD+BM25 | 149 | 1091.3 | 36.1 | 1127.4 | 37/149 (24.8%) | 44.8% | 109/149 (73.2%) [65.5%, 79.6%] | +1.3 pp [-3.2 pp, +6.2 pp] |
| qasper | ICL | 195 | 5630.1 | 36.5 | 5666.6 | 1/195 (0.5%) | 28.8% | 96/195 (49.2%) [42.3%, 56.2%] | +13.8 pp [+8.2 pp, +19.4 pp] |
| qasper | Base+BM25 | 195 | 1209.0 | 32.9 | 1241.9 | 4/195 (2.1%) | 23.4% | 69/195 (35.4%) [29.0%, 42.3%] | +0.0 pp [+0.0 pp, +0.0 pp] |
| qasper | GA | 195 | 186.1 | 11.0 | 197.0 | 1/195 (0.5%) | 19.8% | 29/195 (14.9%) [10.6%, 20.5%] | -20.5 pp [-27.6 pp, -13.1 pp] |
| qasper | LIFT | 195 | 186.1 | 11.2 | 197.3 | 2/195 (1.0%) | 20.9% | 36/195 (18.5%) [13.6%, 24.5%] | -16.9 pp [-24.3 pp, -9.2 pp] |
| qasper | PD | 195 | 186.1 | 22.5 | 208.5 | 1/195 (0.5%) | 19.0% | 42/195 (21.5%) [16.3%, 27.8%] | -13.8 pp [-20.6 pp, -6.8 pp] |
| qasper | GA+BM25 | 195 | 1209.0 | 20.0 | 1229.1 | 2/195 (1.0%) | 32.4% | 64/195 (32.8%) [26.6%, 39.7%] | -2.6 pp [-8.1 pp, +2.7 pp] |
| qasper | LIFT+BM25 | 195 | 1209.0 | 15.4 | 1224.4 | 1/195 (0.5%) | 27.3% | 56/195 (28.7%) [22.8%, 35.4%] | -6.7 pp [-13.2 pp, -0.5 pp] |
| qasper | PD+BM25 | 195 | 1209.0 | 35.9 | 1245.0 | 4/195 (2.1%) | 25.4% | 79/195 (40.5%) [33.9%, 47.5%] | +5.1 pp [+0.5 pp, +9.6 pp] |


| Independent cached-ICL quality readout | Matched questions | Identical response | Full ICL semantic accuracy | Cached ICL semantic accuracy | Cached − full |
| --- | --- | --- | --- | --- | --- |
| multifieldqa_en | 150 | 131/150 | 125/150 (83.3%) [76.6%, 88.4%] | 123/150 (82.0%) [75.1%, 87.3%] | -1.3 pp [-3.4 pp, +0.0 pp] |
| qasper | 198 | 175/198 | 97/198 (49.0%) [42.1%, 55.9%] | 97/198 (49.0%) [42.1%, 55.9%] | +0.0 pp [-1.9 pp, +2.1 pp] |

These saved quality comparisons used the released QA cohorts. The single-document latency profiles below use a separate exact output-parity gate.

| Benchmark | Reader | Prompt condition | Calls | Prompt tokens | Fresh input tokens | Model TTFT | End-to-end | Decode tokens/s after first | TTFT saving vs ICL | End-to-end saving vs ICL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| multifieldqa_en | BASE | BM25 | 100 | 1092 | 1092 | 107.7 ms | 1.012 s | 34.64 | 41.7% | 6.3% |
| multifieldqa_en | BASE | full ICL | 100 | 1895 | 1895 | 184.7 ms | 1.081 s | 34.62 | 0.0% | 0.0% |
| multifieldqa_en | BASE | prefix-cached ICL | 100 | 1895 | 278 | 44.9 ms | 0.940 s | 34.66 | 75.7% | 13.0% |
| multifieldqa_en | GA | memory | 100 | 56 | 56 | 33.9 ms | 1.053 s | 30.44 | 81.6% | 2.6% |
| multifieldqa_en | GA | memory + BM25 | 100 | 1092 | 1092 | 114.2 ms | 1.144 s | 30.39 | 38.2% | -5.9% |
| multifieldqa_en | LIFT | memory | 100 | 56 | 56 | 55.7 ms | 1.716 s | 18.68 | 69.9% | -58.7% |
| multifieldqa_en | LIFT | memory + BM25 | 100 | 1092 | 1092 | 202.3 ms | 1.874 s | 18.67 | -9.5% | -73.4% |
| multifieldqa_en | PD | memory | 100 | 56 | 56 | 54.3 ms | 1.674 s | 19.15 | 70.6% | -54.9% |
| multifieldqa_en | PD | memory + BM25 | 100 | 1092 | 1092 | 201.3 ms | 1.838 s | 19.07 | -9.0% | -70.0% |
| qasper | BASE | BM25 | 100 | 1206 | 1206 | 118.9 ms | 1.044 s | 33.96 | 49.5% | 9.2% |
| qasper | BASE | full ICL | 100 | 2510 | 2510 | 235.4 ms | 1.150 s | 33.94 | 0.0% | 0.0% |
| qasper | GA | memory | 100 | 184 | 184 | 34.1 ms | 1.023 s | 31.38 | 85.5% | 11.0% |
| qasper | GA | memory + BM25 | 100 | 1206 | 1206 | 124.4 ms | 1.128 s | 31.29 | 47.2% | 1.9% |
| qasper | LIFT | memory | 100 | 184 | 184 | 54.8 ms | 1.679 s | 19.09 | 76.7% | -46.1% |
| qasper | LIFT | memory + BM25 | 100 | 1206 | 1206 | 219.2 ms | 1.862 s | 19.05 | 6.9% | -61.9% |
| qasper | PD | memory | 100 | 184 | 184 | 54.6 ms | 1.669 s | 19.21 | 76.8% | -45.2% |
| qasper | PD | memory + BM25 | 100 | 1206 | 1206 | 218.4 ms | 1.850 s | 19.17 | 7.3% | -60.9% |

Timing profiles use the same A100 hardware, batch size, question cycle and fixed output length. Model TTFT measures the first forward pass. End-to-end time includes retrieval where applicable. The decoding rate uses explicitly timed steps 2–32. Each 100-call profile repeats the same three questions for MultiFieldQA and two questions for Qasper, in batches of one. Qasper’s tested prefix cache failed the token-parity check, so Qasper cached latency is omitted.

![Semantic answer quality versus end-to-end latency](progress16_efficiency.png)
The figure combines broad held-out QA scores with representative one-document timing profiles. The two measurements use the same conditions and benchmark, with different sample sizes.


| Benchmark | Method | Condition | Memory job | Reference job | Upfront cost | Saving per read | Estimated break-even queries | First measured crossover |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| multifieldqa_en | GA | memory | 8939394 | 8939394 | 0.9 GPU-s | +67.5 ms | 14 | 100 |
| multifieldqa_en | GA | memory + BM25 | 8939394 | 8939394 | 0.9 GPU-s | -17.5 ms | None at measured rate | None through 1,000 |
| multifieldqa_en | LIFT | memory | 8946160 | 8946160 | 2510.0 GPU-s | -707.9 ms | None at measured rate | None through 1,000 |
| multifieldqa_en | LIFT | memory + BM25 | 8946160 | 8946160 | 2510.0 GPU-s | -872.4 ms | None at measured rate | None through 1,000 |
| multifieldqa_en | PD | memory | 8948102 | 8948102 | 1933.0 GPU-s | -712.4 ms | None at measured rate | None through 1,000 |
| multifieldqa_en | PD | memory + BM25 | 8948102 | 8948102 | 1933.0 GPU-s | -868.3 ms | None at measured rate | None through 1,000 |
| qasper | GA | memory | 8939393 | 8939393 | 1.2 GPU-s | +108.0 ms | 11 | 100 |
| qasper | GA | memory + BM25 | 8939393 | 8939393 | 1.2 GPU-s | +6.3 ms | 192 | 1,000 |
| qasper | LIFT | memory | 8946159 | 8946159 | 1801.1 GPU-s | -650.2 ms | None at measured rate | None through 1,000 |
| qasper | LIFT | memory + BM25 | 8946159 | 8946159 | 1801.1 GPU-s | -828.9 ms | None at measured rate | None through 1,000 |
| qasper | PD | memory | 8948101 | 8948101 | 1289.7 GPU-s | -629.3 ms | None at measured rate | None through 1,000 |
| qasper | PD | memory + BM25 | 8948101 | 8948101 | 1289.7 GPU-s | -810.4 ms | None at measured rate | None through 1,000 |

The break-even estimate uses historical matched 1,000-call timings and includes per-source synthesis, writing and setup. It assumes the measured per-query cost continues. The first measured crossover uses the actual cumulative timings at 1, 10, 100 and 1,000 calls. GA values with the released hypernetwork include the measured per-document adapter generation cost.
End-to-end GA also incurs a shared hypernetwork training cost. The authors report about 20 hours on eight H100s for pretraining, or 160 H100 GPU-hours. They also report a separate instruction-tuning stage without a runtime. If that pretraining is shared across D documents and an H100 GPU-second costs ρ times an A100 GPU-second, add 576,000 × ρ / D to the per-document upfront cost before dividing by the measured positive per-query saving. This gives a lower bound for a from-scratch break-even because the tuning cost is unreported. [GA Appendix B](https://arxiv.org/html/2411.05877#A2)

## Scoring checks

The semantic grader passed all 10 prespecified calibration cases.
On a small independent, blinded review of 33 unique answer judgments covering Qasper, MuSiQue, nested detail and revised FictionalQA, the reviewer and grader agreed on 32/33. The sample spans easy and disputed scoring cases and gives a reproducibility check. One disagreement concerns whether a historically named tennis organization identifies the same entity as the reference. The report retains the frozen judge output.

A separate targeted audit confirmed 15/16 of the sampled MuSiQue joint answers that the semantic judge accepted despite native F1 of 25% or less. The borderline response gave the North Pole region for an exact latitude. This one-sided sample tests why the scores differ. The primary table uses the frozen judge labels.

## Reproduction and coverage

- Original study and scores: [December benchmark report](benchmark72.md).
- Semantic labels, reply IDs, and validated option sets: `runs/benchmark72/progress16/`.
- New, frozen samples: `runs/benchmark72/manifests/{musique,counterfactual,qasper_composition}_extra/`.
- See [the reproduction notes](../protocol/progress16.md) for commands, validation and outputs.

