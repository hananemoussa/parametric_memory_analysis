# Reproducing the December benchmark analyses

The [follow-up report](../results/progress16.md) uses Mistral-7B-Instruct-v0.2 and the same GA, LIFT and PD recipes as the [December study](benchmark72.md). It keeps the [original report](../results/benchmark72.md), its score CSV and the source generation records. Commands below run from the repository root.

LIFT and PD use rank-128 LoRA on the attention and MLP projections, with alpha 128
and 256 respectively. GA uses the released max-rank-128 FastLoRA writer on the
attention output projections with alpha 64. The three methods differ in update
targets and read-time implementations. The efficiency results compare those
complete implementations on the matched hardware.

## Replay the analysis

```bash
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
export PYTHONPATH="$PWD/src:$PWD/.cache/protocol48_scoring_runtime:$PWD/.cache/benchmark_site"
export MPLCONFIGDIR=/tmp/parametric-multihop-mpl
PMA_REPORT_PY=/apps/python/3.10/bin/python
"$PMA_REPORT_PY" -m memory_study.protocol48.progress16_controls --audit-capability
"$PMA_REPORT_PY" -m memory_study.protocol48.progress16_report
```

The report joins saved predictions to frozen reference records and labels. Its CSV at `runs/benchmark72/progress16/semantic_readouts.csv` gives the prediction key, grade key and judge response record for each displayed condition. The sample review and capability audits use two small JSON files in that directory. Original scorer, adaptation and source-event provenance are recorded in the December study and its manifests.

To grade newly available predictions, use the OpenAI account's `OPENAI_API_KEY` and run the following before rendering. The report alone can be rerun from frozen labels without API access.

```bash
.venvs/d2l/bin/python -m memory_study.protocol48.progress16_grade \
    musique qasper detail counterfactual qasper_composition multifieldqa_en \
    --workers 10 --batch-size 10
```

The additional answer-independent MuSiQue item screen can be regenerated from the
frozen question, reference and evidence files.

```bash
.venvs/d2l/bin/python -m memory_study.protocol48.progress16_grade \
    --validate-musique-items --workers 8 --batch-size 8
```

Run `python3 scripts/refresh_progress16.py` to grade and render together. Its optional
`--until` argument takes an ISO timestamp with a timezone and refreshes incrementally
as new prediction databases change.

The scorer accepts complete equivalents, dates/numbers, and faithfully stated aliases. It rejects mere word overlap, echoed questions, and incompatible answers. It receives the benchmark's evidence for MuSiQue, references for other QA, and both criteria together for nested detail. The judge deployment is the configured GPT-6 Astra alias. Cache keys include the prompt data and the saved replies preserve the model identifier the service returned. A fresh call can differ if the deployment behind that alias changes. The independent review is a small stratified audit and estimates no population-wide accuracy.

For each conditional accuracy the numerator and denominator come from the same matched set. Confidence intervals in rate tables are Wilson intervals. Paired contrasts use a bootstrap over source documents, collection IDs or independent adaptation anchors as appropriate. The intervals describe the sampled units and are unadjusted for multiple comparisons. No bootstrap interval is reported with fewer than four independent clusters. The two eight-paper pilots extend the original cohort and are reported separately.

## Freeze or verify extended manifests

```bash
"$PMA_REPORT_PY" -m memory_study.protocol48.progress16_expand musique
"$PMA_REPORT_PY" -m memory_study.protocol48.progress16_expand qasper
.venvs/d2l/bin/python -m memory_study.protocol48.progress16_expand counterfactual
for PMA_COHORT in counterfactual counterfactual_extra; do
    .venvs/d2l/bin/python -m memory_study.protocol48.progress16_mcq prepare "$PMA_COHORT"
done
```

MuSiQue draws 96 further answerable two-hop Dev examples with seed 42 after removing the original 64. The Qasper reserve adds four disjoint collections selected from papers with both single-paper adapters available. Two exploratory eight-paper collections extend disjoint pairs of original four-paper groups. The frozen Qasper design gives the actual constituents. FictionalQA draws remaining eligible event IDs, validates minimally edited documents, and independently verifies the original and revised answer from the same four options. The writer receives only the versioned source text. LIFT and PD reuse the same pinned Qwen BF16 source-teacher configuration as the original experiment. Batched synthesis checks parseable pair-count parity and records the batching recipe separately when accepted.

## GPU runs and provenance

| Additive outputs | Slurm jobs |
| --- | --- |
| MuSiQue reserve, source synthesis, Base/ICL, GA, LIFT and PD | 9023340–9023344 |
| First three ready sources from each active early MuSiQue shard | 9023931–9023932 |
| FictionalQA reserve, source synthesis, Base/ICL, GA, LIFT and PD | 9023420–9023424 |
| Constant-choice FictionalQA readouts, original and reserve | 9023457–9023464, 9026053–9026054 |
| Qasper intermediate sequential checkpoints and reserve/8-paper composition | 9023493–9023501 |
| Parallel long LIFT joint Qasper jobs at four and eight papers | 9023818–9023819 |
| LIFT Qasper sequential continuation, after the corresponding original shard exits | 9023915 |
| Matched 100-call A100 decoding profiles | 9023539–9023546 |

Use `slurm/benchmark72-progress-read.sbatch` for the additive readouts. Its positional arguments match `benchmark72_run` with optional `--cohort`, `--arrival-checkpoints`, `--qasper-joint-load`, `--qasper-skip-joint`, and `--ready-limit`. The MCQ arm takes `METHOD counterfactual-mc COHORT`. The timing arm takes `METHOD timing BENCHMARK`. Slurm array IDs determine shard assignment. Archived job arguments are available through Slurm accounting and are recorded in project logs. The fitted adapters reuse existing content-addressed paths whenever the source hash and parent state match.

The CPU test suite passed all 101 tests. The original score CSV and report retain their pre-follow-up SHA-256 checksums.

## Final run status

All requested follow-up readouts finished on December 13. The expanded MuSiQue
cohort has complete output sets for all 160 episodes. The primary semantic
analysis uses the 143 episodes with determinate judgments in every arm. Qasper
has raw outputs on all 57 reserve/pilot questions for each method. One GA SUM
answer remains indeterminate under the semantic rubric. Both eight-paper joint
LIFT runs completed. Three earlier Qasper LIFT jobs reached their wall-time
limits and the continuations reused their finished checkpoints. FictionalQA
has 89 eligible independent event pairs for free text and 87 identical-option
pairs verified for the likelihood comparison.


## Scenario-aligned RuleArena recall

Run `"$PMA_REPORT_PY" -m memory_study.protocol48.progress16_rulearena prepare` to
reproduce the 20-rule manifest. The panel retains the eight specific linked
probes. Eleven questions use pinned rulebook clauses, and the general cap
requirement reuses its existing probe. Selection used released scenario tags,
with maximum full-tag coverage and then total tag frequency as the objectives.
The manifest records the four tag spelling aliases. Other tag variants retain
their own identity. Section references identify the source for each new probe.

The recall jobs 9030528–9030531 ran
`slurm/benchmark72-progress-read.sbatch METHOD rulearena_recall_aligned` for Base,
GA, LIFT, and PD. The Base job also ran full-rule ICL. Jobs generate answers to
the eleven new prompts using the original recall settings and reuse the same
adapter keys. The report uses the reviewed grades in
`runs/benchmark72/evaluator_only/rulearena_aligned_review.jsonl`. It verifies
the exact prediction key, answer digest, and model state recorded for each
grade. It reuses the original official application scores at 4,096 output
tokens. The fully covered subset requires a recall probe for every released
relevant tag on the scenario. The larger linked sample conditions on the
measured tags. Both analyses use the official whole-scenario verdict.


## Matched Qasper capacity expansion

The two earlier eight-paper collections had 19 questions. The new comparison
starts from the eight original four-paper collections and keeps their 42
questions, adding four distinct released distractor papers to each collection.
The 32 additions are sampled with seed 42 from papers with cached LIFT and PD
single-paper adapters. No previous model scores take part in selection.

Run the existing expansion module with `qasper-matched` to reproduce the sealed
cohort. Slurm arrays 9032314–9032321 generate the matching eight-paper reads.
The independent and merge conditions reuse existing single-paper adapters.
Sequential training resumes from the cached four-paper prefix, and joint LIFT
and PD fit the added collections under the existing recipe with reused source
synthesis and teacher trajectories where available. The results report joins to
the frozen four-paper read by collection and original question ID. Report
partial coverage by strategy until all reads and semantic grades are available.
A second table aligns all three loads on the original 21 two-paper questions,
using the same question IDs at two, four, and eight papers. Slurm jobs 9032330
and 9032329 score early and final results, respectively.


## Scoring and matched-cohort diagnostics

- The blind OpenAI Responses model `gpt-6-astra` grades
  Qasper for full semantic correctness and classifies each nested detail answer
  as fine, coarse only, or incorrect against the two frozen rubrics. FictionalQA
  accuracy is independently computed by continuation likelihood.
- On the 22 source-change pairs where GA, LIFT, and PD all answered the original
  correctly in free text, the revised answer was correct on 14, 20, and 21,
  respectively. The separate constant-choice likelihood read narrows the gap.
  These are independently written adapters. Evidence for the mechanism would
  require holding trajectories, data, and optimizer fixed while changing the
  distillation objective.
- For the original 32 cross-group MuSiQue records, GA SUM had four blank joint
  responses, no length stops, and a median completion of three tokens. Native
  joint F1 replay was 4.86 for GA SUM, 25.82 for LIFT SUM, and 13.27 for PD SUM.
  The shared semantic sample is 28. SUM solved 1, 8, and 8 respectively.
- The two readout states for GA SUM and mean have identical parents. Across 32
  cross-group adapter pairs and 32 target layers, the recorded effective
  SUM-to-mean norm ratio is 2 to FP32 tolerance on all 1,024 comparisons.
  A geometry spot check used the effective attention-output weight deltas on
  layers 0, 4, 8, 12, 16, 20, 24, and 28. The median of the 32 pairwise
  layer-median cosines was 0.945 for GA, 0.082 for LIFT, and 0.133 for PD.
  Inner products used the low-rank Gram identity for effective deltas.
  This is evidence of shared update directions in this cohort, without an
  intervention that isolates their effects on the scores.
- LIFT prompt-strict IFEval lost 288 originally correct paired reads and gained
  248. Median output length was 90 tokens for LIFT, 188 for GA, 254.5 for PD,
  and 340.5 for Base. These lengths describe this IFEval cohort independently
  of the fixed 32-token efficiency workload.
