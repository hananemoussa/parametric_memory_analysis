# Implementation status — 14 November 2026, evening maintenance

Project: `/fs/ess/PAS2836/hananemoussa/parametric_memory_analysis`.
The original plan remains unchanged (SHA256 `e015260e885a2c5e5df80502b7ef21677621cac86c93f61d535a6ed0929e0b41`). The user authorized approximately64-family evaluation across all applicable axes, official implementations, and parallel preemptible execution. Controlledqa1uses the approved31shared instances; ordinaryqa1and controlledqa2/qa3remain64. The PG19training extension remains explicitly authorized and sealed.

## Current scientific progress

684 completed scored test shards appear in the latest aggregate, including processed source-specific teacher failures. Shards are execution units, not independent samples or completed experiments. `analysis_plan_coverage.md` and `.json` track47registered method/axis cells with explicit denominators and live queue snapshots.

All three methods finished primary retention/natural QA, retrieval/hybrids, read-only extensions and incremental full recomputation. GA/D2L also finished all official BABILong/RepoQA, writing-boundary robustness and controlled integration shards. LIFT has35/36benchmark shards and17/40controlled integration shards processed at the audit snapshot; the rest are resumed. All-method scaling/edit/position variants, preservation, optimizer seeds, merger tests and native maintenance remain incomplete, with running or dependency-queued recovery jobs.

Primary64-family results: GA/D2L/LIFT exact synthetic value recall0%/0%/12.5%; QASPER family-macroF1.2121/.00725/.2664; MultiFieldQA.2217/.06985/.3492. LIFT retains its two primary failed teacher sources as failed memory rows. These are complete-recipe observations, not causal attribution to writer type or a claim that LoRA cannot store facts. Memory-off, wrong-memory, recognition, NLL and full-context/oracle controls remain in the aggregate. The low D2L scores are scientific outcomes under the declared validated execution path, not a reason to select different test settings.

EntiGraph closed-book/option-transfer test is complete:3677questions per model per variant. Original-order unconditional accuracy is2049/3677=.55725 foradapted versus1445/3677=.39298 forbase. Article-family macro paired gain is.16335,95%interval[.14363,.18321] over212unique test text families. Invalid/unfinished answers remain incorrect. Option-order results and raw traces are in `entigraph/results.json`. These Llama results remain separate from PanelA.

Research figures now export to `figures/primary_paired_gains.pdf`/`.png` and `figures/analysis_plan_coverage.pdf`/`.png`, with numeric CSV and hashed provenance. Primary error bars use10000paired family-bootstrap resamples; no pooled cross-dataset score is created.

## Quota incident and recovery

The shared ESS quota interruption stopped all scientific jobs before this check. Failed/stale-running records remain preserved; the persistent JSON scan found no corrupt JSON. Idle logs were copied to scratch and verified against lossless persistent gzip archives before replacing originals with symlinks, recovering2,974,732,293bytes. `log_archive_nov14.json` records exact hashes. At the check, ESS had approximately187GBavailable; the project occupied about38GBpersistently, while source memories/caches use PAS2836scratch.

`quota_recovery_nov14.json` records one bounded recovery pass, jobs8590731–8590751. It covers GA/D2L variants, all-method preservation, unfinished native LIFT teacher/training, benchmark and controlled integration training, seeds43/44, development-only merger selection, full64-family sum/mean/SVD/TIES tests, native GA/D2L append/replace comparisons and missing D2Lcost. Successful shards and sealed memories are reused. Existing model-side teacher failures receive no extra retries. Recovery reports retain infrastructure failures separately.

A local composition manifest incorrectly included operational job ID in its immutable payload, preventing exact restart after interruption. The new payload excludes job ID/status; mathematical merger code is unchanged. Completed development families remain retained; interrupted families resume under the new runner provenance. Official PEFT/TIES implementations are unchanged.

## Previously missing PanelB paths now submitted

`entigraph/extensions_pipeline.json` records the current chain: index8591068 completed, exact evidence packing8591069 running on12CPUworkers, seal8591070, retrieval development8591071, paritygate8591072, fulltest8591073, preservation8590858, cost8591074 and summary8591075. The serial packing chain was superseded before any extension test reads. Both preservation jobs have exceeded250/290probes; packing has made verified per-question progress. Complete GPU validity of the retrieval/cost paths is not yet claimed; retrieval test waits for the development gate.

- Whole-corpus retrieval indexes all265unique encoded article texts from266native metadata records. It uses unchanged pinned rank_bm25 and official BGE-M3 at512/1024/2048reader-token budgets. Query text only; no answer/options or gold source routing. Overlap-aware packing, partial final chunks and exact R/Hprompt/evidence parity are sealed. Both models evaluate all3677test questions; eligible full-source controls are separate, and oversized contexts are explicitly unsupported.
- Preservation reuses exactly the existing98MMLU-Pro,96GSM8K and96IFEval probes. Both base checkpoints receive identical raw frozen probe text and native BOS, without instruction tuning or an invented chat template. Real Llama candidate-token continuation boundaries are validated. Official GSM8K/IFEval scorers and the declared MMLU likelihood derivative are used. Paired uncertainty is over questions for one fixed checkpoint pair, not over training runs; floor-level instruction following limits sensitivity.
- Dedicated cost uses BF16Transformers/SDPA as an explicitly labeled deployment alternative to native vLLMscientific scoring. Shared PanelA timing implementation measures batch1/4,5warmups/30repeats,64fixed greedy decoding steps, prefill/decode, cold-process loading, prefix/KVreuse and storage. OS/disk caches are uncontrolled. Historical EntiGraph writing cost is not measured or used as an exact break-even estimate.

All extension settings come from the plan or prior development-only budget validation; none are selected from closed-book test performance. Controlled EntiGraph generation remains600tokens after its original paired development validation; native temperature.1/eight-sample compatibility remains300. New retrieval development diagnostics retain invalid/truncated answers rather than dropping them.

## Validation, provenance and limitations

60CPUinvariant tests passed, including4new tests for gold-isolated retrieval queries, unchanged official QuALITYquestion formatting, answer-free preservation prompts and actual Llama candidate boundaries. Existing GPUgates remain passed: GA16Kfactor identity/full128Kcoverage (62.5GBallocated peak), exact D2Lsame-execution factors/read tokens on3devsources, nativeQwenLIFTexport/reload, BGEindex, effective-operator singleton deployment and controlled-source boundary/byte audit. Rejected MLPtiling is archived and unused.

GA128K uses only validated merge-column slicing and suppression of unused source-writing outputs; native MLP/hidden states/chunking/SVD remain unchanged. D2L uses official preprocessing/generation with declared chunkmicrobatch1 and official CPUcombine/headbiasonce; full-batch quantized numerical identity is not claimed. LIFT is fresh source-specific Mistral training using the official fixed teacher and five-epoch general-QA recipe, explicitly a backbone/template port. Teacher failures stay visible without test-driven resampling. The original31qa1structural choice and61search exclusions remain unchanged.

All18pinned official repositories remain read-only references. Local wrappers, constructions, training, runtime ports and scoring derivatives are listed in `configs/implementation_registry.json`; source/checkpoint/data locks and per-run hashes remain authoritative.

The GA training-data inventory is now pinned at `9aacaed191b2d3dcd75cb36120ee44c1b6ed3db3`. A separate CPUjob audits the released readable SFT/MetaICL JSONL files against128frozen natural primary sources using exact normalized hashes and16spaced64-word shingles. This is a post-selection diagnostic: it cannot change the test manifest. SlimPajama/tokenized pretraining copies are excluded from this bounded audit, and D2L/full-backbone exposure remains unknown. Do not claim unseen-source generalization from absence of a match.

Native LIFT external partition/warm-start interventions are not applicable. EntiGraph new-source edits, causal length/load interventions, new-domain memory writing, alternative mergers and per-document writing costs are not supported by its fixed checkpoint. Missing numerical cells stay missing. The3–4day objective remains a first honest write-up, not a promise that all slow native LIFT trainings and queued sweeps finish by then.

## Reproducible reporting

Run `PYTHONPATH=src .venvs/ga/bin/python scripts/summarize_entigraph_extensions.py`, `PYTHONPATH=src .venvs/ga/bin/python scripts/summarize_analysis_round.py`, `PYTHONPATH=src .venvs/ga/bin/python scripts/audit_analysis_coverage.py`, and `PYTHONPATH=src .venvs/d2l/bin/python scripts/plot_analysis_progress.py`. The existing November16/17write-up jobs remain scheduled. Previous status records are archived under `analysis_round1/incidents/`.

## Final follow-up repairs and dependency audit

The scheduler audit also found two LIFT variant read workers OOMing because32resident adapters require80GB. Pending variant train/read tasks are now restricted to preemptible-quad. Existing40GBtraining workers are allowed to finish; one bounded80GBread-only continuation follows each. Completed source memories are reused. Failedvariant4/5reads are queued as8591134; additional read-only continuations are8591135–8591139. A report-based completion barrier8591150 replaces dependencies on arrays containing failed infrastructure attempts.

One RepoQAteacher cache is valid JSONLines but contains a Unicode line separator that Pythonstr.splitlines treats as a record boundary. Its419physical records/2093QA pairs were decoded using LF boundaries and serialized with Unicode escapes; every parsed QA object is identical. No teacher request was regenerated. The original bytes/seal are archived, the new hash is recorded in `teacher_jsonlines_repair.json`, and benchmark29training/evaluation resumes as8591140. D2Lcost measurements failed only at JSONserialization of tensor-valued layer indices; converting those metadata values to integers fixes the save path. Replacement8591141 is queued; timing mathematics unchanged.

Composition and native maintenance no longer wait for unrelated variant reads when their source handles already exist. `quota_recovery_nov14.json:early_axis_release` records ready/waiting family manifests and jobs8591151–8591160. GA has24ready composition families, D2L64and LIFT16at release; D2L/LIFT still require their development-only selection to complete. Ready LIFTpreservation memories also start separately. Every waiting family remains in the registered remainder; no families were removed.

Scheduled aggregate rebuilds now also refresh PanelBextension summaries, the47cellcoverage audit and PDF/PNGfigures. `artifacts/provenance/entigraph_extensions_v1.zip` preserves the original extension launcher; v2archives the parallel preparation path and shared timing implementation. Actual job states take precedence over any historical snapshot in this file.

## Later follow-up — newly completed results and targeted repairs

All36LIFTbenchmark shards are now processed (including3retained teacher-failure shards). Native D2Lmaintenance completed all64families; GA completed24ready families. All methods finished development merger selection; scientific sum/mean/SVD/TIES sweeps are running. EntiGraph preservation completed290probes/model, all read-cost profiles (including D2L) completed, and EntiGraph retrieval development/parity passed before full retrieval test release.

EntiGraph preservation point scores (base→adapted): GSM8K47/96→38/96; IFEvalstrict7/96→3/96; reduced MMLU-Pro35/98→33/98. None of the paired intervals excludes more than3percentage points of harm; do not claim capability preservation. IFEval is near floor and has many output-limit hits. See`entigraph/extensions_results.json`for intervals and unconditional denominators. EntiGraph prefix/KV cost profiles changed greedy output in2of12development comparisons; these timings cannot be labeled an exact quality-preserving optimization. This affects interpretation of the timing condition, not the native vLLMtest predictions.

`maintenance_followup_nov14.json` records bounded repairs8592924–8592933. Variant11's40GBtraining OOM prevented source-memory creation, so its replacement includes full unchanged-recipe training on80GB. The other active40GBvariant workers now have80GBtraining-and-reading continuations, rather than read-only retries that would fail if training itself OOMs. Completion-barrier dependencies were updated.

Six controlled LIFTshards contained138read OOMs on40GB. Their failed rows and original consolidated results are archived with verified hashes; only OOMcache entries are removed for80GBretry. Valid predictions keep their original timing provenance, and genuine exhausted teacher failures are retained. Active controlled workers have one80GBcontinuation each to catch any later failures; the pending worker is routed toquad. All scientific sample counts, source memories, prompts and training recipes are unchanged.

The corrected exposure audit completed57,169readable official GA SFTrows, including11,888decoded MetaICL examples, with no exact/sampled64-word matches to128frozen natural sources.910tokenized auxiliary files mislabeled`.jsonl`are explicitly excluded; pretraining/D2Lexposure remains unknown.61CPUinvariants pass, including the new infrastructure-retry preservation test.

Closing snapshot:684scored shards; controlled LIFTshards7,13,14have now completed on80GBwith all72/96/96reads valid. Their66previous OOMrows remain archived; shards20/21are running and22queued. All18official repositories are clean.
