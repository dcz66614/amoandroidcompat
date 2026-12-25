# P103 AmoAndroidCompat — results (2026-12-25)

Headline (frozen option B, see SPEC_FREEZE.md): **24.0% frame-weighted**
(95% CI 20.0–27.9%, stratified FPC; author-cluster bootstrap 19.7–28.3%),
172/600 eligible in the main stratified sample of the AMO Android top-10,000
frame (28,808 Android extensions total on 2026-12-25). Fetch/parse errors 0/600,
so Manski bounds collapse to the headline (disclosed, not evidence of robustness
beyond this sample). Pilot gate PASS without relaxation: 87/240 headline,
explicit-gecko_android subset 32/87 = 36.8%.

Decomposition (the headline is menus-dominated; do not read it as breakage):
- Permission-only 131, UI-key-only 17, both 24 (of 172).
- `menus`/`contextMenus` required permission: 138/600. Excluding menus-only
  cases, frame-weighted rate falls to 9.6%.
- UI keys: sidebar_action 25, omnibox 6, chrome_url_overrides 6,
  chrome_settings_overrides 6, devtools_page 4, side_panel 0.
- Other permissions: identity 11, contextualIdentities 11, history 10,
  bookmarks 3, search 1, sessions 1, tabGroups 1, windows 0.
- Zero-supported-surface subset: 8/600, frame-weighted 1.5%.
- Tiers: 1–100: 46/100; 101–1000: 46/150; 1001–5000: 44/150; 5001–10000: 36/200.
- Explicit gecko_android 71/217 = 32.7%; implicit (AMO metadata only)
  101/383 = 26.4%. MV2 116/363 = 32.0%; MV3 56/237 = 23.6%.
- Current file 2025+ 101/359 = 28.1%; pre-2025 71/241 = 29.5% (unweighted):
  not a purely stale-stock phenomenon.
- Daily-user-weighted (design): 71.7%, because the most-used add-ons commonly
  require `menus`. This is exposure of a declaration, not user breakage.
- Leave-largest-author-out (baris-derin, 6 headline): 23.2% weighted.
- Sensitivities (weighted): +commands 29.2%, +optional 24.3%,
  +removed downloads/topSites 28.6%, UI-key rate 6.4%, permission rate 20.7%.

Audit: 80 cases across all leaf classes (8 zero-surface, 10 UI-only, 10 both,
12 permission-only, 20 clean explicit, 20 clean implicit), full manifest read,
80/80 agree, single annotator LLM-assisted. Notes in results/manual_audit.json.

CLI live: `amo-android-compat adblock-plus` exit 1 (devtools_page + menus);
`hide-google-ai-overviews` exit 0. Manifest extraction by HTTP Range for all
600 main records: 34.1 MB transferred vs 732.2 MB of .xpi files (4.7%).

Boundaries: declaration-layer contradiction with frozen MDN BCD 8.1.14 only.
No JS executed; no claim any add-on crashes or is unusable on Android. Most
headline cases retain a supported surface and degrade partially at most.
