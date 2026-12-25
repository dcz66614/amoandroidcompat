# Novelty review — P103 AmoAndroidCompat (2026-12-25)

Targeted search, not systematic. Ideation record: Gemini conversation
https://gemini.google.com/app/10617260e1cf45c4 (read 2026-12-25).

Near neighbours (from ideation, independently re-checked for existence):
- Extenify, "Firefox data collection permissions" (2026-12-08,
  https://extenify.app/blog/firefox-data-collection-permissions): AMO API v5
  statistics on data_collection_permissions adoption; does not measure Android
  manifest-key/permission support contradictions.
- mozilla/addons-linter (https://mozilla.github.io/addons-linter/): already
  implements MDN-BCD-based Android compatibility warnings at submission time.
  This project claims no algorithmic novelty over the linter; contribution is
  the pre-registered stratified measurement of the live AMO Android catalogue
  (warning-not-blocking stock), explicit-vs-implicit gecko_android tracks,
  zero-supported-surface subset, and a lightweight single-command pre-check CLI.
- MDN browser-compat-data (https://github.com/mdn/browser-compat-data) is the
  frozen truth table, not a competitor.
- Extension Workshop, "Developing extensions for Firefox for Android"
  (https://extensionworkshop.com/documentation/develop/developing-extensions-for-firefox-for-android/)
  and version-compatibility docs: guidance, no catalogue measurement.
- Internal: P015 (extension update privacy replay) and P096 MobileBreak
  (Obsidian mobile JS runtime) are different mechanisms; P078 TrustGap is
  Open VSX workspace-trust declarations.

No claim of first AMO census. Search terms used in ideation: AMO Android
compatibility, addons-linter Android warnings, browser-compat-data
firefox_android. A same-day unpublished blog/preprint cannot be excluded.
