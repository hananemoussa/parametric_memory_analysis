# Theta-200M on Copper Finch

December 14, 2026

Can a pretrained model of neural-network weights help write a new story into a language model? This pilot compares optimization in Theta's latent space with direct optimization of the same projection. The adapted Qwen checkpoint answers the questions in both conditions.

## Reviewed results

| Condition | Story QA | Unrelated Python | Token-limit stops |
|---|---:|---:|---:|
| Base, title only | 2/20 (10%) | 13/16 (81.3%) | 0/36 |
| ICL, full story in prompt | 19/20 (95%) | 13/16 (81.3%) | 0/36 |
| Direct weights | Pending | Pending | Pending |
| Theta-200M latents | 0/20 (0%) | 0/16 (0%) | 35/36 |

Theta's source loss fell from 3.783 to 0.047, yet it produced no correct completed answer. The trace evidence shows a generation failure under the tested update. Some story content surfaced in the reasoning, including on unrelated prompts.

## Answer review

Codex inspected the generated responses against the original reference answers using the original trial's rubric. Equivalent wording earned credit, compound questions required every requested component, and a correct string that appeared only in thinking did not earn credit. Responses that hit the generation cap counted as unsuccessful and were tabulated separately. This review used the visible condition identities and had no independent human adjudication.

Theta reached the cap on 19/20 story responses and 16/16 Python responses. All 35 ended without a closing thinking marker and in a short token cycle (period ≤80 with >95% agreement across the last 512 tokens). The sole completed generation credited the baker with repairing the clocks. The story credits Tavi with wooden-cased clocks and Mira with metal-cased clocks. The loops also carried story fragments onto unrelated tasks. For example, the Python list-length question became entangled with the story's blue teapot.

## Setup

Both writers started from the existing anti-loop Qwen3.5-0.8B Copper Finch checkpoint (`d1671a178705bcab7644806d23c535517f35723b`). The only writable tensor was the layer-23 MLP down projection (`model.language_model.layers.23.mlp.down_proj.weight`, 1,024 × 3,584). Each writer used the same 135 story tokens after a title prefix, teacher-forced next-token cross-entropy on those story tokens, and 24 Adam steps with seed 42. The question inventory and references were reserved for evaluation. Each arm chose its learning rate by the lowest story loss after one step on a three-value grid fixed before evaluation, then restarted from the original weights.

Direct optimization updates a full delta. Theta uses the released Theta-200M encoder and decoder with the published embedding for the selected layer, in seven windows of 2,048 weight tokens and with an empty description signal. The 1,835,008 latent coordinates produce a residual update `decode(z) − decode(z₀)` on the original tensor. The local experiment uses unconstrained Adam on the latent values and adopts the released notebook's residual parameterization. Both arms verified that the initial tensor exactly matched the starting checkpoint and produced the same initial source loss, 3.78335. The seven-window order also matched official detokenization exactly. [Theta latent optimization](https://weightspacelabs.ai/theta/#sec-latent-optimization) · [Released training notebook](https://github.com/weightspacelabs/theta/blob/7953fb4206bb00522661e397c56a4da22c9bd74d/notebooks/train.ipynb)

The Qwen model answered ten held-out story questions and eight unrelated Python questions, with two sampled answers per question. It received the title as a cue in the no-story conditions. The original prompt template, per-item seeds, thinking mode and decoding settings were used (`temperature=0.6`, `top_p=0.95`, `top_k=20`, `presence_penalty=1.5`, cap of 32,768 generated tokens). Base and full-context ICL are the original reviewed controls. The samples are repeated decodes on the same questions. The study covers one short, existing synthetic story and one optimized checkpoint per arm. The eight Python questions provide a narrow check for changes in unrelated behavior.

## Writing cost

| Writer | Chosen LR | Final source loss | Setup | Optimization | Peak allocated GPU memory during optimization | Weight change, relative L2 |
|---|---:|---:|---:|---:|---:|---:|
| Direct weights | 0.0003 | 0.00871 | 6.7 s | 5.9 s | 1.93 GiB | 23.9% |
| Theta-200M latents | 0.01 | 0.04713 | 88.6 s | 11.2 s | 2.77 GiB | 80.2% |

Writing ran on NVIDIA A100-PCIE-40GB GPUs. Setup is one cold observed run per method. It includes local model loading and, for Theta, weight encoding and initial decoding. Optimization includes the source-only learning-rate sweep. Queue time, model export, answer generation and Theta pretraining are outside these times. This pilot matched optimization steps and target weights. Relative update norms and the numbers of optimized coordinates differed.

## Reproducibility

- Local wrapper and launcher are [scripts/theta_copper_finch.py](../scripts/theta_copper_finch.py) and [slurm/theta-copper-finch.sbatch](../slurm/theta-copper-finch.sbatch). Theta source is pinned to `7953fb4206bb00522661e397c56a4da22c9bd74d` and the Theta-200M checkpoint to `1ca50ef01360affdefa2f704371f9d51ba7291d8`. A local Transformers 5 compatibility flag permits loading the published config with its required settings.
- Retain raw sampled answers, the two edited tensors and calibration traces under `/fs/scratch/PAA0201/hananemoussa/pma-theta/pilot`. Direct job `9052549_0` and Theta job `9052636_1` generated the records. The runner used Torch 2.11.0, Transformers 5.13.0, vLLM 0.26.0, Diffusers 0.37.0 and Safetensors 0.8.0.
- The sealed inventory SHA-256 was `c909d9a400ab18bb81ca3230fedc854231ebd6c9e7b81e6fbb95002dd4b5f547`. The source text SHA-256 was `a1458f5160240f3a446e682f0b4d650531a1f040697a3f7967b9f8624d233eed`. The starting tensor SHA-256 was `1866748ce87d32cfee34891d2fa393fdfeee77447935f6a31d036e4b80332a48`. The Theta checkpoint weights SHA-256 was `b0cf54a408762e83673edb3308c3c2f752a840911eecf8090d5d78cdd1c12bbc`.
