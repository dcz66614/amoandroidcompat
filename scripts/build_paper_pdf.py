"""Build paper.pdf with reportlab (pdflatex unavailable after VM restart; disclosed).
Content mirrors paper/paper.tex."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib import colors
import html

ss = getSampleStyleSheet()
body = ParagraphStyle("body", parent=ss["BodyText"], alignment=TA_JUSTIFY, fontSize=10, leading=14)
h = ParagraphStyle("h", parent=ss["Heading2"], fontSize=12)
title = ParagraphStyle("t", parent=ss["Title"], fontSize=15, leading=19)
def P(t, style=body): return Paragraph(t, style)
story = [P("AmoAndroidCompat: Android-Unsupported Declarations in AMO Add-ons Listed for Firefox for Android", title),
         P("P103 AmoAndroidCompat — 2026-12-25", ss["Normal"]), Spacer(1, 8)]
story.append(P("<b>Abstract.</b> Firefox for Android add-ons are distributed through AMO, where compatibility "
"warnings from the submission linter do not block listing. We froze, before any pilot, a headline definition "
"(option B): an eligible add-on declares at least one Android-unsupported required main-UI manifest key or "
"required permission (excluding commands and optional permissions), judged against MDN browser-compat-data "
"8.1.14. In a stratified sample of the AMO Android top-10,000 frame (172/600 eligible), the frame-weighted "
"headline is <b>24.0%</b> (95% CI 20.0–27.9%, stratified FPC; author-cluster bootstrap 19.7–28.3%). The "
"headline is dominated by the menus permission (138/600); excluding menus-only cases it falls to 9.6%, and "
"only 8/600 add-ons (1.5% weighted) declare an unsupported UI key with no supported surface at all. This is "
"a declaration-layer contradiction measurement: we do not execute add-on code and do not claim crashes or unusability."))
story.append(P("1. Introduction", h))
story.append(P("AMO lists 28,808 extensions for Android (API v5 search, read 2026-12-25). Developers may declare "
"Android support explicitly via browser_specific_settings.gecko_android or be listed through AMO compatibility "
"metadata. Mozilla's addons-linter already warns about Android-unsupported manifest fields and permissions, but "
"warnings do not block signing or listing [1]. The open empirical question is the size and composition of the "
"resulting live stock. Prior AMO API measurement covers data-collection permission adoption [2], not Android "
"support contradictions. Our contribution is a pre-registered stratified measurement with explicit/implicit "
"tracks, a zero-supported-surface subset, and a single-command pre-check CLI; we claim no algorithmic novelty "
"over the linter."))
story.append(P("2. Method", h))
story.append(P("Truth table: MDN browser-compat-data @mdn/browser-compat-data@8.1.14 [3], sha256 d5cfd1af…f57f4, "
"fetched 2026-12-25. Unsupported main-UI keys (firefox_android.version_added=false): sidebar_action, "
"devtools_page, omnibox, chrome_url_overrides, chrome_settings_overrides, side_panel. Unsupported required "
"permissions: bookmarks, contextualIdentities, history, identity, menus (including Chrome name contextMenus), "
"search, sessions, tabGroups, windows. Diagnostic only: commands, optional permissions, theme keys, and "
"downloads/topSites (BCD version_removed on Android). Frame: AMO API v5 app=android, type=extension, "
"sort=users, top 10,000 by average daily users [4]. Pilot (seed 10301, stratified n=240) passed its frozen "
"gate without relaxation: 240 eligible, 0 fetch/parse errors, headline 87/240, explicit subset 32/87 = 36.8%. "
"Main sample (seed 10302, n=600): ranks 1–100 census, 101–1000 n=150, 1001–5000 n=150, 5001–10000 n=200. "
"Manifests were extracted from current .xpi files by HTTP Range for all 600 records: 34.1 MB transferred "
"versus 732.2 MB of packages (4.7%). One production classifier (core.py) is shared by CLI, analysis, and "
"tests; analysis recomputes classifications from stored manifests. We report stratified FPC CIs, author-cluster "
"bootstrap, domain-estimation leave-largest-author-out, daily-user weighting, Manski bounds, and orthogonal "
"sensitivities. Audit: 80 cases across all leaf classes, full manifest read, single annotator LLM-assisted. "
"This PDF was rendered with reportlab because pdflatex was unavailable on the VM after a restart; "
"paper.tex is the source of record and the wording matches."))
story.append(P("3. Results", h))
story.append(P("Headline 172/600 = 28.7% unweighted, <b>24.0%</b> frame-weighted (20.0–27.9%). Fetch/parse "
"errors were 0/600, so Manski bounds collapse to the headline; that reflects this sample, not a general "
"robustness claim. Tiers decline with rank: 46/100, 46/150, 44/150, 36/200. Explicit gecko_android add-ons "
"are more often headline-positive (71/217 = 32.7%) than implicit ones (101/383 = 26.4%, unweighted), and MV2 "
"(116/363 = 32.0%) more than MV3 (56/237 = 23.6%). Current files from 2025+ (101/359 = 28.1%) resemble "
"pre-2025 files (71/241 = 29.5%), so the stock is not purely stale."))
story.append(P("Decomposition matters more than the headline. Of 172 positives, 131 are permission-only, 17 "
"UI-key-only, and 24 both. menus alone appears in 138/600; excluding menus-only cases, the weighted rate is "
"9.6% (6.8–12.3%). UI keys: sidebar_action 25, omnibox 6, chrome_url_overrides 6, chrome_settings_overrides "
"6, devtools_page 4. Other permissions are small (identity 11, contextualIdentities 11, history 10). The "
"zero-supported-surface subset is 8/600, 1.5% weighted (0.4–2.6%). Daily-user-weighted exposure is 71.7% "
"(design-weighted), because the most-used add-ons commonly require menus; this is declaration exposure, not "
"user breakage. Leave-largest-author-out (baris-derin, 6 positives) gives 23.2%. Sensitivities (weighted): "
"+commands 29.2%, +optional 24.3%, +removed permissions 28.6%, UI-key rate 6.4%, permission rate 20.7%. "
"Audit agreed 80/80."))
story.append(Image("figures/fig1.png", width=16*cm, height=6.4*cm))
story.append(P("Figure 1. Left: headline rate by rank stratum with k/n. Right: frame-weighted decomposition. "
"The menus permission dominates the headline."))
t = Table([["Stratum","Frame N","Sample n","Headline k/n"],
           ["1–100","100","100","46/100"],["101–1000","900","150","46/150"],
           ["1001–5000","4000","150","44/150"],["5001–10000","5000","200","36/200"]])
t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.4,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.lightgrey)]))
story.append(Spacer(1,6)); story.append(t)
story.append(P("Table 1. Stratified design and unweighted tier rates."))
story.append(P("4. Discussion and limitations", h))
story.append(P("The honest reading is narrow: roughly a quarter of the top-10,000 Android-listed catalogue "
"declares something MDN says Firefox for Android does not support, but most of that is one auxiliary "
"permission, menus, in add-ons that retain supported surfaces and at most degrade partially. The strong "
"contradiction — no supported surface at all — is about 1.5%. Explicit Android declarations do not protect "
"against the contradiction; if anything they correlate with larger, older, feature-rich add-ons. Limitations: "
"declaration layer only, no runtime or JS analysis; BCD may lag or simplify partial support; frame is "
"top-10,000 by daily users on one day, not all 28,808; single annotator LLM-assisted audit; targeted novelty "
"search; contextMenus is treated as Firefox menus; host patterns and unknown permissions are ignored. The CLI "
"(amo-android-compat, exit 1/0/2) lets developers pre-check a slug, .xpi, or manifest before listing [5]."))
story.append(P("References", h))
for ref in [
 "[1] Mozilla, addons-linter rules. https://mozilla.github.io/addons-linter/ (read 2026-12-25).",
 "[2] Extenify, Firefox data collection permissions, 2026-12-08. https://extenify.app/blog/firefox-data-collection-permissions (read 2026-12-25).",
 "[3] MDN, browser-compat-data 8.1.14. https://github.com/mdn/browser-compat-data (read 2026-12-25).",
 "[4] Mozilla, AMO API v5 add-on search. https://addons.mozilla.org/api/v5/addons/search/ (read 2026-12-25).",
 "[5] Mozilla Extension Workshop, Developing extensions for Firefox for Android. https://extensionworkshop.com/documentation/develop/developing-extensions-for-firefox-for-android/ (read 2026-12-25).",
]:
    story.append(P(html.escape(ref)))
SimpleDocTemplate("paper/paper.pdf", pagesize=A4, leftMargin=2.2*cm, rightMargin=2.2*cm,
                  topMargin=2*cm, bottomMargin=2*cm).build(story)
print("paper.pdf built")
