LATEST ADDITIVE UPDATE — November 18, 2026
The current PDF has 39 pages. Nine sections marked New were added after Axes
2, 3, 6 and 7, using 18:57 UTC result summaries and 18:58 UTC cost records.
All 30 earlier pages of content remain. Later dated tables supersede earlier
partial samples and pending statements.

New: completed BioCite edits and controls; full 64-document LIFT training
seeds; updated all-document recall; preservation on 48 scored LIFT documents;
initial 4K LIFT writing-cost measurements; refreshed scored coverage.

Latest source/data: generated/update_20261118_1857/ and
 data/update_20261118_1857/. Rebuild these additions with:
  python paper/add_results_nov18_latest.py
Do not run the earlier builder alone on the active report: it recreates the
previous snapshot. Compile from paper/ with:
  latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex
The deployed filename is parametric_memory_analysis_report.pdf.

Previous PDF and source package: archive/before_update_20261118_1857/.
latest_update_validation.json verifies preservation of every previous page's
text; source checks also verify that removing the new insertions exactly
recovers the previous main.tex. Original figures and earlier inputs are intact.
The new PDF compiled without overfull/underfull boxes; dense tables were
visually inspected. Full frozen summaries accompany the source package.

EARLIER SNAPSHOT DOCUMENTATION (historical):
PARAMETRIC MEMORY: RESULTS BY EVALUATION AXIS
Additive update, November 18, 2026; result summaries frozen at 17:11–17:12 UTC.

Read parametric_memory_analysis_report.pdf. Edit main.tex and the included
files in generated/update_20261118_1712/.

The report now has30 pages. All eight earlier pages' text, tables and figures
remain intact. New dated sections follow their corresponding evaluation axis.
The opening notice explains that earlier pending-status statements refer to
the retained snapshot and are superseded by the added results. EntiGraph remains
a separate panel. No earlier scientific result was removed.

Added results include:
- Complete released BioCite/FictionalQA retention for all three methods;
  matched prompts, generation/MC scoring, and secondary scoring controls.
- BioCite factual edits, unchanged-answer losses/gains, natural sensitivity,
  and available LIFT optimization repeats with actual paired denominators.
- Natural context length, position and document-load curves, plus the available
  evaluation of every stored document's questions.
- Native append/replacement, writing-boundary controls, merger development
  selection status, MuSiQue main/constituent QA and conditional reasoning.
- Complete alternate wording and MuSiQue paired missing-evidence results.
- Natural-document preservation with crossed document/probe intervals.
- Source-writing/storage, native-update and separated read-time components.

Partial results are labelled and pending values are not zeros. Held-out merger
results and several LIFT conditions remain pending. Pointwise intervals are
exploratory, not simultaneous significance guarantees. The GSM8K format
requirement and other scoring/interpretation limitations are stated.

Build from this directory:
  latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex

The source ZIP contains the complete LaTeX inputs, all three referenced vector
figures, frozen result summaries and CSV exports, validation, provenance, and
the report-building scripts. The LaTeX PDF builds without the project code.
Regenerating the numeric additions requires the original project environment:
  PYTHONPATH=src .venvs/d2l/bin/python paper/add_results_nov18.py
The builder uses the saved earlier source indicated in additive_validation.json.
Do not rerun freeze_additive_results.py to silently replace this frozen snapshot.

The prior PDF/source package is preserved under:
  archive/before_additive_update_20261118T171135Z/
Other historical reports are also preserved. additive_validation.json verifies
that removing only the new insertions recovers the exact earlier LaTeX source,
and that all eight earlier PDF pages' extracted text remains in the new PDF.

Full active coverage and jobs remain in ../reports/analysis_plan_coverage.md
and ../reports/robust_evals/pipeline.json. The literature review is in
../reports/methodology_review.txt. This PDF is a reviewed snapshot; live summary
files can contain later completed results.
