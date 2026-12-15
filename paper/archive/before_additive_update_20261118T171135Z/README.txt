PARAMETRIC MEMORY: RESULTS BY EVALUATION AXIS
Updated November 18, 2026.

Read parametric_memory_analysis_report.pdf. Edit main.tex.
Eight pages: seven evaluation axes and a separate EntiGraph panel.
Each page states what we test, setup, results, and a short comment.

This revision withdraws identifier-based comparisons except one exact-value
memorization diagnostic. It includes completed GA/D2L BioCite edit and
released FictionalQA alternate-wording results, and describes the submitted
natural-data replacements and additional robustness controls. Pending results
are not zeros. Submitted experiments are not completed experiments.

The literature-based critique, implementation distinctions, rejected automatic
document edits and remaining design gaps are in ../reports/methodology_review.txt.
Current coverage is ../reports/analysis_plan_coverage.md.
Frozen follow-up design is ../configs/robust_evals.protocol.json.
Live job and result ledgers are under ../reports/robust_evals/ and
../reports/natural_axes/.

Build from this directory:
  latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex

The source ZIP includes main.tex, its two referenced vector figures, this
README, and the revision provenance. It builds without the project code.
Other historical generated figures/tables in this directory are not used in
the current PDF. Do not regenerate old assets and interpret them as current
replacement results.

Previous reports are preserved in archive/acl_draft_nov16/ and
archive/nov18_before_natural_replacement/. Original raw outputs remain intact.
This report uses a single-column article layout, not the ACL template.
