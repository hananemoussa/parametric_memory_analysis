## Method change: Replace EntiGraph with Prompt Distillation (PD)

We are refining the scope of our study to focus on reusable parametric adaptation of already instruction-tuned models, as this better represents the setting in which agents learn from new experiences after deployment.

We will therefore drop EntiGraph from the study. Its original training recipe involves continued pretraining of a pretrained base model followed by instruction tuning, making it less suitable for our setting. It is also considerably more computationally expensive than the alternatives.

Instead, we will evaluate **Prompt Distillation (PD)** alongside Generative Adapter (GA) and LIFT. These three methods represent distinct paradigms of reusable parametric memory: amortized weight generation, supervised fine-tuning, and context-conditioned self-distillation.

### 1. Reference implementation

- Paper: *Efficient Knowledge Injection in LLMs via Self-Distillation*, Kujanpää et al., TMLR 2025.
- Paper link: https://openreview.net/forum?id=drYpdSnRJk
- Official codebase: https://github.com/kallekku/prompt-distillation

Read the paper and inspect the official implementation before integrating PD. Reuse the authors' implementation wherever possible rather than implementing the method from scratch.

### 2. Model and training configuration

Use our existing Mistral-7B-Instruct-v0.2 backbone. PD does not require access to the corresponding pretrained base model.

The teacher is the frozen, original instruction-tuned Mistral model with the source document provided in context. The student is the same model equipped with a trainable LoRA adapter, without access to the source document. The student minimizes forward KL divergence from the teacher's token distributions at corresponding answer-token positions.

Use the following configuration, adapted from the published recipe to keep computation manageable:

| Hyperparameter | Value |
|---|---|
| LoRA rank | 128 |
| LoRA alpha | 256 |
| Target modules | All attention and MLP projections |
| Learning rate | 1e-5 |
| Optimizer | AdamW |
| Weight decay | 0.1 |
| Gradient clipping | 1.0 |
| Distillation temperature | 2.0 |
| Teacher answer-generation temperature | 1.5 |
| Training epochs | 5 |
| Effective batch size | 4 |
| Precision | BF16 |
| Loss | Forward KL divergence |
| Regularization | None initially |

The authors use larger adapters in their main experiments, but their rank ablation demonstrates strong performance at rank 128. Document our configuration as a computationally constrained Mistral adaptation of PD rather than an exact reproduction.

Preserve any other essential implementation details from the official code, including its loss normalization and temperature treatment.

### 3. Training-data preparation

- Reuse the source-derived training questions already generated for LIFT using Qwen3.6-27B. Do not regenerate questions unnecessarily.
- Use up to 128 distinct training questions per document, with coverage across its content. For MuSiQue, use up to eight questions per supplied passage.
- Generate answer trajectories using the frozen Mistral teacher conditioned on the relevant source, with temperature 1.5 and a maximum of 512 answer tokens.
- Cache these trajectories for reuse.
- The generated answers provide the shared token prefixes for teacher and student predictions. Unlike LIFT, PD should not optimize ordinary cross-entropy against these answers as hard targets.
- Never expose benchmark evaluation questions, answers, supporting-evidence annotations, or scoring rubrics during memory construction.

Use Mistral's native chat template consistently. Ensure that the teacher and student distributions are compared at the correct corresponding answer-token positions, accounting for their different prompt lengths. Exclude prompt tokens and padding from the loss.

Use complete source documents whenever they fit within the context window. For longer sources, use documented source segmentation without silently discarding information.

### 4. Integration with the existing evaluations

PD should replace EntiGraph in all currently planned evaluations. Do not change the agreed datasets, sampled cohorts, scoring procedures, or baseline conditions.

| Evaluation | PD configuration |
|---|---|
| Information acquisition | Train one reusable adapter per source document. |
| Fine-grained recall | Reuse the independently trained document adapters. |
| Counterfactual sensitivity | Independently train adapters for original and edited documents. |
| Transferable reasoning | Distill complete MuSiQue passage collections without access to downstream reasoning questions. |
| Procedural learning | Distill source-conditioned behavior using the regulatory documentation, without access to test scenarios. |
| Cumulative learning | Pool cached source-specific training examples for joint learning; continue optimizing the existing adapter for sequential learning. |
| Memory composition | Merge effective weight updates relative to the original Mistral checkpoint, not raw LoRA factors. |
| Sequential revision | Continue optimizing the existing adapter on the revised document's distillation examples. |
| Capability preservation | Reuse the independently trained document adapters. |
| Efficiency and retrieval | Include question generation, teacher inference, answer generation, and distillation in the reported writing cost. |

For sequential learning, keep the teacher fixed to the original instruction-tuned Mistral checkpoint while warm-starting the student from the previously learned adapter. This is our extension of PD to sequential memory acquisition.

### 5. Efficiency and implementation priorities

We are working under a tight deadline. Integrate PD into the existing `parametric_memory_analysis` infrastructure rather than creating a separate project.

- Reuse existing LIFT training questions, benchmark manifests, source documents, evaluation code, and reporting infrastructure.
- Where practical, share the frozen backbone between teacher and student by disabling the adapter during teacher forward passes.
- Perform teacher forward passes without gradients. Avoid storing enormous full-vocabulary logit caches on disk; use efficient recomputation or bounded caching.
- Cache trained adapters and answer trajectories so that no memory is reconstructed unnecessarily across evaluations.
- Stop scheduling new EntiGraph experiments and remove it from the active execution configuration. Preserve existing results and useful provenance, but do not spend additional resources on EntiGraph.
- Perform a short end-to-end smoke test on an existing natural document, verifying answer-token alignment, loss computation, adapter application, and successful evaluation. Then immediately launch the production evaluations.
- Do not undertake extensive refactoring, hyperparameter searches, or additional validation campaigns.

The PD paper also proposes regularized distillation using unrelated instruction examples to preserve general capabilities. Defer this variant until we have results from standard PD and understand its failure modes.

Our immediate priority is obtaining comparable results for GA, LIFT, and PD across the existing evaluation suite, without repeating completed work or introducing new experimental confounds.