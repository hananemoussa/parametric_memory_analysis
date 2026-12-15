# Implementation status — 14 November 2026

Canonical project: `/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis`.
Original plan unchanged: SHA256 `e015260e885a2c5e5df80502b7ef21677621cac86c93f61d535a6ed0929e0b41`.
The user authorized all axes at approximately64 families, with official implementations and unchanged recipes. This supersedes the earlier staged pilot budget. Development and test remain separate.

## Completed evidence

The latest write-up contains534 completed scored test shards across primary, benchmarks, retrieval, read extensions, partitions, incremental, controlled integration and optimizer seeds. This count includes explicitly flagged completed-with-failures shards; it is not a count of complete experiments. See `analysis_round1_writeup.json` for denominators, failed rows, paired intervals and per-axis completion. Missing cells remain missing.

GA and LIFT primary evaluations cover all64 families in each of synthetic, QASPER and MultiFieldQA. GA full-value synthetic recall is0/512; LIFT64/512. QASPER family-macro F1 is.2121 forGA and.2664 forLIFT; MultiFieldQA is.2217 and.3492 respectively. These are recipe-level observations, not causal method rankings. LIFT retains two primary teacher-failed sources as failed memory rows: qasper-1807.08089 and multifieldqa-0b141e9f331a3822f063. Source-free/full-context controls remain. D2L's primary table is incomplete and availability-biased until recovery completes; do not rank methods from its partial cells.

GA benchmark36/36, retrieval24/24, read extensions16/16, partitions32/32, incremental32/32 and controlled integration40/40 shards have finished. LIFT primary24/24, retrieval24/24, read extensions16/16 and incremental32/32 have finished, including retained writer failures. Other LIFT benchmark, controlled integration, variant, seed and merger jobs continue. GA merger development8/8 is complete and selection is frozen; D2L and LIFT selection remains incomplete. Test merger jobs are dependency queued.

## Repairs and passed gates

- GA128K: native16K exported factors bit-identical; full128K source coverage passed,40.94seconds writing and62,495,654,912bytes peak GPU allocation on80GBA100. The local port slices feature columns around the unchanged official merge and suppresses unused source-writing logits/KV output. NativeMLP remains unchanged. A proposed MLP tiling port failed GPU equality and was rejected; its incident is archived. GA variant recovery8585802 is queued behind passed gate8585782, then preservation, composition and maintenance dependencies can proceed.
- D2L: original writing already used chunk microbatch1 and official CPU combination. The previous validation compared this with full-batch quantized execution, causing numerical-parity failures. New validation requires bit-identical fresh factors and exact generated tokens under the declared same execution policy through the official generate path. GPUgate8585745 passed on3development sources. No full-batch numerical identity is claimed. Recovery covers all failed/missing scopes and reuses unchanged sealed source caches. Primary recovery is actively reading with compatibility checks passed; successful prior shards are retained.
- NativeQwenLIFT export/reload equality passed after applying symmetric original Qwen3norm and official Liger instance patches. This is distinct from the Mistral backbone port used in PanelA.
- Official BGE-M3 asset/loader repair passed GPU execution; complete GA/LIFT retrieval results are available.
- EntiGraph startup now has a multiprocessing main guard. Paired development932questions/model and native compatibility64questions/model are complete. Initial300-token adapted answers included4length-limited outputs. A task-wide600-token budget recovered valid completions for2of those questions, passing the development-only completion gate before test release. Remaining invalid/length-limited outputs count as wrong. Initial development files and config are archived; native eight-sample compatibility retains300tokens. Current controlled development accuracy is504/932 adapted and354/932 base; these are development results only.

## Full evaluation coverage and remaining work

PanelA retains the entire registered scope:

- Primary64synthetic,64QASPER,64MultiFieldQA: B/M0/P/W/C/O, generation/recognition/NLL, paraphrase transfer and nativeBM25 R/H budgets512/1024/2048.
- Variants:64families, factual/irrelevant edits, identical re-encoding, four independent4Kblocks,16K/32K/64K/128Klength,128/512fact load and10/50/90%anchor positions. Shorter baselines are reused.
- Composition:1/2/4blocks; sum,mean,rank-truncated sum,TIES; native capacity and ranks8/32/128. Eight separate development families freeze global strength/TIES density before64family tests. Official PEFT deployment and unchanged authors' global TIES functions over complete parameter vectors; singleton port controls retained. Fixed-rank sum and truncated sum are operator aliases, not distinct mechanisms.
- Official benchmarks:64BABILong instances each forqa1/qa2/qa3;96RepoQA tasks across48repository clusters. Official constructors/prompts/scorers; RepoQA8192output allowance explicitly documented.
- Controlled integration: user-approved31sharedqa1,64qa2,64qa3, within/across placements and deterministic atomic probes. All318placements pass native token/byte audits.61qa1structural exclusions retained; ordinaryqa1remains64. qa1moves one sentence across a boundary; LIFT has no native external writing partition.
- Preservation:64memories balanced4/16/32K;98MMLUPro,96GSM8K,96IFEval. Official scoring/templates except explicitly derivative MMLU constrained likelihood. Crossed source/probe intervals required.
- Retrieval: officialBGE-M3 episode/library dense retrieval and libraryBM25; matched R/H evidence at512/1024/2048. Real-tokenizer packing parity passed.
- Read extensions: two-fact comparisons, absent random keys, QASPER answerability. Lexical abstention is diagnostic, not calibrated confidence.
- Incremental:192new full-recomputation sources plus GA/D2L native fixed-block append/replace maintenance, distinct from globally rebalanced whole-source recomputation. Native LIFT warm-start unsupported; fresh recomputation included.
- Partition robustness:64identical16Ksources with half-window shift; full token coverage and changed edge-block capacity recorded. LIFT marked not_applicable.
- Optimizer variation: seeds43/44 over64families×original/factual/irrelevant/identical;512fresh LIFT trainings with fixed teacher caches.
- Cost: batch1/4 prefill/decode, warmups/repeats, cold load, retrieval/full-context prefix-KV reuse and amortization. GA writer residency explicit. Per-method cost reports remain separate from aggregate completion counts.
- LIFT supervision: post-seal exact-value coverage in teacher questions/answers, without data filtering.

PanelB EntiGraph uses the pinned Meta-Llama-3-8B base and official adapted checkpoint, unchanged native formatting/inference/parsing/voting, with an explicit BF16 singleGPU runtime port. Full paired test8585845 is running:3677questions/model, original and reordered options. Mapping:53dev/213test article records,265unique text families, no cross-split duplicate text family. Prompt audit passed. Summary8585846 follows test. Whole-corpus retrieval, capability preservation and dedicated cost axes for PanelB remain pending implementation/execution; do not call all PanelB axes launched or complete.

## Provenance and operations

All18pinned upstream repositories checked clean on14November. `configs/implementation_registry.json` distinguishes official code/checkpoints, local wrappers, constructions/scoring derivatives, and fresh source-specific LIFT training.56CPU invariant tests passed; GPU checks are separate evidence. Released-writer exposure on natural sources is not cleared, so unseen-source generalization is not established.

OfficialPG19training extension was user-approved:36books,64disjoint family streams, original validation prefixes retained; only64K/128Kconditions need it. Facts/questions unchanged. Teacher prompts, segmentation, five-epoch training and retry budgets remain native. Eight observed teacher-failed sources are retained across scopes without extra retries; primary includes two. Longer source teacher serving uses32Kcontext with unchanged8000output allowance. Requests exceeding32Kremain failures.

Exact recovery IDs and per-scope manifests are recorded in `analysis_round1_pipeline.json` and `configs/recovery_nov14_*.json`; incidents preserve original failures. Use preemptible-quad80GB for memory-heavy jobs and four-GPU teacher; lightweight jobs also use preemptible-nextgen. Slurm refused extending active controlled-LIFT workers beyond12h, so one bounded24h continuation per active worker is queued after its original task (8585965/66/67). These skip completed scored shards and reuse sealed memories. Pending controlled workers3/4were extended to24h. Scientific training recipes did not change.

The first write-up is regenerated from completed scored test data only. November16/17scheduled write-ups remain queued. Queue/preemption and long-source LIFT cost make completion timing uncertain; the3–4day target is an initial honest write-up, not a promise all cells will finish. Persistent records/results stay under this project; large reconstructible caches/environments use PAS2836scratch. Prior status is archived under `analysis_round1/incidents/implementation_status_before_nov14.md`.
