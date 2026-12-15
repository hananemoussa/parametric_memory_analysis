UNDERSTANDING MEMORY THROUGH PARAMETER UPDATES
ACL-style working report, November 16, 2026

Read parametric_memory_analysis_report.pdf. Edit main.tex.
The report has evaluation setup, results, discussion, limitations, references,
and methodological appendices. Seven vector figures use serif typography,
light grids, and blue/teal/pink accents inspired by the supplied EliteReplay
writing sample. This is a working analysis draft, not a submission-ready paper
or a claim that every original plan deliverable is finished.

Build the PDF from this directory:
  latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex
The official ACL template is vendored (acl.sty and acl_natbib.bst):
  https://github.com/acl-org/acl-style-files
  revision d5adc823ff0f80f98c80405ca0ab66c68e684409
The upstream README is included as ACL_TEMPLATE_README.txt; original file notices are preserved.

Rebuild scientific assets from the original project root:
  PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 .venvs/d2l/bin/python paper/build_assets.py
This requires the project's sealed result files and Python environment.
The source ZIP builds the paper without those raw files, using supplied assets.
Frozen numeric figure data, full aggregate, composition CSV, diagnostics,
coverage, implementation registry, and official code revisions are in data/.
Generated TeX tables are in generated/. Figure PDFs and PNGs are in figures/.
asset_provenance.json records score/prediction input and output hashes.
report_validation.json records snapshot/coverage/numerical/hash checks.
report_provenance.json records the final source and PDF hashes.

Results snapshot: 2026-11-17T04:20:54.272521+00:00
Equivalent local date: November 16, America/New_York.
All 47 registered method/axis cells are processed, including retained native
teacher failures. Panel A and EntiGraph Panel B are analyzed separately.
No unresolved infrastructure failures were found in the coverage snapshot.
The pending November 17 summary refresh is not another scientific evaluation.

Principal interpretation limits:
- LIFT is locally trained using the official recipe with a Mistral/template port.
- Teacher coverage and output validity constrain exact-retention conclusions.
- Some integration/context controls have insufficient headroom.
- Writing-phase timings exclude teacher generation and other preparation costs;
  end-to-end quality/cost and break-even analyses remain unfinished.
- Fixed checkpoints and small family strata limit generalization.

Remaining plan analysis: complete matched end-to-end cost/capacity accounting,
full diagnostic/error-example coverage, and prediction-change summaries.
See ../reports/plan_deliverable_audit.json for the maintained project audit.
