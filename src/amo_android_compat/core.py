"""AmoAndroidCompat core: single production classifier used by CLI, analyze, tests."""
import json, re

BCD_VERSION = "8.1.14"
BCD_SHA256 = "d5cfd1af411cd650fa3900c00e44db696b5e429c888f1cde09beb444cb2f57f4"
# MDN BCD 8.1.14 webextensions.manifest, firefox_android.version_added == false, main-UI subset
UNSUPPORTED_UI_KEYS = ["sidebar_action", "devtools_page", "omnibox",
                       "chrome_url_overrides", "chrome_settings_overrides", "side_panel"]
# MDN BCD 8.1.14 webextensions.api, firefox_android.version_added == false, permission namespaces
UNSUPPORTED_PERMISSIONS = ["bookmarks", "contextualIdentities", "history", "identity",
                           "menus", "search", "sessions", "tabGroups", "windows"]
PERMISSION_ALIASES = {"contextMenus": "menus"}
DIAGNOSTIC_KEYS = ["commands", "externally_connectable", "theme", "dark_theme",
                   "theme_experiment", "version_name", "icon_variants", "storage",
                   "message_serialization"]
REMOVED_PERMISSIONS = ["downloads", "topSites"]  # BCD: version_removed on firefox_android
SUPPORTED_SURFACE_KEYS = ["action", "browser_action", "page_action", "content_scripts",
                          "declarative_net_request", "user_scripts", "options_ui", "options_page"]
BACKGROUND_INTERCEPT_PERMS = {"webRequest", "webRequestBlocking", "declarativeNetRequest"}

def _perms(manifest, field):
    v = manifest.get(field) or []
    if not isinstance(v, list):
        return []
    return [p for p in v if isinstance(p, str)]

def classify(manifest):
    """Return dict classification for a parsed manifest object."""
    if not isinstance(manifest, dict):
        return {"class": "parse_error", "headline": False}
    required = _perms(manifest, "permissions")
    optional = _perms(manifest, "optional_permissions")
    norm_required = [PERMISSION_ALIASES.get(p, p) for p in required]
    norm_optional = [PERMISSION_ALIASES.get(p, p) for p in optional]
    ui_hits = [k for k in UNSUPPORTED_UI_KEYS if k in manifest]
    perm_hits = sorted({p for p in norm_required if p in UNSUPPORTED_PERMISSIONS})
    headline = bool(ui_hits or perm_hits)
    surface = [k for k in SUPPORTED_SURFACE_KEYS if k in manifest]
    if "background" in manifest and (set(required) & BACKGROUND_INTERCEPT_PERMS):
        surface.append("background_intercept")
    zero_surface = bool(ui_hits) and not surface
    bss = manifest.get("browser_specific_settings") or {}
    explicit = isinstance(bss, dict) and "gecko_android" in bss
    ga = bss.get("gecko_android") if explicit else None
    return {
        "class": "headline" if headline else "clean",
        "headline": headline,
        "ui_hits": ui_hits,
        "perm_hits": perm_hits,
        "ui_only": bool(ui_hits) and not perm_hits,
        "perm_only": bool(perm_hits) and not ui_hits,
        "both": bool(ui_hits) and bool(perm_hits),
        "zero_surface": zero_surface,
        "supported_surface": surface,
        "explicit_gecko_android": explicit,
        "gecko_android_min": (ga or {}).get("strict_min_version") if isinstance(ga, dict) else None,
        "manifest_version": manifest.get("manifest_version"),
        "diagnostic_keys": [k for k in DIAGNOSTIC_KEYS if k in manifest],
        "commands": "commands" in manifest,
        "optional_unsupported": sorted({p for p in norm_optional if p in UNSUPPORTED_PERMISSIONS}),
        "removed_perm_hits": sorted({p for p in required if p in REMOVED_PERMISSIONS}),
        "required_permissions": required,
    }

def parse_manifest_bytes(raw):
    """Parse manifest bytes; strip // and /* */ comments only if strict parse fails."""
    text = raw.decode("utf-8-sig")
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        stripped = re.sub(r"(?m)(?<!:)//.*$", "", stripped)
        obj = json.loads(stripped)  # may raise
    if not isinstance(obj, dict):
        raise ValueError("manifest root is not an object")
    return obj
