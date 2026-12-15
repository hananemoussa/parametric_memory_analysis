# Recipe and compatibility audit

This is the Stage 0 implementation record. Native smoke results are separate from development and frozen test results. The original specification is preserved byte-for-byte in `PROJECT_PLAN.txt`.

## Artifacts and environments

All four official code commits are checked out in `third_party/`. All six model revisions resolved through the Hugging Face metadata API. Downloaded Mistral and GA files, plus D2L's saved configuration, have SHA-256 hashes in `artifact_preparation.json`. Code checkouts are unchanged; the local wrappers carry their own file hashes.

GA has an isolated, fully resolved environment in `environments/ga.lock`, with its installed package list in `ga_environment.freeze.txt`. Core versions match upstream: PyTorch 2.3.1, Transformers 4.42.4, PEFT 0.11.1, Accelerate 0.32.1. `setuptools==70.3.0` is an explicit operational dependency needed by PEFT's import of torch C++ extension utilities. No FlashAttention dependency is required for the selected official SDPA inference path. D2L, LIFT, and EntiGraph environment inputs are preserved separately; those environments are not installed or validated yet.

Caches and Python environments live under `/fs/scratch/PAS2836/hananemoussa/parametric_memory_analysis` through `.cache` and `.venvs` symlinks. ESS reached its 500,000-file quota. These are reconstructible scratch assets; source code, manifests, memory artifacts, results and reports stay in the project directory. No other projects were modified.

## GA

The first check uses the official notebook's short-source `concat` export path and explicit `fastlora_weights` reads. The wrapper rejects sources longer than 1,024 tokenizer tokens; it must not be used for the 4K pilot until native long-source accumulation is implemented and validated. Query tokens are never sent to the writer. SVD RNG is seeded per write. Cached factors are sealed and verified before/after reads; source records are persisted separately from evaluation objects.

The GPU report records all original pretrained parameter tensor hashes before and after loading the released writer, configuration and tokenizer comparisons, B versus zero-update M0 logits, native single-segment versus M0 logits, A→B→A repeatability, native/export/reload output parity, and question-order stability. The zero-update M0 path prevents query-conditioned writing. Native emitted factor shapes and scaling are authoritative; `fastlora_max_rank=128` must not be mistaken for the allocated serialized factor dimension. Effective numerical rank and cached sufficient statistics are still pending.

The smoke timing includes integrity hashing and validation overhead. It is not a steady-state latency benchmark or a cost forecast. The required five warmups and 30 timed repeats are not yet run.

## D2L

Audited chain: `run_eval.py` → `ctx_to_lora.eval_utils.run_eval` → dataset preprocessing and generation collator → `Hypernet.generate_weights` → `combine_lora` → patched reader layers. Main wrapper implementation remains pending; do not use convenience `internalize(text)` as a substitute.

The saved Mistral args specify maximum context chunks of 512 and quantized context encoding. `hypernet.py` passes `quantize_ctx_encoder` specifically to the context encoder's model loader. This is not a license to quantize the matched reader. `generate(..., use_base_input_as_ctx=False)` is required. `combine_lora` allocates `(n_chunks + 1) * rank`; its head bias is included once. A future cached path must avoid calling the merger again on already combined factors and must test native reset and static-only controls independently.

## LIFT-LoRA Mistral port

Use the frozen official five-QA-per-sentence recipe: rank 128, alpha 256, all-linear targets, learning rate 5e-5, five epochs, batch setting 4, accumulation 1, no weight decay, no gradient checkpointing, and constant scheduler. Teacher remains pinned Qwen2.5-72B-Instruct. No substitute teacher, QA generation, or LIFT training has run.

`MistralSystemFoldTokenizer` preserves the literal helpful-assistant system text in the first user message. `lift_tokenizer_port.json` verifies the official masking boundary rule against the downloaded Mistral tokenizer. It is a tokenizer compatibility check, not validation of the full official trainer. Sentence segmentation, complete teacher request/response caches, server generation defaults, the dataset stop callback, partial-batch repetition, distributed effective batching, and the native-backbone smoke check remain required.

## EntiGraph

The exact pinned `QuALITY('all')` loader produces 266 title/author entries, 265 distinct article texts, and 4,609 questions. Its first 53 entries are development; 213 entries are test. One text appears as both `The Haunted Fountain\r\nA Judy Bolton Mystery` and `The Haunted Fountain: A Judy Bolton Mystery`, by Sutton, Margaret. Source families are keyed by text hash so these entries are not treated as independent families.

The manifest uses the native formatter with `sep_after_question='\n'`, the unchanged few-shot prefix, and title/author/year metadata, without injecting article text. Native inference appends the stop reason to output before parsing; preserve this when implementing generation. Parser fixtures include invalid answers. The initial overlap scan found no few-shot question substring matches; a more complete exact/near overlap audit is still required before final scoring. Existing authentication was tested, and access to the gated Meta-Llama-3-8B base was denied; details are in `entigraph_base_access.json`. No EntiGraph training or model evaluation has run.

## Continuation: native sequential and first synthetic component

See `ga_long_compatibility.json` for exact native/reload/statistics parity at 1,025, 4,096 and 16,384 text tokens on A100. The separate `GASequentialWriter` preserves upstream balanced chunks (including BOS and masked tail padding), native pre-norm-sum accumulation and SVD RNG. It stores both emitted factors and native outer products with the pre-normalization RNG state. The earlier short-only wrapper remains unchanged. `sequential-long` is a separate upstream algorithm and has not been substituted or declared equivalent.

Eight PG-19-backed 4K development families and their book/offset ledger are now saved. The four-source GA-only development component uses fixed task-type output instructions and a 512-token R/H evidence budget. Original smoke outcomes, the format diagnostic and development outcomes have separate run IDs. `scripts/analyze_ga_pilot.py` produces the development report; the original CLI smoke analyzer excludes development runs. D2L preparation follows its native uv.lock plus install.sh post-sync overrides, without updating GA dependencies.


## Stage 1 resolved recipe additions (13 November 2026 UTC)

The common reader requests and exact token IDs are frozen in manifests/stage1_reads.jsonl. GA uses the already validated native sequential1024 recipe and reuses its four compatible synthetic memory handles. D2L uses its native context template, affixed balanced nominal512 split, collator, factor generation and native combination with head bias once. Exact per-chunk token IDs/lengths and shapes are recorded for every source. Its common reader is BF16 and all pretrained tensor values/dtypes matched the plain reader;217 context-encoder Linear4bit modules retain native NF4 double quantization. Native/cache generation tokens, source-free/reset logits passed. Actual native LoRA scaling is45.254833995939045, with DeltaW=alpha*B.T@A. SDPA is an explicit common-reader/context-encoder compatibility choice; the native aggregator retains its own kernel configuration.

LIFT uses the pinned official Torch2.7.1/Transformers4.53.2/PEFT0.16.0/vLLM0.10.0/accelerate1.9.0/spaCy3.8.7 runtime. OpenAI client1.90.0 satisfies vLLM's declared compatibility range; an initially chosen1.97.1 was rejected by the solver and no model run used it. The official en_core_web_sm3.8.0 wheel is hashed. Teacher serving uses BF16/tensorparallel4/context16384, output8000/concurrency64, and the pinned teacher's generation configuration, not an invented temperature0. The native client and parser generate854 source-only sentence requests; logs preserve full requests/responses.

LIFT's optimization runs on native completed-QA cache files, retaining native per-epoch shuffling, padding, assistant-label masking and the five-epoch callback. System text is folded verbatim for Mistral. Native Trainer enables Liger; export/reload comparisons replay the same kernel patches on both models. Controlled benchmark reads reload the sealed adapter into the common SDPA reader without training patches. CPU batching/callback invariants passed; GPU training/export checks and the separate native-backbone trainer smoke are not preclaimed.
