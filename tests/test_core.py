import sys, os, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from amo_android_compat.core import classify, parse_manifest_bytes
from amo_android_compat.cli import main as cli_main

def test_ui_key_headline():
    r = classify({"manifest_version":2,"sidebar_action":{},"browser_action":{}})
    assert r["headline"] and r["ui_hits"]==["sidebar_action"] and not r["zero_surface"]

def test_zero_surface():
    r = classify({"manifest_version":2,"devtools_page":"d.html"})
    assert r["headline"] and r["zero_surface"]

def test_background_intercept_not_zero():
    r = classify({"manifest_version":2,"omnibox":{"keyword":"x"},"background":{"scripts":["b.js"]},
                  "permissions":["webRequest","webRequestBlocking"]})
    assert r["headline"] and not r["zero_surface"]

def test_permission_headline():
    r = classify({"manifest_version":3,"action":{},"permissions":["bookmarks","tabs"]})
    assert r["headline"] and r["perm_hits"]==["bookmarks"] and r["perm_only"]

def test_contextmenus_alias():
    r = classify({"permissions":["contextMenus"]})
    assert r["perm_hits"]==["menus"]

def test_optional_and_commands_not_headline():
    r = classify({"manifest_version":2,"browser_action":{},"commands":{},
                  "optional_permissions":["history"]})
    assert not r["headline"] and r["commands"] and r["optional_unsupported"]==["history"]

def test_host_patterns_ignored():
    r = classify({"permissions":["<all_urls>","https://*/*","storage"]})
    assert not r["headline"]

def test_explicit_track():
    r = classify({"browser_specific_settings":{"gecko_android":{"strict_min_version":"120.0"}}})
    assert r["explicit_gecko_android"] and r["gecko_android_min"]=="120.0"

def test_removed_perm_diagnostic():
    r = classify({"permissions":["downloads"]})
    assert not r["headline"] and r["removed_perm_hits"]==["downloads"]

def test_parse_comments_and_root():
    assert parse_manifest_bytes(b'{"a":1} // hi\n')=={"a":1}
    try:
        parse_manifest_bytes(b'[1,2]'); assert False
    except ValueError: pass

def test_cli_local_manifest_exit_codes():
    with tempfile.TemporaryDirectory() as d:
        p=os.path.join(d,"manifest.json")
        json.dump({"sidebar_action":{}},open(p,"w")); assert cli_main([p])==1
        json.dump({"browser_action":{}},open(p,"w")); assert cli_main([p])==0
        open(p,"w").write("{bad"); assert cli_main([p])==2

def test_analyze_weighted_census_no_variance():
    import analyze
    rows=[]
    for s,n in enumerate([100,150,150,200]):
        for i in range(n):
            rows.append({"stratum":s,"h": i%2==0})
    w=analyze.weighted(rows, lambda r: r["h"])
    assert 0<w["rate"]<1 and w["ci95"][0]<=w["rate"]<=w["ci95"][1]
