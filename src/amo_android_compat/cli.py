"""amo-android-compat CLI: slug / AMO URL / local .xpi / manifest.json"""
import argparse, io, json, sys, urllib.request, zipfile
from .core import classify, parse_manifest_bytes

def load_manifest(target):
    if target.endswith(".json"):
        return parse_manifest_bytes(open(target, "rb").read())
    if target.endswith(".xpi"):
        with zipfile.ZipFile(target) as z:
            return parse_manifest_bytes(z.read("manifest.json"))
    slug = target.rstrip("/").split("/")[-1]
    url = f"https://addons.mozilla.org/api/v5/addons/addon/{slug}/"
    req = urllib.request.Request(url, headers={"User-Agent": "amo-android-compat/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    cv = data.get("current_version") or {}
    compat = cv.get("compatibility") or {}
    file_url = (cv.get("file") or {}).get("url")
    if not file_url:
        raise ValueError("no current file for slug")
    req = urllib.request.Request(file_url, headers={"User-Agent": "amo-android-compat/0.1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        manifest = parse_manifest_bytes(z.read("manifest.json"))
    manifest["_amo_compatibility"] = compat
    return manifest

def main(argv=None):
    ap = argparse.ArgumentParser(prog="amo-android-compat")
    ap.add_argument("target", help="AMO slug, AMO URL, local .xpi or manifest.json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--any-unsupported", action="store_true",
                    help="also exit 1 for diagnostic/optional unsupported declarations")
    a = ap.parse_args(argv)
    try:
        manifest = load_manifest(a.target)
        compat = manifest.pop("_amo_compatibility", None)
        result = classify(manifest)
    except Exception as e:
        print(f"fetch_or_parse_error: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    if compat is not None:
        result["amo_android_compatible"] = "android" in compat
    if a.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"{result['class']}: ui={result['ui_hits']} permissions={result['perm_hits']} "
              f"zero_surface={result['zero_surface']} explicit_gecko_android={result['explicit_gecko_android']}")
    if result["headline"]:
        return 1
    if a.any_unsupported and (result["diagnostic_keys"] or result["optional_unsupported"] or result["removed_perm_hits"]):
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
