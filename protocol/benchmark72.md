# Parametric Memory Analysis — Experimental Plan

## General experimental settings

Evaluate three representative paradigms of reusable parametric memory:

- **Generative Adapter (GA):** amortized weight generation.
- **LIFT:** source-specific fine-tuning on synthetic QA.
- **EntiGraph:** continued pretraining on synthetic entity-centric corpora.

Use Mistral-7B-Instruct-v0.2 for all three methods. Preserve their previously agreed implementation and training configurations.

For every applicable evaluation, include:
- Unadapted base model receiving the question directly.
- Unadapted base model receiving the complete relevant context.
- Each of the three parametric memory methods, without the original context.

Use Qwen3.6-27B exclusively for LIFT and EntiGraph's native training-data synthesis. Use GPT-6 through the existing OpenAI API credentials for constructing and validating derived evaluation data. Prefer deterministic scoring; use GPT-6 grading only when deterministic scoring cannot reasonably capture correctness. No human annotation dependency.

Memory construction must never receive downstream evaluation questions, answers, or scoring rubrics. Do not replace realistic documents with synthetic collections of isolated factual statements.

### Evaluation sizes

| Benchmark | Evaluation cohort |
|---|---:|
| LongBench Qasper | All 200 |
| LongBench MultiFieldQA-en | All 150 |
| FictionalQA | Up to 300 filtered questions |
| MuSiQue-Ans | 64 two-hop development instances |
| RuleArena | 216 NBA-domain instances |
| GSM8K-Platinum | 300 |
| IFEval | 300 |
| MMLU-Pro | 294 (21 per subject) |
| Fine-grained recall (derived) | Up to 240 |
| Counterfactual sensitivity and revision (derived) | Up to 64 document pairs |

Use seed 42 for sampling. Sort by stable example identifiers before sampling. Freeze all cohorts before examining model performance. Save the dataset revision, configuration, original split, selected IDs, filtering criteria, and sampling seed in a shared manifest.

The 300-instance limit refers to distinct benchmark instances, not repeated evaluations of the same instances under different memory conditions. Derived evaluation sets are separately capped.

Reuse existing results and memory states whenever the source text, configuration, and evaluation conditions match exactly.

# 1. Faithful acquisition

## Experiment 1.1 — How accurately is new knowledge acquired?

**Datasets:** LongBench Qasper, MultiFieldQA-en, and FictionalQA.

**Setup:** Encode each complete benchmark-provided document independently. Evaluate its associated original questions without supplying the source at inference time. Reuse the resulting memory for every question about that document.

For FictionalQA:

- Use the updated multiple-choice release (`gend_mcq_w_grades_03-01-26`) and join questions to their corresponding full documents using `fiction_id`.
- Apply the authors' deduplication and blind/informed filtering guidance. Retain questions with blind accuracy no greater than 0.25 and informed accuracy of 1.0. Remove duplicates using the released annotations.
- Target 64 distinct fictional events, selecting one document per event with at least two eligible questions where possible. Include eligible questions from those documents up to the overall limit of 300, balancing coverage across events.
- In addition to the standard baselines, evaluate questions using a memory from an unrelated fictional event with a similar document length. Reuse existing memories for this condition.

**Scoring:** Official LongBench normalized token F1, using the maximum score over the supplied reference answers. For FictionalQA, report deterministic multiple-choice accuracy and normalized EM/F1 on open-ended answers. Use the same answer options and seeded option ordering across methods. Follow the released multiple-choice scoring implementation and document any prompting deviations.

Do not use an LLM judge for the primary results.

**Analysis:** Report acquisition gains relative to the base model, the remaining gap relative to ICL, and the difference between matched and mismatched memories. This last comparison helps establish whether improvements actually depend on the acquired source.

## Experiment 1.2 — What kinds of information are disproportionately lost?

**Datasets:** Existing Qasper, MultiFieldQA-en, and FictionalQA documents from Experiment 1.1.

**Setup:** Use GPT-6 to construct up to 240 factual probes with nested coarse and fine correctness criteria. Do not generate new source documents.

Cover naturally occurring information types, including:

- Numerical and temporal precision.
- Geographical and entity specificity.
- Technical configurations.
- Relationships between entities.
- Mechanisms and explanations.
- Experimental findings and their magnitudes.
- Conditions, qualifications, and exceptions.
- Completeness of multi-part factual answers.

For each probe, GPT-6 must provide the question, coarse reference criterion, fine reference criterion, acceptable answer variants, information category, and verbatim supporting evidence from the source.

Use a separate GPT-6 validation call to verify source support, question clarity, and the requirement that fine correctness entails coarse correctness. Reject ambiguous probes. Verify supporting quotations programmatically.

Distribute probes across many documents and categories; avoid generating numerous near-duplicate questions about one document. Do not force categories that are poorly supported by the sources.

**Evaluation:** Generate one response to each question and score that same response at both granularity levels. Reuse Experiment 1.1 memories.

**Scoring:** Deterministic matching for dates, quantities, entity names, and other structured answers. Use blinded GPT-6 binary grading for semantic criteria that cannot be reliably scored by matching.

Report coarse accuracy, fine accuracy, and fine accuracy conditional on coarse correctness, including denominators. Report multi-part completeness separately from specificity.

**Analysis:** Determine whether errors reflect complete acquisition failure or preferential retention of broader information at the expense of detail. Compare these patterns across information categories and against ICL.

## Experiment 1.3 — Do acquired memories faithfully reflect changes in their source?

**Dataset:** FictionalQA documents from Experiment 1.1.

**Setup:** Target one counterfactual document per selected fictional event, up to 64 independent events.

Use GPT-6 to select an existing answer-bearing fact and modify it to a plausible alternative. Update every relevant occurrence and directly dependent claim while preserving the rest of the document.

For each pair, retain:
- One existing target question whose correct answer changes.
- Up to two existing questions whose answers remain unchanged.
- Original and revised reference answers.
- Supporting evidence and a record of all modifications.

A separate GPT-6 call must verify that the modified document remains coherent, that the two target answers are incompatible, and that unaffected questions remain answerable with their original references.

Encode original and revised documents independently from the same base model. Reuse original memories whenever possible.

**Scoring:** Normalized exact match using validated answer aliases. Prefer facts with unambiguous, readily scored answers, such as names, dates, locations, or quantities. Also report token F1.

Measure original and revised accuracy, joint correctness across both versions, conditional counterfactual success on originally correct instances, and unaffected-question accuracy.

**Analysis:** Determine whether predictions causally track source content. These independently constructed memories also establish whether a revised fact is learnable before testing sequential revision in Experiment 4.1.

# 2. Transferable use

## Experiment 2.1 — Can acquired facts support reasoning beyond direct recall?

**Dataset:** Original MuSiQue-Ans development split, rather than its flattened LongBench representation. Sample 64 two-hop instances using the original reasoning decompositions.

**Setup:** Encode the entire benchmark-provided passage collection, including distractors, without access to the question or supporting-passage annotations.

Evaluate:
- The original multi-hop question.
- Both annotated constituent questions independently.

Where a constituent question references an earlier hop, substitute the gold intermediate entity solely for that constituent-question diagnostic. Never supply intermediate answers when evaluating the original multi-hop question.

In addition to the standard baselines, evaluate the adapted model with the necessary supporting passages supplied explicitly. This tests whether the adapted model can still perform the required reasoning when evidence is available.

**Scoring:** Official MuSiQue answer F1; additionally report normalized EM using released answer aliases. Measure constituent-fact correctness and multi-hop correctness conditional on both constituent answers being correct. Report unconditional results and common eligible subsets across methods.

**Analysis:** Distinguish three failure patterns:

- One or more constituent facts cannot be recovered.
- Constituent facts are accessible, but the joint question fails.
- The adapted model fails even when explicit supporting evidence is supplied.

These are behavioral diagnostics, not proof that information is absent from the weights.

## Experiment 2.2 — Can models internalize procedures rather than merely facts?

**Dataset:** RuleArena, NBA domain (216 released test problems spanning three difficulty levels).

**Setup:** Encode the complete benchmark-provided regulatory documentation once, excluding test scenarios, solutions, and evaluation rubrics.

Use the released task prompts and a fixed, non-test worked example at inference time, if following the benchmark's one-shot setting. Keep that example identical across conditions.

Construct up to 30 additional GPT-6-generated rule-recall questions grounded in the documentation. These should ask about individual rules, restrictions, and exceptions rather than require solving test problems.

Evaluate:
- Rule recall.
- Application of rules to the original test problems.
- Procedural performance with explicit rules supplied to the adapted model.

Run the base model with full rules early to establish whether the tasks are within the backbone's capabilities.

**Scoring:** Use RuleArena's released NBA evaluation implementation for transaction decisions, including problem-level accuracy and any released component-level metrics. Use deterministic structured answer extraction where possible. Report rule-recall accuracy separately.

The December 10 follow-up reruns all eight application conditions with 4,096 new tokens (previously 1,536). It preserves the complete prompts and reuse of the saved rulebook adapters. Report official accuracy on paired scenarios along with missing verdicts and generation-limit stops. The rule-recall probe keeps its own original budget.

**Analysis:** Distinguish remembering a rule from applying it correctly to a novel situation. If the base model struggles even with complete rules, report this limitation rather than attributing all failures to parametric memory.

**Method consideration:** Retain LIFT and EntiGraph's native training-data synthesis recipes. Their potential difficulty acquiring procedural knowledge is itself of interest; do not silently redesign them for this evaluation.

Confirm that the underlying rule documentation permits parameter adaptation before running this experiment. CL-bench is excluded because its license restricts parameter adaptation.

# 3. Cumulative learning

## Experiment 3.1 — How does usable knowledge scale as experiences accumulate?

**Dataset:** Qasper documents and questions from Experiment 1.1.

**Setup:** Construct eight fixed collections of four distinct scientific papers, without selecting based on method performance. Evaluate nested collections of one, two, and four papers.

For each collection, compare:
- Joint writing of all included documents.
- Sequential writing into the currently adapted model.
- Mean merging of independently written memories.

For GA, use its native accumulation mechanism for sequential writing. For LIFT and EntiGraph, continue adaptation from the previously adapted model using the new document's source-derived training data.

For joint LIFT and EntiGraph writing, pool the cached document-specific training data. Keep training exposure per source comparable with sequential writing and report differences in optimization budgets.

Mean merging must operate on effective weight differences relative to the same original backbone, not on independently averaged LoRA factors.

The follow-up also evaluates the unscaled sum and official global TIES at 20% retained density. Both operate on the same independently written, scaled weight changes. Compare all merge operators on the same questions at each paper count and use the original adapter as the one-paper control.

Evaluate all associated Qasper questions for the included papers. Identify the relevant paper by title in every prompt, including single-paper comparisons.

**Scoring:** Official LongBench F1 and supplementary normalized EM. Report:
- Average performance across included documents.
- Acquisition of newly added information.
- Retention of earlier information.
- Retention relative to independently written memories.
- Total exact-match-correct questions and summed per-question F1.
- Source-token load and memory storage.

Do not claim theoretical maximum storage capacity. This measures effective capacity under realistic document loads.

**Analysis:** Determine whether usable information continues to accumulate, saturates, or decreases. Compare joint, sequential, and merged states to establish whether losses arise primarily from learning larger collections or combining separate updates.

**Additional diagnostic:** Compare GA's adapted encoder with a frozen encoder using identical accumulation rules. Run this on the same collections if resources permit. Rank ablations are secondary to completing the principal experiment.

## Experiment 3.2 — Can independently acquired memories support joint reasoning?

**Dataset:** Reuse the 64 MuSiQue instances from Experiment 2.1.

**Setup:** Partition each complete passage collection into two approximately balanced groups using a fixed seeded assignment, keeping passages from the same article together. Do not use supporting-passage labels to construct the partition.

Use gold evidence annotations afterward to identify instances whose necessary evidence spans both groups. Freeze this cross-group cohort before examining model results.

Compare:
- Memory A alone.
- Memory B alone.
- Mean composition of independently written A and B.
- Jointly written A and B (reuse Experiment 2.1).
- Native sequential composition, where applicable.

Evaluate both constituent questions and the original multi-hop question. Additionally evaluate the composed model with explicit supporting passages.

The follow-up evaluates the unscaled SUM and 20%-density global TIES on the same A/B split. Both are scored with and without supporting passages, including the frozen cross-group subset.

**Scoring:** Official answer F1, normalized EM, constituent-fact accuracy, and conditional multi-hop accuracy.

**Analysis:** Determine whether writing information independently introduces an additional integration problem beyond the difficulty of reasoning over jointly written knowledge. Compare constituent-fact accessibility before and after composition to identify interference.

Report results on the full selected cohort and the cross-group evidence subset. Do not claim that the benchmark's original passage collections were assembled independently of the questions.

# 4. Selective adaptation

## Experiment 4.1 — Can outdated knowledge be revised without forgetting other information?

**Dataset:** Reuse the FictionalQA original/revised pairs from Experiment 1.3.

**Setup:** Treat the two documents as versions of a report, with explicit chronological version identifiers or timestamps.

Where timestamps must be added, keep them outside the factual body of the documents and ensure they do not change the target or unaffected answers. Cache these timestamped sources separately if their contents differ from earlier memory inputs.

For each pair, compare:
- Independently written original and revised memories.
- Sequential writing: original followed by revised.
- Reversed arrival order: revised followed by original, retaining the same timestamps.

Use native sequential adaptation for each method. Evaluate the target question as asking for the current information according to the latest document version. Evaluate unaffected questions after each write.

**Scoring:** Deterministic normalized EM with validated aliases, supplemented by F1. Categorize target responses as old answer, new answer, or neither. Report unaffected-fact retention.

**Analysis:** Distinguish difficulty acquiring the revised fact from difficulty overriding an existing memory. The reversed-order condition distinguishes chronological understanding from simple preference for the most recently encoded information.

Use independent revised-memory performance as the principal control. Do not interpret commutative mean merging as an order-sensitive operation.

# 4.2 — Does acquiring new knowledge compromise existing capabilities?

**Datasets:**
- GSM8K-Platinum: 300 randomly sampled test questions.
- IFEval: 300 randomly sampled original evaluation prompts.
- MMLU-Pro: 21 randomly sampled test questions per subject, totaling 294.

Select six Qasper source documents spanning the observed document-length distribution, without using model performance. Reuse their independently written memories.

**Setup:** Evaluate each capability benchmark under:
- The unadapted base model.
- The base model with the same unrelated scientific paper supplied in context.
- Each adapted memory state.

Use identical benchmark-specific demonstrations and instructions across conditions. Do not prepend a document-QA answer-format instruction to capability evaluations.

**Scoring:**
- GSM8K-Platinum: final numerical-answer accuracy, using the agreed few-shot reasoning format.
- IFEval: official prompt-level and instruction-level strict and loose accuracy.
- MMLU-Pro: five-shot CoT using validation demonstrations, with subject-balanced accuracy.

Use deterministic answer extraction. Report unparseable answers separately and count them as incorrect in the primary accuracy calculation rather than randomly guessing an option.

**Analysis:** Report paired accuracy changes relative to the unadapted model, and variation across the six memory states. Distinguish adaptation-induced degradation from distraction caused by irrelevant context and answer-format failures.

If substantial degradation occurs, run the existing update-strength diagnostic at 0, 0.25, 0.5, 0.75, and 1 on selected memory states. Measure document QA and capability preservation jointly.

# 5. Computational efficiency

## Experiment 5.1 — When is parametric memory computationally advantageous?

**Datasets:** Reuse Qasper and MultiFieldQA-en sources and memories.

**Setup:** Record actual costs during memory construction and inference. Compare parametric memory against ordinary ICL, prefix-cached ICL, and retrieval.

Measure:
- Synthetic training-data generation cost.
- Memory-writing time and GPU consumption.
- Actual memory storage in bytes.
- Query-time latency, including prefilling.
- Cumulative cost over 1, 10, 100, and 1,000 queries.

Larger repeated-query workloads may reuse existing benchmark prompts for timing; they must not introduce additional benchmark instances or be counted as independent quality measurements.

Use matched hardware, inference precision, batching conditions, and output budgets. Separate any one-time hypernetwork training cost from per-document writing costs.

**Analysis:** Establish whether the upfront cost of writing a memory can be amortized through repeated use. Report quality alongside cost. If no break-even point is observed, report that rather than extrapolating unsupported efficiency claims.

## Experiment 5.2 — Do parametric and external memory complement each other?

**Datasets:** Qasper and MultiFieldQA-en.

**Setup:** Use the same source documents and questions as Experiment 1.1. Retrieve passages from the corresponding document under a fixed 1,024-token budget.

Compare:
- Base model with retrieval.
- Parametric memory alone.
- Parametric memory with retrieval.
- Base model with complete context.

Use the same retrieved passages for every method. Include BM25 and the previously agreed fixed dense retriever; cache retrieval outputs.

**Scoring:** Official LongBench F1 and supplementary normalized EM.

**Analysis:** Perform paired comparisons identifying questions solved by retrieval alone, parametric memory alone, both, or neither. Assess whether retrieved passages contain supporting evidence using Qasper's evidence annotations where available.

Determine whether retrieval restores information lost during adaptation, whether parametric memory compensates for incomplete retrieval, and whether adaptation ever impairs the use of retrieved evidence.

# Execution and reporting

Construct shared source manifests and memory caches first. Launch working pipelines immediately after a short end-to-end smoke test.

Reuse existing memory states across acquisition, granularity, preservation, retrieval, and efficiency evaluations. Reuse FictionalQA counterfactual pairs across independent sensitivity and sequential revision. Reuse MuSiQue joint memories across transfer and composition.

For every experiment, save per-instance predictions, scores, configurations, and aggregate results. Report paired uncertainty estimates using document-, event-, or episode-level resampling as appropriate.

Never silently truncate a source or label a subsampled evaluation as a full benchmark result. If a complete source exceeds the backbone's context window, mark full-context ICL as unavailable for that instance and report coverage explicitly.

Prioritize completing the principal comparisons across all three methods. Defer optional ablations before reducing the agreed evaluation cohorts. Do not introduce additional synthetic benchmarks, extensive verification campaigns, or new method configurations.
