PARAMETRIC MEMORY — REPORT BY DESIDERATUM
Read parametric_memory_desiderata_report.pdf (15 pages).
The seven sections follow PROJECT_PLAN.txt. This is a consolidated companion,
not an additive snapshot history. The previous report and original plan are unchanged.

Build this LaTeX document from paper/:
  latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build_desiderata parametric_memory_desiderata_report.tex
Copy the resulting PDF from build_desiderata/ to the paper/ directory to publish.
Regenerate tables from the included immutable summaries:
  python build_desiderata_report.py
The builder reuses formatting functions from add_results_nov18.py without
executing that older report builder. It needs Python and no model environment.

Result snapshots: November 18, 2026, 18:57 UTC; cost records at 18:58 UTC.
No experiments or jobs were changed for this document. No newer live results
are implied. Smaller legacy panels are transcribed from the companion report;
most numeric tables are generated directly from the frozen JSON summaries.
The source package contains the standalone LaTeX, figures, builder, source
summaries and provenance. See desiderata_report_provenance.json for hashes.
