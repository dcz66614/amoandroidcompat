# P103 AmoAndroidCompat — SPEC FREEZE (2026-12-25, before pilot)

Ideation: Gemini https://gemini.google.com/app/10617260e1cf45c4 (read 2026-12-25).
All ideation magnitudes unverified leads, independently measured here.

## Headline choice (frozen before pilot, one of two)
Chosen headline (option B): among eligible add-ons, share declaring at least one
Android-unsupported **required main-UI manifest key** OR at least one
Android-unsupported **required permission** (excluding `commands` and all
`optional_permissions`). The stricter zero-supported-surface subset is reported
separately and never substituted for the headline after seeing data.

## Truth table (frozen)
MDN browser-compat-data `@mdn/browser-compat-data@8.1.14`
(data.json sha256 d5cfd1af411cd650fa3900c00e44db696b5e429c888f1cde09beb444cb2f57f4,
timestamp 2026-12-17T13:17:50.108Z, fetched 2026-12-25 from jsDelivr).
`firefox_android.version_added == false` entries used:
- Main-UI keys: sidebar_action, devtools_page, omnibox, chrome_url_overrides,
  chrome_settings_overrides, side_panel.
- Permission namespaces: bookmarks, contextualIdentities, history, identity,
  menus, search, sessions, tabGroups, windows. `contextMenus` (Chrome name)
  maps to Firefox `menus`. Host patterns and unknown permissions are not counted.
Diagnostic only (never headline): commands, externally_connectable, theme/
dark_theme/theme_experiment, version_name, icon_variants, storage (manifest key),
message_serialization, downloads/topSites (BCD version_removed on Android),
optional_permissions, min-version contradictions.

## Frame / eligibility
AMO API v5 search `app=android&type=extension&sort=users`, frame = top 10,000
by average_daily_users on 2026-12-25 (total count recorded separately).
Eligible: current_version.compatibility contains `android`, manifest.json
extracted from current .xpi and parses as JSON object. fetch_error / parse_error
separate classes; composition closes to sample n.
Explicit track: `browser_specific_settings.gecko_android` present vs absent.

## Supported surface (for zero-surface subset)
action, browser_action, page_action, content_scripts, declarative_net_request,
user_scripts, options_ui, options_page, or background together with a required
webRequest / webRequestBlocking / declarativeNetRequest permission.
Zero-surface strict subset = headline-positive via a main-UI key AND no
supported surface. (Permission-only positives are not zero-surface.)

## Pilot gate (seed 10301, stratified n=240: ranks 1-100 take 60, 101-1000 60,
1001-5000 60, 5001-10000 60)
GO iff eligible >= 210, fetch+parse error <= 5% of sampled, headline >= 10%
in explicit-gecko_android subset OR >= 10% overall with >= 15 distinct authors
— the frozen headline is option B, so gate applies to option B only.
If gate fails: NO-GO archive, no headline switch.

## Main sample (seed 10302, stratified n=600)
Strata: 1-100 census 100, 101-1000 n=150, 1001-5000 n=150, 5001-10000 n=200.
Report frame-weighted headline with stratified FPC 95% CI, author-cluster
bootstrap CI, domain-estimation leave-largest-author-out, daily-user-weighted
rate, unweighted k/n, tier rates, explicit/implicit tracks, MV2/MV3, year of
current file, Manski bounds over fetch/parse errors, orthogonal sensitivities
(+commands, +optional, +removed-permissions, UI-only, permission-only,
zero-surface subset). True per-case audit 80 across leaf classes, full manifest
read, single annotator LLM-assisted disclosed.

## Boundaries
Declaration-layer only. No JS execution, no claim of crash or unusability.
429 = hard stop. CLI exit 1 headline-positive, 0 clean, 2 fetch/parse error.
