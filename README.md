# AmoAndroidCompat (P103)

> **⚠️ HONEST FAIL ARCHIVE — Gemini final review: FINAL_VERDICT: FAIL (2026-12-25).**
> This project did not pass final review and is archived as-is for the record.
> Findings below are not endorsed as a validated result. See `review/FINAL_VERDICT_R1.md`.

Audit of AMO add-ons listed as compatible with Firefox for Android whose
`manifest.json` declares Android-unsupported required main-UI keys or required
permissions, against frozen MDN browser-compat-data 8.1.14.

Headline: **24.0% frame-weighted** (172/600 eligible, top-10,000 AMO Android
frame, 2026-12-25), dominated by the `menus` permission (138/600); excluding
menus-only cases the rate is 9.6%, and the zero-supported-surface subset is
8/600 (1.5% weighted). Declaration-layer only: no claim of crashes or
unusability. See RESULTS_SUMMARY.md and paper/paper.pdf.

## CLI
```
PYTHONPATH=src python3 -m amo_android_compat.cli <amo-slug|url|file.xpi|manifest.json> [--json] [--any-unsupported]
```
Exit 1 = headline-positive, 0 = clean, 2 = fetch/parse error.

## Reproduce
```
python3 scripts/fetch.py          # AMO frame top 10000
python3 scripts/sample_fetch.py   # pilot+main manifests via HTTP Range
python3 scripts/analyze.py        # results/summary.json (single source)
python3 -m pytest tests -q
python3 scripts/verify_all.py
```
MIT licence. Single annotator (LLM-assisted) audit; targeted novelty search.
