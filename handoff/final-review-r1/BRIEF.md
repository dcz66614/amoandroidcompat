# P103 AmoAndroidCompat — R1 brief

Topic (Gemini ideation 2026-12-25, https://gemini.google.com/app/10617260e1cf45c4):
AMO add-ons listed compatible with Firefox for Android whose manifest declares
Android-unsupported required main-UI keys or required permissions (MDN BCD
8.1.14 frozen). Headline option B frozen before pilot; zero-surface subset
separate. Pilot gate PASS no relaxation (87/240, explicit 32/87).

Main: stratified n=600 from top-10,000 frame (28,808 total), headline
172/600, frame-weighted 24.0% (FPC CI 20.0–27.9%, cluster 19.7–28.3%),
menus-dominated (138/600; excluding menus-only 9.6%), zero-surface 8/600
(1.5% weighted), explicit 71/217 vs implicit 101/383, audit 80/80 single
annotator LLM-assisted, 12 tests, verify_all ALL PASS, CLI exit 1/0 live.
Paper PDF rendered with reportlab (pdflatex unavailable after VM restart,
disclosed in paper); paper.tex wording matches.

Attachments (10): paper.pdf, paper.tex, RESULTS_SUMMARY.md, summary.json,
SPEC_FREEZE.md, NOVELTY_REVIEW.md, UNIT_TEST_REPORT.md (tests/verify/fetch/
analyze/audit source embedded), analyze.py, core.py, cli.py.

Ask: independent review, do not flatter; packaging => FAIL. End with literal
FINAL_VERDICT: PASS/REVISE/FAIL.
