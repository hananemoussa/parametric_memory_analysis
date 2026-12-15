# Analysis results and scoring checks

The original exact-match and single-letter scores remain the primary metrics. The formatting
checks rescore saved answers. The likelihood diagnostic uses the same prompts and model states.

## Faithful acquisition on QuALITY

Six articles with 105 questions across the three fully covered conditions.

| Condition | Questions | Strict correct | Format-tolerant correct | Unparsed, strict → tolerant | Likelihood correct |
| --- | --- | --- | --- | --- | --- |
| Base | 105 | 0 | 31 | 105 → 32 | 40/105 |
| ICL | 105 | 0 | 72 | 105 → 2 | 71/105 |
| GA | 105 | 38 | 42 | 7 → 0 | 44/105 |

All four conditions on **19 matched questions from one article** (the shortest QuALITY
anchor, article 20007). Present these as a pilot on one article.

| Condition | Questions | Strict correct | Format-tolerant correct | Unparsed, strict → tolerant | Likelihood correct |
| --- | --- | --- | --- | --- | --- |
| Base | 19 | 0 | 6 | 19 → 3 | 6/19 |
| ICL | 19 | 0 | 13 | 19 → 1 | 13/19 |
| GA | 19 | 6 | 6 | 0 → 0 | 6/19 |
| LIFT | 19 | 6 | 7 | 3 → 0 | 7/19 |

Format-tolerant scoring accepts a clear leading answer letter followed by explanation
or an explicit answer marker. Likelihood scoring compares the next-token probabilities
of the four answer letters using the exact saved prompt and model state. This measures
forced-choice preference. Question IDs in the matched cohort have hash `8eed3b7a8d0c1f4b7e89ff182c66008c86f99c8b44d8b853bb4e49bedd74faf6`.
The 19-question pilot supports reporting the observed LIFT result with its denominator.
Small method differences on this single article are descriptive.

## Transfer across question wordings

At 128 facts per world, 256 facts in two worlds. Each cell shows strict → format-tolerant
exact match. The only extra normalization is removing one leading “Station” label.

| Condition | Original wording | Alternate wording | Correct under both |
| --- | --- | --- | --- |
| ICL | 231/256 → 235/256 | 234/256 → 234/256 | 226/256 → 227/256 |
| GA, updated encoder | 0/256 → 0/256 | 0/256 → 0/256 | 0/256 → 0/256 |
| GA, frozen encoder | 0/256 → 0/256 | 0/256 → 0/256 | 0/256 → 0/256 |
| LIFT, pooled | 12/256 → 252/256 | 244/256 → 252/256 | 12/256 → 251/256 |
| LIFT, sequential | 0/256 → 61/256 | 29/256 → 55/256 | 0/256 → 53/256 |
| LIFT, independent TIES merge | 0/256 → 0/256 | 0/256 → 0/256 | 0/256 → 0/256 |
| Single-record ICL | 230/256 → 230/256 | 237/256 → 237/256 | 226/256 → 226/256 |

The pooled LIFT result is strongly sensitive to answer formatting. The checkpoint supplies
the correct station under both wordings for nearly all facts once the label is accepted.

## Cumulative learning

Counts pool the two wordings. Cells show strict → format-tolerant exact match.

| Condition | 8 facts | 32 facts | 128 facts |
| --- | --- | --- | --- |
| ICL | 23/32 → 24/32 | 104/128 → 109/128 | 465/512 → 469/512 |
| GA, updated encoder | 0/32 → 0/32 | 0/128 → 0/128 | 0/512 → 0/512 |
| GA, frozen encoder | 0/32 → 0/32 | 0/128 → 0/128 | 0/512 → 0/512 |
| LIFT, pooled | 23/32 → 32/32 | 86/128 → 128/128 | 256/512 → 504/512 |
| LIFT, sequential | 23/32 → 32/32 | 7/128 → 56/128 | 29/512 → 116/512 |
| LIFT, independent TIES merge | 23/32 → 32/32 | 3/128 → 18/128 | 0/512 → 0/512 |
| Single-record ICL | 28/32 → 28/32 | 113/128 → 113/128 | 467/512 → 467/512 |

Same two-source chain questions, with and without both passages at read time.

| Condition | Memory or Base alone | Same read with both passages |
| --- | --- | --- |
| Base | 0/16 | 7/16 |
| GA, updated encoder | 0/16 | 15/16 |
| GA, independent TIES merge | 0/16 | 15/16 |
| LIFT, independent TIES merge | 0/16 | 15/16 |
| LIFT, pooled | 3/16 | 15/16 |
| LIFT, sequential | 6/16 | 16/16 |

Pooled LIFT retains high answer content across these loads. Sequential recall and independent
merging fall behind at higher loads. Providing both passages rescues many chain answers
from the same adapted states. The independently merged GA states (mean, sum, and TIES)
also scored zero at all three loads under both scoring rules.

## Selective adaptation and general capabilities

All capability scores use the same questions within each benchmark, with one QuALITY article
as the source. The article is provided as input for the Base + article control.

| Metric | Base | Base + same article | GA | LIFT |
| --- | --- | --- | --- | --- |
| MMLU-Pro accuracy (1,400) | 32.1% | 31.8% | 12.0% | 21.4% |
| IFEval prompt-strict (541) | 50.3% | 48.4% | 22.2% | 47.5% |
| Platinum strict (1,209) | 39.5% | 26.6% | 0.0% | 6.8% |
| Platinum flexible (1,209) | 48.2% | 44.3% | 9.2% | 28.0% |

For the synthetic location edit, LIFT also answered both locations correctly in 8/8 cases and
preserved 138/145 previously correct unrelated answers. IFEval and MMLU-Pro give different
estimates of capability loss. Platinum performance is sensitive to the answer extractor.

### Half-strength adapter diagnostic

Same-question counts for the 240 frozen capability probes and 19 QuALITY questions from article 20007. QuALITY uses full-context ICL in the Base + article column. Each model reuses its saved adapter at half its ordinary contribution. Rows appear when the entire benchmark subset is ready.

| Metric | Method | Questions | Base | Base + article | Full strength | Half strength | Right only at half | Right only at full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MMLU-Pro | GA | 140 | 39 | 45 | 18 | 47 | 35 | 6 |
| IFEval prompt-strict | GA | 50 | 27 | 22 | 12 | 25 | 16 | 3 |
| Platinum strict | GA | 50 | 27 | 6 | 0 | 11 | 11 | 0 |
| Platinum flexible | GA | 50 | 28 | 20 | 4 | 29 | 25 | 0 |
| QuALITY strict | GA | 19 | 0 | 0 | 6 | 2 | 0 | 4 |
| QuALITY format-tolerant | GA | 19 | 6 | 13 | 6 | 9 | 4 | 1 |
| MMLU-Pro | LIFT | 140 | 39 | 45 | 35 | 45 | 19 | 9 |
| IFEval prompt-strict | LIFT | 50 | 27 | 22 | 21 | 25 | 7 | 3 |
| Platinum strict | LIFT | 50 | 27 | 6 | 2 | 13 | 12 | 1 |
| Platinum flexible | LIFT | 50 | 28 | 20 | 15 | 23 | 12 | 4 |
| QuALITY strict | LIFT | 19 | 0 | 0 | 6 | 2 | 0 | 4 |
| QuALITY format-tolerant | LIFT | 19 | 6 | 13 | 7 | 7 | 0 | 0 |

Readout coverage is GA 259/259 and LIFT 259/259.

## Recursive adaptability

LIFT sequential gave the later value under both orders in **8/8** conflicts. Writing only
the latest source gave **6/8**. The ordered ICL control gave **1/8**, and both GA versions
gave **0/8** under the same exact scoring.

The stream test below includes correct earlier facts at their first exposure, including the
first block. The 240 new-fact comparisons start at the second block. The alternative scoring
accepts explicit answer letters and responses that match one of the four station choices
exactly, including an optional leading “Station” label.

| Condition | Scoring | Earlier correct kept | New, stream | New, alone | Stream emits A | Unparsed stream |
| --- | --- | --- | --- | --- | --- | --- |
| GA, updated encoder | strict | 60/61 | 60/240 | 25/240 | 230/240 | 9 |
| GA, updated encoder | letters or option text | 61/63 | 61/240 | 60/240 | 231/240 | 0 |
| GA, frozen encoder | strict | 63/63 | 62/240 | 25/240 | 229/240 | 11 |
| GA, frozen encoder | letters or option text | 64/66 | 64/240 | 60/240 | 230/240 | 0 |
| LIFT, sequential | strict | 6/51 | 46/240 | 71/240 | 145/240 | 77 |
| LIFT, sequential | letters or option text | 9/80 | 78/240 | 74/240 | 145/240 | 29 |

Always choosing A gives **63/240** on the 240 new items. GA almost always selects A,
so its high retention of previously correct choices coincides with a repeated response
letter. The format-adjusted standalone comparison puts both GA stream conditions near
the same accuracy as their standalone state. For LIFT, accepting the option text makes the
in-stream and standalone new-fact totals similar, with the in-stream total slightly higher.
The loss of earlier correct LIFT answers remains visible under the alternative scoring.

## Interpretation

For the efficiency comparison, report the observed reduction in input tokens and the F1
on the matched questions. The write-time measurements are for one article.
For the conclusion, distinguish pooled recall from sequential writing and limit claims
to the models, sources, and readouts tested here.
