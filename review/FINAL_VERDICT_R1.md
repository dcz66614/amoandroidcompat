# P103 AmoAndroidCompat — Final verdict R1

FINAL_VERDICT: FAIL

Gemini final review (Neon High), 2026-12-25.
Conversation: https://gemini.google.com/app/436750cd02070fe7

Controller-recorded summary of the blocking findings (full reviewer text
is in the conversation above and is not reproduced here):

- The claimed 80/80 manual audit is programmatic self-confirmation, not
  an independent audit: all 80 notes follow one f-string template dumping
  manifest fields and core.classify()'s own output, ending "agrees with
  frozen definition". Edge cases inside the audited set went unremarked
  (e.g. nativeMessaging/downloads declared yet stamped clean; a
  zero-supported-surface case classified perm_only and excluded from
  zero_surface; options_ui-only treated as supported surface).
- Incomplete MDN BCD permission truth table: UNSUPPORTED_PERMISSIONS
  (9 items) was drawn from webextensions.api rather than
  webextensions.manifest.permissions, silently omitting firefox_android
  = false permissions including nativeMessaging, tabHide, captivePortal,
  find, pkcs11, menus.overrideContext and theme — neither disclosed nor
  sensitized (downloads/topSites diagnostic-only was pre-frozen and
  sensitized, +removed_perms 24.0% -> 28.6%).
- All subgroup claims are unweighted and confounded by the design:
  explicit vs implicit, MV2 vs MV3 and 2025+ vs pre-2025 are reported as
  raw proportions despite 25:1 stratum weight ratios and a steep
  rank gradient (46.0% in ranks 1-100 to 18.0% in ranks 5001-10000);
  domain-estimated weighted() exists in analyze.py but was never applied
  to these splits.
- Packaging discrepancies: BRIEF.md lists paper.tex among the 10
  attachments and claims it is the source of record matching the
  reportlab PDF, but paper.tex was not attached (BRIEF.md took the 10th
  slot); the audit script claimed embedded in UNIT_TEST_REPORT.md is
  absent; Figure 1 x-axis labels collide.
- Secondary defects: cluster_bootstrap resamples author clusters pooled
  across strata ignoring stratification/FPC/census stratum and clusters
  only on authors[0]; summary.json sensitivity keys ui_only_rate /
  perm_only_rate actually compute any-UI / any-permission and contradict
  main.ui_only / main.perm_only in the same file; fetch_one records
  HTTP 429 as fetch_error instead of hard-stopping and Range HTTP errors
  bypass the full-download fallback; frame pagination never deduplicates
  slugs; CLI AMO URL parsing breaks on trailing segments/query strings
  and never prints amo_android_compatible; BACKGROUND_INTERCEPT_PERMS
  omits declarativeNetRequestWithHostAccess and proxy; test/verify
  coverage does not assert census zero-variance or check CIs/subgroups
  against summary.json.
- What held up: the stratified headline arithmetic (24.0%, 172/600,
  FPC se) recomputes exactly, decomposition/framing honesty
  (menus-dominated, zero_surface 1.5%, no runtime-breakage claim) and
  Range extraction (34.1 MB vs 732.2 MB) were credited.

Honest FAIL archive. Not pushed to GitHub; public release requires
Sam's approval.
