# Understanding memory via parameter updating: an empirical analysis

Implementation specification, version 1 — 13 November 2026
Audience: the coding agent implementing the study and the researchers interpreting its results.

Main question: When a model encodes source material into its weights before seeing the questions, which properties of useful memory does it acquire, and at what cost?

This is a study of memory behavior, rather than a ranking of papers or an audit of their claims. Implement the published systems faithfully, make the interventions explicit, and distinguish observations from explanations.

Start here: implement Sections 2–4 and Stage 0/1 in Section 15 first. Sections 6–12 define the scientific experiments; Section 16 defines the engineering handoff. The full sweep is deliberately staged so the agent can deliver a small working result before committing to hundreds of source-specific training jobs.

## 1. The study we are building

There are two panels. Keep them separate in tables, plots, statistical comparisons, and conclusions.

| Panel | Systems | Memory creation | What comparisons mean |
| --- | --- | --- | --- |
| A: matched Mistral backbone | Generative Adapter (GA), Doc-to-LoRA (D2L), LIFT | Encode exactly the same source in each system; freeze the resulting memory; evaluate the same questions | A comparison of three complete memory recipes using the same underlying pretrained model |
| B: released EntiGraph memory | Released EntiGraph–QuALITY checkpoint and its Llama-3-8B base | Load existing weights; do not create new EntiGraph memories | A paired evaluation of one existing corpus-level memory against its base model |

The common backbone in Panel A is mistralai/Mistral-7B-Instruct-v0.2. Use the released GA and D2L writers. For LIFT, train a new source-specific LoRA from this same Mistral checkpoint for each source episode. There is no universal LIFT writer to train once and then reuse across documents. Reuse happens after each document-specific update has been learned. [1–6]

Important qualification: call our LIFT system “LIFT-LoRA, ported to Mistral using the official general-QA recipe.” The official release supplies a clear recipe, but does not establish a published Mistral experiment with identical settings. Preserve the selected recipe, record the backbone/template port, and do not describe this as an exact reproduction of a published Mistral result.

Even with identical pretrained weights, the three systems differ in writer training, supervision, adapted layers, rank, and compute. The main comparison estimates their complete recipe behavior. It does not isolate the causal effect of “hypernetwork versus fine-tuning.” Fixed-capacity composition experiments later address a narrower question.

### Taxonomy used in the paper

Use how the update is obtained as the main division, with the training objective as a second descriptor:

1. Amortized memory writing: a pretrained writer produces an update from the source. Representatives: GA and D2L.
2. Optimization-based memory writing: gradient updates encode the source. Representatives: LIFT, using source-derived synthetic QA, and EntiGraph, using synthetic continued pretraining.

This avoids presenting fine-tuning and continued pretraining as mutually exclusive mechanisms: continued pretraining is itself an optimization-based update. All included methods encode material before receiving the evaluation questions. External retrieval is a baseline and a possible complement.

Parametric memory has plausible advantages: reusable behavioral adaptation, knowledge available without selecting an external passage, and short read-time inputs. Whether these benefits justify writing costs, information loss, or interference is precisely what we measure. Do not assume it is universally superior to external memory.

### Order of the analysis

1. Information retention: what remains accessible?
2. Sensitivity and specificity: does the memory reflect the particular source and its changes?
3. Capacity and context scaling: what happens as the amount of material increases?
4. Compositionality: can separately encoded material coexist and support joint use?
5. Transfer: can the same memory answer questions in a different form or domain?
6. Capability preservation: what happens to unrelated abilities?
7. Retrieval complementarity and efficiency: when is parametric, external, or hybrid memory preferable?

Abstention is a lower-priority extension. The first implementable release is the shared infrastructure, a small matched Mistral pilot, and the EntiGraph fixed-checkpoint evaluation—not every factorial experiment below.

## 2. Pin the actual artifacts

These revisions were checked against the public repositories/model metadata while preparing this specification. They are starting pins, not a claim that the models have already been loaded or the experiments run. Write them into artifacts.lock.json; record downloaded file hashes and resolved dependency versions before evaluation.

### Models

| Role | Hugging Face repository | Revision | Selection |
| --- | --- | --- | --- |
| Common Mistral reader | mistralai/Mistral-7B-Instruct-v0.2 | 63a8b081895390a26e140280378bc85ec8bce07a | Original weights and tokenizer |
| GA | generative-adaptor/Generative-Adapter-Mistral-7B-Instruct-v0.2 | dd44e9ee7d0831c0e5553a71268bb286e542e256 | Released Mistral adapter/generator |
| D2L | SakanaAI/doc-to-lora | 7514da3cf18439265aef805f2a00170199e44456 | mistral_7b_d2l/checkpoint-20000/pytorch_model.bin, with mistral_7b_d2l/args.yaml |
| LIFT teacher | Qwen/Qwen2.5-72B-Instruct | 495f39366efef23836d0cfae4fbe635880d2be31 | Official example's teacher; do not silently substitute a smaller model |
| EntiGraph | zitongyang/llama-3-8b-entigraph-quality | 05e25760dd3dc1d7390be869ebaacd284a3ae776 | Released continued-pretraining checkpoint |
| EntiGraph baseline | meta-llama/Meta-Llama-3-8B | 8cde5ca8380496c9a6cc7ef3a8b46a0372a1d920 | Base model, not Llama-3-Instruct |

### Official code

| Repository | Commit |
| --- | --- |
| chentong0/generative-adapter | 1fb05e310418c361a855250a55cd0aa628980417 |
| SakanaAI/doc-to-lora | baa85db4d5df9b29d618af432d6ebf28b3ad5a29 |
| MuLabPKU/LIFT | 31fd7bc7d8e62fe9e2ec90936766ce7b5c96224b |
| ZitongYang/Synthetic_Continued_Pretraining | d56a84e2da0b1de2680c2e7aaf7d60f699563ab5 |

Use separate environments for the official implementations if necessary. A shared JSON interface is preferable to forcing incompatible Transformers/PEFT versions into one environment. Preserve a minimal patch against each pinned repository. Compatibility changes must be documented separately from scientific interventions.

### Reader compatibility checks

Before calling Panel A an apples-to-apples comparison:

- Verify the loaded pretrained tensor values, model configuration, tokenizer vocabulary, special tokens, and positional settings. Do not infer equality from the model name alone.
- Use BF16 reader weights for the common comparison where supported. Preserve native writer settings. In particular, D2L's saved configuration has quantize_ctx_encoder: true; establish which module is quantized and log it rather than quantizing every reader for convenience.
- Compare source-memory-off logits from each wrapper against the plain common reader on fixed short prompts. Investigate material discrepancies; preserve any released source-independent learned components and report their effect separately.
- Verify that cached/exported memory reads reproduce the official native read path within empirically measured numerical tolerance. GA uses randomized SVD internally, so seed that operation and measure normal repeatability before setting tolerances.
- If exact reader identity cannot be established, retain the useful comparison but label it matched-backbone systems and make within-system gains primary. Do not quietly overwrite released components to force equality.

Use one common Mistral read-time prompt and token sequence for the controlled comparison, plus a small native-prompt compatibility check. Mistral-v0.2 chat templates can reject separate system messages. Where needed, fold the literal system text into the first user message; apply the same deterministic formatting rule to LIFT training and corresponding evaluation. Do not silently drop text. Save template strings and token IDs in the provenance record.

## 3. Implement the memory boundary first

### Unit of evaluation

A source episode contains source text, a source identifier/title, and optional structural metadata. A writer receives only this object. Questions, answers, evidence labels, answer types, and difficulty annotations live in a separate evaluation object.

The sequence is always:

1. Restore the method's source-free state.
2. Encode the source once; finalize and persist the memory.
3. Seal the memory: record its hash and set evaluation mode.
4. Read it for multiple questions, with a fresh conversation/KV cache for every question.
5. Verify that the memory has not changed; restore before the next episode.

LIFT may generate synthetic training questions from the source. That is part of its method. It must never see the downstream evaluation questions, options, gold answers, or supporting-fact annotations. Semantic overlap with independently written source-derived questions is not itself leakage; passing the benchmark questions into the writer is.

### Proposed interface

Implement these interfaces; the names are proposed project APIs, not existing upstream commands:

```text
write(source: SourceEpisode, recipe: WriteRecipe) -> MemoryHandle
read(memory: MemoryHandle, request: ReadRequest) -> Prediction
score_answers(memory: MemoryHandle, request: ReadRequest,
              candidates: list[str]) -> CandidateScores
export_effective_update(memory: MemoryHandle) -> EffectiveUpdate
restore_source_free_state() -> None
```

SourceEpisode has no question field. ReadRequest has no gold answer/evidence field. Evaluation scorers may access gold annotations after inference. For EntiGraph use load_fixed_memory() instead of write(); unsupported interventions must return not_applicable, rather than approximating a new EntiGraph writer.

An effective update is the actual linear operator applied to each weight matrix, including scaling and source-independent offsets. It need not be materialized densely on GPU. Record factor orientation, layer names, scaling, rank, dtype, and byte size.

### Conditions and baselines

| Code | Condition | Purpose |
| --- | --- | --- |
| B | Plain pretrained reader, question only | Reference for the shared base |
| M0 | Method wrapper in its official source-memory-off state | Within-system reference; catches wrapper/static-component effects |
| P | Correct source encoded; question only at read time | Parametric memory |
| W | Matched unrelated source encoded | Source specificity, beyond generic adaptation |
| C | Plain reader with the entire source and question | Practical full-context reference when it fits |
| O | Plain reader with gold supporting evidence and question | Diagnostic of reader/answer extraction ability; uses oracle information |
| R | Plain reader with retrieved evidence and question | External-memory baseline |
| H | Encoded memory plus the identical retrieved evidence used by R | Complementarity |

For M0, actually disable writing from the question. Passing context=None is insufficient if a wrapper can use the input as its own context. If a method contains a source-independent learned update, additionally evaluate that static-only state when technically supported. Keep official reset and static-only controls distinct.

W is a deterministic derangement within source type and approximate length, with unrelated answer-bearing identifiers. The same wrong source is used for all three methods. Train/encode it by the same recipe; reuse existing episode memories to avoid extra LIFT training. Do not supply a wrong answer in the read prompt. W is unavailable for the single fixed EntiGraph checkpoint.

C is not a losslessness ceiling: readers can fail with all information present. O is not a fair deployable baseline. Report both explicitly. For sources exceeding the reader window, mark C unavailable; do not silently truncate it. A separately labeled truncated-context reference is optional.

## 4. Method-specific implementation

### 4.1 Generative Adapter

Use the official model and the inference/export path in its code. The released adapter config specifies o_proj, a 1,024-token FastLoRA window, pre-norm-sum, SVD normalization, and fastlora_max_rank: 128. It also contains larger internal dimensions; do not confuse those dimensions with the stored update's effective rank. [1,2]

Encode only source tokens, export/cache the source-conditioned weights or sufficient statistics, and read in the explicit weights mode. Query tokens must not be added to those statistics. Native long-context composition accumulates statistics before normalization. Averaging already normalized chunk updates is an alternative merger, not GA's native rule.

Cache the native sufficient statistics as well as the emitted update when feasible. They permit a clean comparison of native accumulation against merging final updates. Preserve SVD randomness seeds and test export/reload equivalence. The actual serialized rank and bytes are authoritative for capacity accounting.

### 4.2 Doc-to-LoRA

Use the Mistral general-QA checkpoint above, not the Gemma demo or a specialized needle-task model. Its saved configuration specifies rank 8, down_proj, use_bias: true, and maximum context chunk length 512. [3,4]

Critical: the convenience internalize(text) path tokenizes a whole string and does not itself implement the checkpoint's evaluation chunking. Implement encoding through the official preprocessing/batched weight-generation and combine_lora path, preserving context affixes, tokenization, masks, chunk grouping, and scaling. Audit the official evaluation call chain before writing the wrapper.

Use deterministic 512-token maximum chunks for the main evaluation, consistent with the saved configuration and official evaluation machinery. Save exact post-affix token lengths and source coverage. If the upstream evaluation defines a more specific chunking policy, preserve it and document the resolved policy rather than inventing a new one. Chunk length is a later intervention, not a per-benchmark tuning knob.

Native composition concatenates factors to represent additive chunk updates, with a learned head-bias component included once. In the current merger, allocated rank can be (number_of_chunks + 1) × 8; measure actual nonzero/effective rank and allocated storage. Do not describe D2L's memory as fixed rank 8 regardless of document length. Do not accidentally count the learned bias once per independently encoded chunk when assembling an alternative merger.

Set use_base_input_as_ctx=False. Persist the generated update and reuse it for all questions. Confirm that reset removes the previous source and that generation does not call the writer again.

### 4.3 LIFT-LoRA on Mistral

Choose the official general-QA, five-questions-per-sentence LoRA recipe as the main recipe, frozen across all primary tasks. This is LIFT-LoRA, not its Gated Memory variant. Do not use task-specific needle demonstrations or synthetic evaluation questions to make the primary system better at a particular test. [5,6]

| Component | Main setting and source |
| --- | --- |
| Reader | Common Mistral checkpoint above; fresh source-free initialization for every episode |
| LoRA | configs/adapter/lora_128.yaml: rank 128, alpha 256, target_modules: all-linear, causal LM |
| Training | configs/training/lift_lora.yaml: learning rate 5e-5, 5 epochs, weight decay 0, batch setting 4, accumulation 1, gradient checkpointing false |
| Scheduler | Official custom_2_hf_training_args: constant learning rate |
| Teacher | Qwen2.5-72B-Instruct, pinned above, served through the official vLLM/OpenAI-compatible path |
| Synthetic data | vllm-qwen2.5-everysentence-5.yaml: at most five QA pairs per sentence; preserve prompts, JSON parser, and sentence segmentation |
| Teacher context | Official EverySentenceDataset: current sentence plus the preceding paragraph selected by its approximately 2,048-character rule—not 2,048 tokens |
| Supervision | Preserve official assistant-answer loss masking, collator, shuffle behavior, partial-batch padding, and dataset stop callback |
| Training question prompt | Official LooGLE-style source-title prompt; use the same text with actual evaluation questions at read time |
| Checkpoint selection | Final state after the prescribed training; no evaluation-driven early stopping or “best test checkpoint” |

Use the official trainer entry point as much as possible. Capture the fully resolved TrainingArguments, optimizer defaults, GPU count, global batch size, number of unique QA pairs, repeated/padded examples, steps, and actual epochs. The official launcher adjusts batching for distributed execution: do not accidentally multiply the intended effective batch twice. The callback controls stopping; do not replace it with an arbitrary fixed step count.

The teacher backend YAML sets maximum output tokens to 8,000 and maximum concurrency to 64. Sampling settings not explicitly supplied by the client inherit server defaults: capture the server's resolved generation configuration rather than declaring the teacher temperature to be zero. Pin the serving software and actual teacher precision. The example server's context-limit setting and the backend's output allowance must be reconciled so valid requests fit; record any operational change rather than silently truncating teacher outputs. A 16,384-token server limit is a reasonable explicit starting configuration for the main recipe, subject to validating the actual requests.

Cache full teacher requests/responses and parsed QA, keyed by source text, sentence boundaries, paragraph text, prompts, teacher revision, serving/sampling configuration, and recipe version. Maintain one immutable generation cache per episode. Never filter generated QA using the evaluation answers. Cache reuse estimates warm writing cost; it does not make teacher generation free in end-to-end comparisons.

For the Mistral compatibility shim, preserve the helpful-assistant system text by folding it into the first user message if the tokenizer requires this. Test assistant-label masking against the actual resulting tokenization. Keep a small native-backbone smoke check of the official recipe to distinguish a porting problem from a memory observation; this is a sanity check, not a demand to reproduce the entire paper.

Every independent episode starts from the original base, a fresh LoRA initialization, fresh optimizer/scheduler, and clean RNG state. No warm-starting from another test document. Initial training seed: 42. Later repeat eight preregistered test episodes with seeds 43 and 44 using the same teacher cache to estimate optimizer variation separately from generation variation.

Do not add raw-text language-model training, change to rank 8, replace the teacher, reduce sentence coverage, or tune epochs per task under the LIFT name without labeling the resulting system as a separate variant. The five-QA recipe is the chosen published variant; the ten-QA and task-specialized variants are optional extensions.

### 4.4 EntiGraph checkpoint

Load the released QuALITY continued-pretraining checkpoint and its Llama-3-8B base. The official task loader combines QuALITY train and dev source files, deduplicates articles by title/author, and exposes 265 source articles. Source encoding is intentionally based on these articles; the relevant separation is source text versus QA supervision, not “the document must be unseen during memory creation.” [7,8]

Reconstruct this exact source/question mapping. Record article hashes, identifiers, available public gold labels, and duplicate handling. Check which evaluation questions appear in the official few-shot prompt; exclude those from scored questions and report their IDs. Do not substitute hidden-label QuALITY test questions or assume every question is available and held out.

The official closed-book prompt's add_document_context=True adds article title/author/year, not the article body. Preserve this distinction: adding the actual article would turn the closed-book experiment into an in-context experiment.

Run two named evaluation modes:

- Controlled main mode: the official few-shot CoT prompt and answer format, greedy decoding, one sample, maximum 300 new tokens. Use identical prompts and parsing for base and adapted models. Count invalid outputs as incorrect and report their rate.
- Native compatibility mode: official sampling defaults (temperature 0.1, eight samples) on a fixed development subset; preserve the native aggregation and also report all-question accuracy. This is a separate mode, not pooled with greedy results.

The official parser/stop convention is important. Preserve it for the native metric, but also report unconditional accuracy over all questions. Do not hide unparseable or unfinished answers by reporting accuracy only on attempted questions. Save raw outputs.

Use the official article ordering's first 20% only for development choices if matching the code; lock the remaining 80% for the main fixed-memory analysis. These are evaluation-development partitions, not a reconstruction of the model's training split. Publish IDs and the final counts. Do not use the fixed-memory test subset to select prompts or retrieval settings.

EntiGraph can support source recall, question-format transfer, capability preservation, retrieval/hybrid evaluation, and read-time/storage measurements now. It cannot support controlled source edits, new source domains, length manipulations, per-document writing cost, or alternative memory mergers without new training. Document-length strata within QuALITY are descriptive, not causal capacity experiments. Do not place its scores on a common-backbone ranking with Mistral.

## 5. Data, splits, prompts, and scoring

### Benchmark roles

| Data | Main use | Status in this study |
| --- | --- | --- |
| RULER synthetic key/value and variable-tracking generators | Exact recall, source specificity, length, position, interference | Fresh seeds/values; official tasks where used unchanged; controlled derivatives explicitly named |
| QASPER | Natural scientific-document QA; extractive/abstractive and answerability annotations | Main natural transfer check; public sources/questions, with full source reconstruction recorded |
| LongBench v1 MultiFieldQA-en | Natural QA across document types | Main natural transfer check; use official item scorer |
| BABILong qa1/qa2/qa3 | Retrieval and integration of one/two/three supporting facts | Composition extension; official tasks plus separately labeled controlled evidence-placement variants |
| QuALITY train+dev material used by EntiGraph | Existing corpus memory | Panel B only for the primary study |
| MMLU-Pro, GSM8K, IFEval | Unrelated reasoning, knowledge, and instruction following | Paired preservation probes; not tests of novel source knowledge |
| RepoQA | Code-memory transfer | Optional after main results; retain its function-reconstruction task and metric |

These benchmarks provide established public task definitions; older benchmarks remain useful for controlled interventions. Benchmark popularity is not the main validity argument. The key is that each dataset operationalizes a specific memory property. [9–16,18]

Do not present SQuAD, DROP, ROPES, or PwC as unseen task families for D2L: the released Mistral configuration names them in training/validation. GA's released supervised mixture also makes several familiar QA families unsuitable as clean task-transfer tests. Exclude NarrativeQA and HotpotQA from the main unseen-family panel. Exclude RULER's QA variants that reuse SQuAD/HotpotQA from our fresh synthetic panel.

Before finalizing natural items, create a compact exposure ledger per method: declared writer-training sources, available released data checked, exact/near source matches, unknowns, and selected evaluation IDs. Check available writer data for source overlap where practical, using exact hashes and multiple long text shingles. This is a selection safeguard, not a claim that all pretraining exposure can be ruled out. Do not assert that QASPER or MultiFieldQA is guaranteed absent from all upstream training merely because it is not named in a paper. Fresh randomized associations provide the strongest control against prior factual knowledge.

### Split and sample rules

- Fixed split seed: 20261113. Use source IDs/hashes to partition. All variants, edits, questions, lengths, and chunks of a source family stay in one split.
- Synthetic development: 8 independent source families. Synthetic main test: 24 independent families. Pilot: 8 development families only. Test families are not used to debug prompt quality.
- Natural development: 8 source documents per benchmark. Initial main test: 24 sources from QASPER and 24 from MultiFieldQA-en. Select by seeded sampling within source-length strata, without consulting model performance. Exclude unanswerable QASPER items from the main answerable analysis and retain them for the optional abstention study.
- For QASPER, keep all answerable questions on a selected source up to four, chosen by a fixed ID hash. MultiFieldQA generally supplies one question per source. Report actual source/question counts; do not manufacture extra natural questions.
- For EntiGraph, use the fixed development/test article partition described above and all eligible public questions, after removing few-shot exemplars and exact duplicates.
- This initial sample is a precision/budget starting point, not a power guarantee. Report uncertainty. If more evidence is needed, add a preregistered independent replication batch under a new manifest; preserve and report the original batch separately.

All source choices and question selection rules are frozen before scoring test predictions. Synthetic sources may be generated from official benchmark generators; this is a controlled benchmark modification, not new human data collection. Never choose sources by whether a method succeeds on them.

### Read-time protocol

Use greedy decoding, one sample, evaluation mode, and no cross-question conversation. Set one output budget per task for every system: 64 new tokens for structured keys; 512 for natural short-answer QA; 300 for EntiGraph's CoT format. Validate these budgets on development data. Track output-limit hits; if the budget demonstrably truncates valid development answers, revise the task-wide budget before freezing test runs.

Keep the same question wording, source identifier, instructions, answer options, and stop conditions across Panel A systems. The common closed-book prompt follows LIFT's title-based form: Please answer the question based on "{title}".\nQuestion: {question}\nAnswer:. Do not add answer-bearing summaries to titles. For R/H/C/O, insert the evidence/source in a common explicit evidence field and keep the question/answer instructions identical within that comparison.

Record source length separately from prompt length and generated length. Exact tokenization is by the common Mistral tokenizer for Panel A. EntiGraph uses its Llama tokenizer and is plotted separately.

Use official metrics for unchanged benchmark tasks. For controlled derivatives, report exact match and clearly defined field accuracy. Save per-question outputs, scores, and parsing status. Teacher-force gold answers only in the scoring process, never in writing or generation; report mean per-token negative log-likelihood and its paired change, rather than averaging perplexities across variable answer lengths.

## 6. Axis 1 — Information retention: what can the memory recover?

Question. Does the memory preserve broad attributes, precise details, and useful natural knowledge? We measure accessible information under specified probes, not information-theoretic losslessness of the weight representation.

### Controlled setup

Build a RULER-derived record-recall task with fresh identifiers and independently sampled values. Each source contains 32 records written as short grammatical sentences. Each record associates a unique key with a value of the form CATEGORY-six_digit_suffix. Use categories amber, birch, coral, delta, elm, flint, grove, and harbor, sampled uniformly. Keys are independent random 12-character uppercase alphanumeric strings; suffixes are uniform zero-padded six-digit strings, with collisions rejected within a family. Reject keys appearing in distractors.

Main sentence template: The registry entry for {key} has the assigned value {category}-{suffix}. Main questions: What category is assigned to registry entry {key}? and What is the complete assigned value for registry entry {key}? Preserve this template for the initial factorial study; template transfer comes later. Use public PG-19 validation text, an existing corpus used by long-context evaluations, for distractors. Pin the actual dataset revision and disjoint book/offset allocations in the data manifest; do not crawl or collect new text. Reuse a family's distractor stream across its paired length/load variants, with offsets logged. If using a different official RULER haystack, name and freeze that source as a separate configuration before test generation. [9]

For the same eight preregistered queried records, ask:

1. Coarse attribute recall: return the category.
2. Fine factual recall: return the complete value.

Use a 4,096-token source for the basic retention experiment, with unrelated distractor text filling the remaining space. The queried records, keys, and exact source are identical across systems. The writer receives all 32 records and no indication of which eight will be queried. Category and suffix queries are not supplied during writing.

Report category accuracy, full-value exact match, suffix accuracy, and gold-answer NLL. Also run an eight-option choice version of both probe types on the same memory, with balanced answer positions and the same chance rate. Category options are the eight category labels; fine-grained options share the correct category and differ only in their independently sampled suffixes, so knowing the category alone cannot solve the fine probe. Options are reader-visible evaluation inputs and never writer inputs. This helps distinguish a generative-format problem from factual access. It does not completely equalize information content or difficulty.

This experiment measures granularity of factual retention, not semantic gist in general: remembering a category label is a narrower ability than summarizing a long document. Use QASPER's annotated extractive versus abstractive answers as a complementary natural analysis, while acknowledging their questions differ in difficulty and reasoning demand. Do not claim that this observational comparison isolates precision alone.

Run B/M0/P/W/C/O. For the structured task, O contains only the relevant source record; it never supplies a completed answer in the prompt. Natural O is available only where genuine supporting-evidence annotations can be reconstructed without using the answer as evidence. Otherwise mark it unavailable.

### Natural setup

Encode each selected natural source once and answer its existing questions. Use QASPER's official answer scoring and MultiFieldQA's official QA F1. Keep answerable, extractive/abstractive, source-length, and evidence-count labels as descriptive strata. Do not combine their raw scores into one “memory score.”

### What the outcomes mean

- Strong coarse and weak exact recall suggests selective accessibility; first check output formatting, C/O performance, and answer NLL before attributing this to storage loss.
- Strong forced-choice but weak generation suggests a readout/formatting limitation worth separating from memory creation.
- P above W shows source-specific benefit; P and W both above M0 suggests that general adaptation also contributes.
- A precision gap persisting with good oracle reading is evidence of a memory-pipeline bottleneck, but does not alone identify whether the writer, capacity, or reader causes it.

For LIFT, add a post-hoc training-material coverage diagnostic: after the memory is sealed, check whether each source record's exact value appears correctly in its synthetic QA cache. Report unconditional performance first and covered/uncovered strata second. Never filter or regenerate training data using these results. If precise facts never appeared in the generated supervision, that is a writing-pipeline limitation, not evidence that LoRA weights inherently cannot represent them.

Deliverable: paired granularity plots, natural per-dataset gains, and example failures selected by predefined error categories rather than by dramatic appearance.

## 7. Axis 2 — Sensitivity, specificity, and invariance

Question. Does the update track a small factual change, while leaving unrelated facts stable? Can it ignore a change that should not alter the answers?

Reuse the 24 synthetic test families at 4,096 tokens. For each original source create two variants:

- Factual edit: replace one queried record's suffix with a new valid suffix. Keep its category, key, and all other facts fixed. Match token length where feasible and always record any tokenization difference.
- Irrelevant edit: change a distractor sentence of comparable token length. Keep all answer-bearing facts and their positions fixed as closely as tokenization permits.

Encode each variant from the original source-free state. This tests whether independently created memories reflect the source. It is not an incremental update or deletion test.

Evaluate the changed record and seven unchanged queried records. Report:

- Update success: accuracy for the old answer under the original memory and the new answer under the edited memory, including the joint success rate.
- Stale-answer rate: how often the edited memory still emits the old value.
- Locality: accuracy change on the seven untouched records.
- Irrelevant-change robustness: prediction/accuracy changes after the distractor edit, alongside an identical-source re-encoding control.

For LIFT use paired training seeds and deterministic cached teacher requests where inputs are identical. A factual edit can change the preceding-paragraph context of later teacher requests; regenerate every request whose full input changed. Do not reuse a cache just because the current sentence is unchanged. Rerun eight selected families with extra optimizer seeds before interpreting small effects as sensitivity rather than training variation.

Use a matched wrong-source memory from Axis 1 as the specificity control. Include B/C/O as diagnostics. Counterbalance replacement values across families so the conclusion does not depend on a preferred category or suffix.

Measure task behavior, not raw distances between LoRA factors: equivalent updates can have different factorizations. A weight-space diagnostic must use effective updates and be labeled exploratory.

Interpretation: tracking the new fact while preserving untouched facts is desirable memory behavior. Failing to change can reflect underencoding; changing many unrelated answers can reflect interference or stochastic writing. This axis separates these possibilities better than comparing correct versus arbitrary wrong memories alone.

EntiGraph: not applicable without new training. Do not simulate a source edit by editing its retrieval index and calling it a parametric-memory update.

## 8. Axis 3 — Scaling: length, fact load, and evidence position

Question. Is the limiting factor the amount of source text, the number of independent facts, or where the facts occur?

These must be separate interventions. A single plot against natural context length cannot distinguish them.

### 3A. Distractor-length scaling

Use the same 32 facts and eight queried records from each synthetic family. Construct sources of 4,096, 16,384, and 32,000 tokens, adding only answer-irrelevant text. Use a deterministic token-aware builder; preserve entire fact sentences and log exact lengths. “32K” in figures means 32,000 source tokens, leaving room for the question and answer within a 32,768-token reader window.

Balance queried evidence across five relative-position bands. Keep its assigned relative-position band consistent across lengths, while recording exact token offsets and native chunk boundaries. Distractors must not introduce the same keys or contradict the facts. Any required reordering is logged: fixed absolute position and fixed relative position cannot both be maintained as source length changes.

Run all three systems using native writing/composition, without hidden truncation. Plot retention against length, together with actual written rank/bytes, write compute, and read latency. Reuse the 4K memory from Axis 1. Add 64K/128K sources only after the basic study is working; C will generally be unavailable there without changing the backbone's positional setup.

### 3B. Information-load scaling

At fixed 32,000-token source length, vary the number of independent records: 32, 128, 512. Fill the remainder with the same distractor distribution. Reject and rebuild a family if all complete fact sentences cannot fit; never silently truncate facts.

Use two query sets:

- The same eight anchor records present at every load, to measure interference on fixed facts.
- Sixteen additional records sampled uniformly from the available facts at each load, to estimate average recall over the memory's contents. For 32-record cases, select without overlapping the anchors where possible.

Do not multiply anchor accuracy by the number of facts and call it capacity. If reporting “expected retrievable facts,” use the uniformly sampled set, show its uncertainty, and state that it is probe-dependent—not a lossless-storage estimate.

### 3C. Position diagnostic

If the length curve deteriorates, use eight preregistered families at 16K with one anchor record placed at 10%, 50%, and 90% of the source, holding total length and other facts fixed. This is an additional write intervention and a secondary diagnostic; do not run a full length × load × position grid initially.

Interpretation: loss from distractors suggests writing/selection or composition difficulties; loss from added facts at fixed length suggests interference or capacity pressure. Similar failure in C/O points to reader/task difficulty. A rise in native D2L storage with length means accuracy is being bought with additional memory capacity; show that tradeoff rather than attributing every trend to a fixed-size bottleneck.

EntiGraph: report accuracy by natural article length and question type only as descriptive strata. One trained checkpoint cannot identify a causal length boundary.

## 9. Axis 4 — Compositionality: combine memories without losing or separating their content

Question. Can independent memory pieces coexist, and can the reader connect facts stored in different pieces? Composition is a memory property; TIES, concatenation, and averaging are interventions used to study it.

Use two experiments. Preserve the native method first, then investigate alternative mergers.

### 4A. Preservation under composition

For eight preregistered synthetic source families, create four independent 4,096-token blocks, each with eight unique facts and keys. The full 16,384-token source contains 32 facts. Query two records per block. Construct eight families in Axis 3 this way from the outset so their native full-source memory and eight anchor questions can be reused.

Compare:

1. Each block encoded independently, queried about its own facts.
2. The complete concatenated source encoded by the method's native long-source procedure.
3. The independently encoded block updates combined using the alternatives below.

Evaluate after combining 1, 2, and 4 blocks; sample the same number of probes per block. Report retention of earlier blocks and mean retention across all included blocks. Correct for the trivial dilution caused by averaging more updates through an explicit scaling control.

GA's native path accumulates its native pre-normalization statistics. D2L uses its native generated-factor combination. LIFT's main full-source path generates QA and optimizes on the whole source by its native recipe. Merging independently trained LIFT LoRAs is our composition extension, not an original LIFT capability claim.

Keep the distinction between two questions clear: native long-source writing versus post-hoc merging of independently written memories. Native LIFT QA generation can use preceding text across block boundaries; isolated block generation cannot. A further union-of-fixed-block-QA training control can isolate this difference, but it must be labeled a modified composition control rather than the native full-source recipe.

### 4B. Integration across memory pieces

Use BABILong qa1/qa2/qa3 as an established integration task. First run the official tasks unchanged on the same frozen-memory protocol. Differences between qa1/qa2/qa3 are descriptive because their question distributions differ. [12]

Then create a controlled placement variant from the same public instances: preserve the facts, their semantic order, query, total source length, and distractor set, while shifting padding/chunk boundaries so the necessary evidence lies within one writing block or across multiple blocks. Do not reorder time-dependent bAbI facts arbitrarily. If an instance cannot satisfy this placement constraint, exclude it by a documented structural rule before running models.

Use 8 development and 24 test instances per selected task for this extension, with family-level source independence. Score final-answer exact match, atomic supporting-fact recall probes generated by deterministic templates, and full-context/oracle-evidence reading. Report joint-answer accuracy conditional on all atomic probes being correct, with the denominator and its uncertainty. Do not treat this conditional statistic as a causal estimate: selecting on successful atomic recall changes the subset.

This distinguishes coexistence (both facts are retrievable) from integration (the reader can use them together). An integration failure with successful atomic recall motivates a different recommendation from simple forgetting.

### Alternative merger protocol

Implement alternatives on the same cached independent block updates within each method. Never merge adapters from different methods or different base models.

| Rule | Definition and role |
| --- | --- |
| Sum / exact concatenation | Sum effective updates; concatenating appropriately scaled low-rank factors is an exact representation of this operator |
| Mean | Mean of effective updates, with a separate global strength control |
| Rank-truncated sum | Form the summed operator and compress by truncated SVD to a fixed deployment capacity |
| TIES | Apply the published trimming, sign-election, and disjoint-merge procedure to effective task deltas; then apply the same deployment compression where required |

Use the official TIES algorithm and cite it. Log exact tie-breaking, trimming convention, and parameters. Do not average arbitrary LoRA A and B factors: factor bases are not aligned. Normalize all exports to the actual ΔW, including alpha/r conventions. D2L's head-bias contribution must be subtracted before independently merging source deltas and added once afterward. [17]

For TIES, preserve the reference algorithm's canonical parameter-vector scope and global trimming/sign conventions; applying it independently within each layer is a different intervention unless verified equivalent. Process tensors in a CPU/disk-backed or streamed implementation if necessary, validating against the reference on small matrices. Do not require all dense model deltas to reside on GPU simultaneously. Report merger construction time and transient memory as well as the final adapter size.

Use development-only global strength selection from {0.25, 0.5, 1.0, 2.0} for each method/rule. For TIES test retained fractions {0.2, 0.5, 1.0} on development sources. Freeze all choices before test evaluation. Report the unmodified native result too. Because mean and sum differ only by scale for a fixed block count, do not interpret an advantage caused solely by a different strength as a new composition mechanism.

Report both native capacity and fixed deployment capacity. For fixed capacity, begin with ranks 8, 32, and 128 within each method, and always report actual total bytes and target layers. Equal rank across GA, D2L, and LIFT does not equal equal capacity because they update different matrices. Claims about universal capacity matching require a separate equal-total-byte comparison.

Compare native online accumulation with the same method's offline accumulation on identical block statistics, where the method supports both. Weighted means must retain counts; repeated pairwise averaging is not an equal-weight mean. Offline TIES is not inherently associative, so a streaming-TIES experiment is a new algorithm. Do not require order invariance when chronology carries meaning.

Deliverable: curves of single-block retention, composed retention, integration, storage, and read cost. This section should explain whether the limiting factor is scale, normalization, rank compression, interference, or integration—only to the extent the controls support that explanation.

## 10. Axis 5 — Transfer: reuse a memory beyond one question format

Question. Does an encoded source remain useful when the downstream request differs from the writer's training process?

Separate two forms of transfer:

1. Read-task transfer: reuse exactly the same frozen memory for direct recall, paraphrased recall, forced-choice recognition, and a simple two-fact comparison. For the synthetic task, use deterministic, manually specified templates fixed on development data. Evaluate all eligible predeclared variants; do not select the phrasing that produces the best result. For natural QA, compare free-form answers with options only when the original benchmark supplies options; do not generate answer options using test gold answers and treat them as a new benchmark.
2. Source-domain transfer: compare behavior on randomized records, QASPER scientific text, MultiFieldQA document types, and optionally RepoQA code. Report this as transfer of a complete memory pipeline, not a causal domain effect: domains also differ in structure, length, and question demands.

Use P/M0/C/O as available. A memory-only failure is most informative when the corresponding evidence-reading condition succeeds. For LIFT, keep the teacher, sentence policy, and optimization recipe fixed across domains; changing to a code-specialist teacher would be a separate adaptation experiment.

For EntiGraph, reuse its existing QuALITY memory for the original multiple-choice task and a deterministic question-format variation, such as changed option order. Track the correct option after permutation and counterbalance positions. This tests formatting robustness, not transfer to new source knowledge. Do not evaluate it on new QASPER sources as though those documents had been encoded in the released checkpoint.

Deliverable: transfer gaps on identical memory handles and descriptive cross-domain results. There is no need to create additional LIFT memories for the core read-task analysis.

## 11. Axis 6 — Capability preservation: does memory interfere with other abilities?

Question. While a source-specific memory remains active, how does the model perform on unrelated tasks?

Use 24 existing source-memory handles per Mistral system, selected in advance: eight from each length in Axis 3, balanced by source-family hash. Each system receives the same selected sources and the same preservation questions. Evaluate M0 and P, with B as the common reference. Clear the conversation/KV cache between questions, but keep the memory active. No source title or document evidence is supplied to these unrelated tasks.

Use a fixed development/debug set and a disjoint test probe set:

- MMLU-Pro: 280 test questions, 20 per subject, sampled by fixed hash. Use a fixed five-shot prompt and constrained option-letter likelihood scoring. Label this a reduced multiple-choice preservation probe, not the benchmark's standard CoT leaderboard score. Keep the examples, candidate-token scoring, and normalization identical before/after adaptation.
- GSM8K: 100 test problems with the official few-shot prompt, fixed decoding budget, and official final-answer extraction. The writer does not see these problems.
- IFEval: 100 existing prompts with official strict and loose instruction-following metrics.

Specify task-wide generation limits from official evaluators and freeze them on development data. Save the evaluator revision, task YAML, few-shot IDs, and prompt tokens. Do not silently inherit a different chat template for each model. For likelihood scoring, test the tokenization of candidate labels in their exact prompt context; do not assume a letter is always one token.

Report per-task score changes, per-memory variation, invalid-output rates, and a pooled distribution of paired changes. Also stratify degradation by memory write length/size. Do not average MMLU-Pro, GSM8K, and IFEval into a single capability number.

Predeclare 3 percentage points as a practical reporting margin per task. A “no material harm” claim requires the relevant confidence interval to exclude a degradation larger than that margin. A nonsignificant difference does not establish preservation, and this small initial probe set may be inconclusive. Distinguish source variation from question-sampling uncertainty.

For EntiGraph, run the identical before/after comparison against Llama-3-8B. Because both are base models, instruction-following scores may be near floor; report that limited sensitivity. Do not add instruction tuning to improve the preservation evaluation. The observed effect includes the released continued-pretraining package and replay; it does not isolate EntiGraph's augmentation algorithm alone.

## 12. Axis 7 — Retrieval complementarity and practical cost

Question. Under a specified deployment budget, when should the user rely on weights, retrieval, or both?

### Retrieval setup

Implement a transparent deterministic BM25 baseline first. Use the same source text as the writer, 512-reader-token chunks with 64-token overlap, BM25 k1=1.2, b=0.75, a pinned lexical tokenizer, and stable chunk-ID tie-breaking. Store source offsets. Specify tokenization and case handling in config. Do not use gold evidence, answer type, or answer text to choose chunks.

Use question text as the retrieval query. Source identifiers are metadata, and should be included consistently if needed to disambiguate documents. No gold answer options are available to the retriever unless the evaluation condition explicitly defines the whole visible multiple-choice question as its query for all systems.

Evaluate evidence budgets of 512, 1,024, and 2,048 reader tokens, including evidence headers. Pack ranked chunks deterministically; record any partial final chunk. Remove duplicated overlapping text with a deterministic offset-based rule. R and H must receive byte-identical evidence for each question at each budget. If the complete prompt exceeds the reader window, reduce the task-wide budget on development data or mark the condition unsupported; do not truncate only one system's prompt.

For Panel A, the primary index is the current episode's source only. This measures accessing one known memory. A later distractor-library index tests selecting among memories and must be reported separately. For EntiGraph, use the full encoded QuALITY source corpus as the primary index for both base and adapted models. A source-article-only index is an explicitly routed/oracle-document diagnostic, not the default whole-corpus retrieval result.

BM25 is a transparent first baseline, not a claim to strongest available retrieval. Before a final general recommendation that parametric memory outperforms retrieval, add a pinned strong open dense retriever, for example BAAI/bge-m3, using its official implementation and documented query/chunk handling. Freeze its revision and configuration before test evaluation. Retain BM25 and add the dense results rather than choosing the winner per test item. The native EntiGraph paper's retrieval setup can be an additional named compatibility condition; do not silently substitute it for this shared controlled setup. [19]

### Comparison

Run B/P/C/R/H, with C only where the full source fits. On synthetic records and QASPER, report retrieval evidence coverage when gold evidence is known. For each evidence budget, compare:

- R versus B: value of external evidence.
- P versus M0: value of the parametric-memory recipe.
- H versus P: what retrieved evidence adds to weights.
- H versus R: what weights add given the exact same retrieved evidence.

Break results down by exact/coarse recall, source length, and successful/failed evidence retrieval. These strata are diagnostic, not evidence that H's mechanism is causally identified. If only an oracle-evidence hybrid helps, the deployment problem may still be retrieval quality.

Do not conclude complementarity from H beating P alone; H must also be compared with R. Do not compare different retrieval budgets as if they were the same resource condition.

### Cost accounting

Measure on named hardware, at fixed precision and reader batch sizes. Report batch-1 latency and at least one common throughput setting. Synchronize GPU timing; separate warm-up, model loading, and steady state. Run five warm-ups and at least 30 repeated read measurements on a fixed development subset; preserve per-request timings and report median and p95. Use the same input/output workload for each timed pair; also report natural end-to-end generation latency so different output lengths remain visible.

Record:

1. Writing: source preprocessing, teacher generation, optimization or hypernetwork inference, serialization; wall time, aggregate accelerator-seconds across devices, peak memory, and teacher input/output tokens.
2. External memory setup: splitting, indexing, embedding and reranking if used; wall time and storage.
3. Reading: retrieval, prefill, decoding, end-to-end latency, throughput, peak memory, and bytes read from memory storage where measurable.
4. Storage: raw source, retrieval index, per-source update, native sufficient statistics, and source-independent writer weights separately.

For LIFT, generation and training may overlap. Measure the actual cold pipeline wall time, and separately measure cached-QA optimization. Do not sum overlapping wall times or treat parallel teacher GPUs as free. Fixed shared writer residency and per-source memory storage are different deployment costs. For C/R, include a fairly implemented persistent prefix/KV-cache condition where applicable and feasible; its residency and invalidation costs must be counted.

Use a query-count curve rather than one universal efficiency claim:

```text
total_cost(q) = one_time_write_or_index_cost + q × mean_read_cost.
```

For two systems, report a break-even query count only if the denominator has the right sign and the workload is comparable. Show that setup cost may never amortize over a realistic query count. Plot quality against total cost at q = 1, 10, 100, and 1,000, with units and actual hardware specified. Distinguish GPU-time cost from dollar estimates; any pricing assumptions must be explicit and dated.

For EntiGraph, only read-time and storage costs are directly measured here. Historical writing costs may be quoted from the paper as reported estimates, but are not our hardware measurements and should not be used as an exact measured break-even point. Its global corpus memory also has a different amortization unit from a per-document LIFT memory.

Deliverable: quality–cost curves and a conditional usage guide: for example, whether a method is useful for frequent coarse queries, precision queries with retrieval, or a particular storage/latency budget. Recommendations must follow observations rather than a predetermined narrative.

## 13. Lower-priority extensions

Implement only after the core measurements work:

- Answerability awareness: query absent random keys and QASPER's public unanswerable cases. Report answerable accuracy, false-answer rate on absent information, abstention coverage, and risk–coverage curves if confidence scores are used. Calibrate thresholds on development only. Do not equate refusal to a single string with calibrated uncertainty.
- Incremental revisability: append new facts or replace old ones and measure update success, interference, and writing cost. Distinguish recomputing a memory from maintaining it incrementally. A source-independent hypernetwork writer does not automatically guarantee a supported incremental update rule.
- Partition robustness: hold the source and facts fixed while shifting writing-block boundaries. Keep this separate from retrieval chunk boundaries. It tests dependence on an arbitrary storage partition.
- Code-memory transfer: run RepoQA with its original source/prompt/metric, and a task-wide output budget sufficient for function reconstruction. Do not relabel exact function generation as simple symbol lookup.

Deletion/unlearning and temporal versioning are useful future desiderata, but need their own operational definitions and potentially additional training. They are not required for the first paper version.

## 14. Analysis and statistical rules

### Primary contrasts

Freeze one main contrast per axis before inspecting test results:

| Axis | Primary contrast |
| --- | --- |
| Retention | P−M0 and P−W for full-value exact match; paired coarse/fine results |
| Sensitivity | Joint original/new-answer success, with unchanged-fact accuracy change |
| Scaling | Paired 32K−4K retention at fixed facts; 512−32 fact-load retention at fixed length |
| Composition | Composed versus isolated-block retention, plus cross-block integration |
| Transfer | Paired read-format change on identical memory, with reader evidence control |
| Preservation | Adapted-minus-source-free score for each unrelated task |
| Retrieval | H−R at identical evidence, alongside P/R quality–cost curves |

Report absolute scores and paired changes; avoid normalized-gain ratios when the denominator is near zero or a context baseline performs poorly. P−M0 is a recipe gain, while P−W is stronger evidence of source specificity. Neither alone proves exact fact storage.

### Uncertainty

The independent unit is normally the source family, not each question. Use 10,000 paired cluster-bootstrap resamples of source families, keeping questions, edits, lengths, and memory variants of a family together. Report 95% intervals. Include source-level distributions and actual sample sizes. Do not treat repeated lengths of the same source as independent documents.

For preservation, use a crossed resampling analysis over source memories and probe questions, preserving method pairing. EntiGraph has one fixed memory checkpoint: resample source articles/questions for task uncertainty, but do not claim this estimates variation over EntiGraph training runs. LIFT's repeated seeds estimate optimization variation conditional on its fixed teacher cache; generation variation requires a separate cache replicate.

Primary analysis is descriptive with intervals and predeclared practical margins. If performing confirmatory significance tests across the primary contrasts, apply a stated family-wise correction such as Holm within each axis. Label exploratory subgroups and merger sweeps as exploratory. Do not select a model/rule on the test set and then give its unadjusted confidence interval as though selection had not happened.

### Failure accounting

Every scheduled run has a status: ok, oom, timeout, invalid_output, writer_error, unsupported, or not_applicable. Persist the exception and config hash. Do not silently drop hard sources, regenerate unsuccessful memories, or shorten inputs after seeing accuracy.

Report accuracy conditional on completed valid runs and the completion rate separately. For deployable end-to-end success, count model/writer failures as failures under a stated timeout policy; mark infrastructure outages separately. Accuracy alone should not hide a method that frequently fails to create a memory.

Do not diagnose an inherent limitation of LoRA from the failure of these three writers alone. Our controls can identify promising explanations—readout difficulty, poor source encoding, interference, scale mismatch, or compression—but a representation-level impossibility claim would require a different capacity study with stronger optimization/readout controls.

## 15. Workload and execution stages

Do not launch the complete matrix first. Implement resumable runs and a dry-run manifest that counts memory writes, teacher requests, training tokens, reads, estimated device-hours, and storage. Resource limits belong in runner config. If no allocation is available, finish the CPU tests/data manifests and report the blocked hardware stage; do not invent measured costs.

### Stage 0 — Infrastructure and native compatibility

1. Create lockfiles and per-method environments.
2. Load each system, its source-free control, and tokenizer; verify actual reader identity.
3. Run one tiny native example per method and export/reload/reset checks.
4. Build source/question isolation, benchmark adapters, and synthetic builders.
5. Produce a dry-run manifest and a recipe/compatibility report.

Exit criteria: correct source coverage, no writer access to evaluation questions, no query-induced memory changes, valid metrics on saved predictions, and a documented LIFT Mistral port.

### Stage 1 — Feasibility and first visible results

Use eight development episodes: four synthetic 4K sources, two QASPER sources, and two MultiFieldQA sources. Run B/M0/P/W/C, with O where available, plus one R/H evidence budget. Reuse each written memory for all of its questions. Profile teacher generation and LIFT training on these sources, including at least one longer development source before forecasting long-context costs.

In parallel at the project level—not necessarily on the same GPU—run the EntiGraph mapping, prompt validation, and fixed-checkpoint base/adapted development comparison. No EntiGraph training is needed.

Exit criteria: an inspectable result table and traces, working restart/cache behavior, plausible cost forecast, and no unresolved leakage/state-reset bugs. Performance does not need to improve for this stage to be successful. Do not tune until every method “wins.”

### Stage 2 — First matched test release

Run retention and natural QA on the frozen test set: 24 synthetic 4K sources plus 48 natural sources, for 72 primary LIFT memory writes, excluding development/smoke runs. W reuses a derangement of these memories. Add read-format variants and retrieval/hybrid reads without additional training. Run the EntiGraph fixed test partition.

This is the smallest useful scientific release. It establishes the common-backbone comparison and source-specific behavior before a major scaling sweep.

### Stage 3 — Controlled boundaries

- Length sweep: 48 additional LIFT writes (24 families × two extra lengths).
- Sensitivity/invariance: 48 additional writes (24 factual edits + 24 irrelevant edits).
- Fact-load sweep: 48 additional writes (24 families × two extra loads at 32K).

At this point the specified main data matrix totals 216 primary LIFT writes, excluding development, repeated seeds, smoke checks, and optional experiments. Most evaluation axes reuse these handles. Capability preservation uses a preregistered subset of the length-sweep memories and does not require new writes.

### Stage 4 — Mechanistic composition and extensions

- Independent block memories: 32 additional LIFT writes (eight families × four blocks), reusing eight full-source memories from Stage 3. Merger sweeps reuse the same block handles.
- Repeated optimization seeds: 16 extra writes for eight selected episodes and two additional seeds, with fixed teacher caches.
- Position, BABILong, code, dense retrieval, and abstention are separately enumerated manifests. BABILong placement variants can require many additional writes; do not hide them in the original count.

Thus the main plan plus the stated block experiment and seed repeats requires 264 LIFT writes before optional extensions, plus development/native checks. This number describes the plan, not a requirement to consume that budget before learning anything. Forecast each stage from measured token counts and timings, and keep scope decisions visible in the experiment manifest.

## 16. Repository layout and concrete deliverables

Suggested layout; adapt names to an existing project without changing the interfaces:

```text
configs/                  # artifact pins, recipes, data/sweep/run budgets
third_party/              # pinned upstream checkouts or submodules
src/memory_study/
  writers/                # ga, d2l, lift, fixed_entigraph
  readers/                # shared prompt/likelihood interface
  data/                   # benchmark adapters and source-only builders
  composition/            # native paths and explicit experimental mergers
  retrieval/              # BM25, then optional dense implementation
  evaluation/             # scorers, capability probes, timing
  analysis/               # paired statistics and figure/table generation
tests/                    # meaningful invariants listed below
manifests/                # immutable source/question/split/run manifests
artifacts/                # memory handles, teacher caches, exports
results/                  # append-only predictions, costs, run statuses
reports/                  # provenance, coverage, recipes, generated tables
```

Implement a CLI supporting prepare, validate, write, evaluate, analyze, and dry-run stages. These commands are requirements to implement, not claims that a package already exists. Each command takes a config path and explicit output root; no hidden dependence on working-directory state.

### Minimum run configuration

```yaml
study_version: v1
panel: mistral
stage: feasibility
split_seed: 20261113
methods: [ga, d2l, lift]
artifact_lock: configs/artifacts.lock.json
recipe_policy: official_general_qa_with_documented_mistral_port
writer_question_access: forbidden
source_lengths_tokens: [4096, 16384, 32000]
reader:
  precision: bfloat16
  do_sample: false
  reset_conversation_per_question: true
lift:
  training_seed: 42
  synthetic_questions_per_sentence: 5
  learning_rate: 0.00005
  num_train_epochs: 5
  lora_rank: 128
  lora_alpha: 256
  target_modules: all-linear
  teacher_cache_required: true
retrieval:
  kind: bm25
  chunk_tokens: 512
  overlap_tokens: 64
  evidence_budgets_tokens: [512, 1024, 2048]
  k1: 1.2
  b: 0.75
runner:
  resume: true
  dry_run_before_execution: true
  budget_config_required_for_batch: true
```

The above is a study-level config; the fully resolved native recipe and environment must also be saved. Hardware allocation, timeouts, and total budget are deployment inputs, not scientific hyperparameters to invent in this document.

### Required records

Each memory record must include source ID/family/split/hash, source bytes and token counts, writer/reader revisions, complete recipe hash, source coverage and chunk offsets, creation seed/cache ID, write-time/cost measurements, stored rank/bytes, serialized update hash, and any compatibility patch hash.

Each prediction record must include run ID, panel, source and question IDs, method, memory hash, condition, template hash, exact read prompt/token counts, retrieval evidence IDs/text hash if present, raw output, parsing status, task score, timing, and resource status. Gold answers belong to scoring records; do not serialize them into writer inputs or prompts.

Each run manifest must distinguish native_recipe, compatibility_port, and experimental_intervention. Cache keys must include all settings that change outputs. Resume only on exact config/source/hash matches. Never reuse a cached prediction across distinct memory hashes or retrieval evidence.

### Required implementation tests

These tests guard the experiment's scientific meaning:

1. Question isolation: changing downstream questions/answers/evidence annotations does not change the writer request or memory-cache key. Changing source text does.
2. State isolation: A→B→A episode execution matches independent A execution under fixed seeds; question order does not change memory hashes or deterministic predictions beyond measured numeric tolerance.
3. Coverage: every intended source token is processed exactly according to the declared chunk policy; no hidden longest-input truncation, lost tails, or accidental repeated bias.
4. Native parity: wrapper versus official native paths agree on short development fixtures; export/reload agrees with in-memory reads; source-memory-off behavior is checked against B.
5. LIFT supervision: assistant-only labels, stopping callback, unique/padded examples, and full effective batch match the resolved official recipe. Check unsupported system-role formatting explicitly.
6. Composition algebra: low-rank concatenation reproduces the sum of effective updates; strength normalization is correct; factor reparameterization does not alter a merger defined on effective updates. Use small analytical matrices before GPU models.
7. Metric integrity: official scorers agree with saved fixture results; invalid answers remain in denominators; option permutations preserve gold mapping.
8. Retrieval parity: R and H receive identical evidence bytes at a given budget; indexing never accesses answers or gold evidence.
9. Manifest integrity: all paired conditions have matching source/question IDs; family splits are disjoint; failed/unsupported cases remain visible.

### Reports the coding agent must produce

- implementation_status.md: implemented commands, unresolved blockers, exact commands to reproduce the pilot.
- recipe_and_compatibility.md: actual loaded artifacts, reader equality checks, native versus common prompts, LIFT port changes, resolved upstream defaults, and patch diffs.
- data_manifest.jsonl and exposure_ledger.md: source/question IDs, splits, source construction, eligibility and exposure checks, exclusions.
- workload_forecast.json: write/read counts and estimates based on measured pilot timings, with uncertainty and hardware.
- Per-question JSONL results and per-write/per-read cost records.
- Automatically generated per-axis tables/figures with paired intervals, denominators, and completion rates.

Do not hand-enter paper numbers into our measured-results files. Keep published reference results, smoke checks, development choices, and frozen test results separate. The first handoff is complete when another agent can reproduce the pilot from the lockfile/configs and trace any result back to its source, memory, prompt, and recipe.

## 17. References and authoritative implementation links

Numbered references are for the study specification; pinned repositories/configs are authoritative for implementation details. Verify and record dataset/evaluator revisions during preparation instead of downloading moving main branches during a test run.

[1] Chen et al. Generative Adapter: Contextualizing Language Models in Parameters with a Single Forward Pass. ICLR 2025. https://proceedings.iclr.cc/paper_files/paper/2025/hash/447708674d7f30492ca5338b36b07d0c-Abstract-Conference.html

[2] Official GA code and released model. https://github.com/chentong0/generative-adapter ; https://huggingface.co/generative-adaptor/Generative-Adapter-Mistral-7B-Instruct-v0.2 . Particularly inference.ipynb, fastlora/model.py, and the checkpoint's adapter_config.json.

[3] Charakorn, R., Cetin, E., Uesaka, S., and Lange, R. T. Doc-to-LoRA: Learning to Instantly Internalize Contexts. ICML 2026. https://proceedings.mlr.press/v306/charakorn26a.html

[4] Official D2L code and checkpoints. https://github.com/SakanaAI/doc-to-lora ; https://huggingface.co/SakanaAI/doc-to-lora . Particularly mistral_7b_d2l/args.yaml, src/ctx_to_lora/modeling/hypernet.py, src/ctx_to_lora/modeling/lora_merger.py, preprocessing/collators, and run_eval.py.

[5] Mao, Y., et al. LIFT: A Novel Framework for Enhancing Long-Context Understanding of LLMs via Long Input Fine-Tuning. ICML 2026. https://proceedings.mlr.press/v306/mao26g.html

[6] Official LIFT code. https://github.com/MuLabPKU/LIFT . Particularly configs/adapter/lora_128.yaml, configs/training/lift_lora.yaml, configs/generator/vllm-qwen2.5-everysentence-5.yaml, configs/generator/vllm-qwen2.5-backend.yaml, lift/synqa/every_sentence.py, lift/synqa/synqa_server.py, lift/utils.py, pred/loogle/pred_lift_loogle.py, and example.ipynb. Use this long-input LIFT repository, not the unrelated diffusion-language-model project with the same acronym.

[7] Yang, Z., Band, N., Li, S., Candès, E., and Hashimoto, T. Synthetic Continued Pretraining. ICLR 2025. https://proceedings.iclr.cc/paper_files/paper/2025/hash/6dcf277ea32ce3288914faf369fe6de0-Abstract-Conference.html

[8] Official EntiGraph code, model, and synthetic corpus. https://github.com/ZitongYang/Synthetic_Continued_Pretraining ; https://huggingface.co/zitongyang/llama-3-8b-entigraph-quality ; https://huggingface.co/datasets/zitongyang/entigraph-quality-corpus . Particularly tasks/quality.py, utils/prompt_utils.py, inference/llama.py, and evaluation.py.

[9] Hsieh et al. RULER: What's the Real Context Size of Your Long-Context Language Models? 2024. https://arxiv.org/abs/2404.06654 ; official code: https://github.com/NVIDIA/RULER

[10] Dasigi et al. A Dataset of Information-Seeking Questions and Answers Anchored in Research Papers. NAACL 2021 (QASPER). https://aclanthology.org/2021.naacl-main.365/ ; official resources: https://allenai.org/data/qasper

[11] Bai et al. LongBench: A Bilingual, Multitask Benchmark for Long Context Understanding. ACL 2024. https://aclanthology.org/2024.acl-long.172/ ; official code/data: https://github.com/THUDM/LongBench . Use the v1 MultiFieldQA-en task, not an unmarked replacement with LongBench v2.

[12] Kuratov et al. BABILong: Testing the Limits of LLMs with Long Context Reasoning-in-a-Haystack. 2024. https://arxiv.org/abs/2406.10149 ; official code: https://github.com/booydar/babilong

[13] Pang et al. QuALITY: Question Answering with Long Input Texts, Yes! NAACL 2022. https://aclanthology.org/2022.naacl-main.391/ ; official data: https://github.com/nyu-mll/quality

[14] Wang et al. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. 2024. https://arxiv.org/abs/2406.01574 ; official evaluation: https://github.com/TIGER-AI-Lab/MMLU-Pro

[15] Cobbe et al. Training Verifiers to Solve Math Word Problems. 2021 (GSM8K). https://arxiv.org/abs/2110.14168 ; official data: https://github.com/openai/grade-school-math

[16] Zhou et al. Instruction-Following Evaluation for Large Language Models. 2023 (IFEval). https://arxiv.org/abs/2311.07911 ; official evaluation: https://github.com/google-research/google-research/tree/master/instruction_following_eval

[17] Yadav et al. TIES-Merging: Resolving Interference When Merging Models. NeurIPS 2023. https://arxiv.org/abs/2306.01708 ; official code: https://github.com/prateeky2806/ties-merging

[18] RepoQA: Evaluating Long Context Code Understanding. 2024. https://arxiv.org/abs/2406.06025 ; official code: https://github.com/evalplus/repoqa

[19] BGE-M3 model and official FlagEmbedding implementation. https://huggingface.co/BAAI/bge-m3 ; https://github.com/FlagOpen/FlagEmbedding
