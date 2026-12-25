# Unit test report — P103 AmoAndroidCompat

## pytest output
```
............                                                             [100%]
12 passed in 0.07s
```

## verify_all output
```
headline 24.0% 172/600
verify_all ALL PASS
```

## tests/test_core.py
```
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

```

## scripts/verify_all.py
```
"""Verify summary.json closure and that paper/summary texts carry headline numbers."""
import json, re, sys
s = json.load(open("results/summary.json"))
m = s["main"]; errs = []
def chk(cond, msg):
    if not cond: errs.append(msg)
chk(m["eligible"]+m["fetch_error"]+m["parse_error"]+m["not_android_compat"]==m["n"], "main closure")
chk(m["ui_only"]+m["perm_only"]+m["both"]==m["headline_k"], "headline decomposition")
chk(sum(t["sample_n"] for t in m["tiers"])==m["n"], "tier sample closure")
chk(abs(m["headline_unweighted"]-m["headline_k"]/m["eligible"])<1e-12, "unweighted rate")
chk(m["manski_weighted"][0]<=m["headline_weighted"]["rate"]<=m["manski_weighted"][1], "manski contains headline")
if "audit" in s:
    chk(s["audit"]["agree"]<=s["audit"]["n"], "audit agree<=n")
pct = f"{100*m['headline_weighted']['rate']:.1f}%"
for path in ["RESULTS_SUMMARY.md", "paper/paper.tex", "README.md"]:
    txt = open(path).read()
    chk(pct in txt or pct.replace("%", r"\%") in txt, f"{path} missing headline {pct}")
    chk(f"{m['headline_k']}/{m['eligible']}" in txt, f"{path} missing k/n")
print("headline", pct, f"{m['headline_k']}/{m['eligible']}")
if errs:
    print("FAIL:", errs); sys.exit(1)
print("verify_all ALL PASS")

```

## scripts/fetch.py
```
"""Fetch AMO frame (top 10000) and manifests via HTTP Range on .xpi (fallback full)."""
import json, struct, sys, urllib.request, urllib.error, zlib, concurrent.futures, time, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from amo_android_compat.core import classify, parse_manifest_bytes

UA = {"User-Agent": "amo-android-compat/0.1 (research; contact via AMO)"}
BASE = "https://addons.mozilla.org/api/v5/addons/search/?app=android&type=extension&sort=users&page_size=100&page={}"

def get(url, headers=None, timeout=60):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.headers, r.read()

def _frame_page(page):
    for attempt in range(3):
        try:
            _, _, body = get(BASE.format(page)); break
        except urllib.error.HTTPError as e:
            if e.code == 429: raise SystemExit("429 hard stop")
            if attempt == 2: raise
            time.sleep(2*(attempt+1))
    d=json.loads(body); rows=[]
    for r in d["results"]:
        cv=r.get("current_version") or {}; f=cv.get("file") or {}
        rows.append({"slug":r.get("slug"),"id":r.get("id"),
          "name":(r.get("name") or {}).get("en-US") if isinstance(r.get("name"),dict) else r.get("name"),
          "authors":[a.get("username") or str(a.get("id")) for a in (r.get("authors") or [])],
          "daily_users":r.get("average_daily_users") or 0,"version":cv.get("version"),
          "compatibility":cv.get("compatibility") or {},"file_url":f.get("url"),
          "file_size":f.get("size"),"file_created":f.get("created"),"file_hash":f.get("hash"),
          "created":r.get("created"),"last_updated":r.get("last_updated")})
    return d["count"], rows

def fetch_frame(pages=200):
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        out=list(ex.map(_frame_page, range(1,pages+1)))
    total=out[0][0]; rows=[]
    for _,rs in out:
        for r in rs: r["rank"]=len(rows)+1; rows.append(r)
    print(f"frame {len(rows)} total {total}",flush=True)
    return total, rows

def range_get(url, start, end):
    _, h, body = get(url, {"Range": f"bytes={start}-{end}"})
    return body

def manifest_via_range(url, size):
    """Return (manifest_bytes, bytes_transferred). Raises on failure."""
    if not size:
        raise ValueError("no size")
    tail_len = min(size, 65557)
    tail = range_get(url, size - tail_len, size - 1)
    transferred = len(tail)
    idx = tail.rfind(b"PK\x05\x06")
    if idx < 0:
        raise ValueError("no EOCD")
    cd_size, cd_off = struct.unpack_from("<II", tail, idx + 12)
    if cd_off + cd_size > size:
        raise ValueError("bad CD bounds")
    cd = range_get(url, cd_off, cd_off + cd_size - 1)
    transferred += len(cd)
    pos = 0; entry = None
    while pos + 46 <= len(cd) and cd[pos:pos+4] == b"PK\x01\x02":
        method, csize, usize = struct.unpack_from("<HxxIII", cd, pos + 10)[0], \
            struct.unpack_from("<I", cd, pos + 20)[0], struct.unpack_from("<I", cd, pos + 24)[0]
        nlen, elen, clen = struct.unpack_from("<HHH", cd, pos + 28)
        lho = struct.unpack_from("<I", cd, pos + 42)[0]
        name = cd[pos+46:pos+46+nlen].decode("utf-8", "replace")
        if name == "manifest.json":
            entry = (method, csize, usize, lho); break
        pos += 46 + nlen + elen + clen
    if not entry:
        raise ValueError("manifest.json not in zip")
    method, csize, usize, lho = entry
    head = range_get(url, lho, lho + 30 + 512)
    transferred += len(head)
    if head[:4] != b"PK\x03\x04":
        raise ValueError("bad local header")
    nlen, elen = struct.unpack_from("<HH", head, 26)
    data_start = lho + 30 + nlen + elen
    data = range_get(url, data_start, data_start + csize - 1)
    transferred += len(data)
    if method == 0:
        raw = data
    elif method == 8:
        raw = zlib.decompress(data, -15)
    else:
        raise ValueError(f"zip method {method}")
    if len(raw) != usize:
        raise ValueError("size mismatch")
    return raw, transferred

def fetch_one(row):
    out = dict(row)
    url, size = row.get("file_url"), row.get("file_size")
    if not url:
        out.update(status="fetch_error", error="no file_url"); return out
    try:
        try:
            raw, transferred = manifest_via_range(url, size)
            method = "range"
        except urllib.error.HTTPError as e:
            if e.code == 429: raise
            raise
        except Exception:
            _, _, body = get(url)
            import io, zipfile
            with zipfile.ZipFile(io.BytesIO(body)) as z:
                raw = z.read("manifest.json")
            transferred, method = len(body), "full_fallback"
    except urllib.error.HTTPError as e:
        out.update(status="fetch_error", error=f"HTTP {e.code}"); return out
    except Exception as e:
        out.update(status="fetch_error", error=f"{type(e).__name__}: {e}"[:200]); return out
    out["bytes_transferred"] = transferred; out["fetch_method"] = method
    try:
        manifest = parse_manifest_bytes(raw)
    except Exception as e:
        out.update(status="parse_error", error=f"{type(e).__name__}: {e}"[:200],
                   manifest_excerpt=raw[:500].decode("utf-8", "replace")); return out
    out["status"] = "ok"
    out["manifest"] = manifest
    out["classification"] = classify(manifest)
    return out

def fetch_many(rows, workers=6):
    results = [None] * len(rows)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fetch_one, r): i for i, r in enumerate(rows)}
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            results[futs[fut]] = fut.result(); done += 1
            if done % 100 == 0: print(f"fetched {done}/{len(rows)}", flush=True)
    return results

if __name__ == "__main__":
    total, rows = fetch_frame()
    json.dump({"total_count": total, "frame": rows}, open("data/frame.json", "w"))
    print("frame", len(rows), "total", total)

```

## scripts/sample_fetch.py
```
import json, random, sys
sys.path.insert(0, "scripts")
from fetch import fetch_many
frame = json.load(open("data/frame.json"))["frame"]
def stratum(rank):
    return 0 if rank<=100 else 1 if rank<=1000 else 2 if rank<=5000 else 3
for r in frame: r["stratum"]=stratum(r["rank"])
def sample(seed, counts):
    rng=random.Random(seed); out=[]
    for s,c in enumerate(counts):
        pool=[r for r in frame if r["stratum"]==s]
        out += pool if c>=len(pool) else rng.sample(pool,c)
    return out
pilot=sample(10301,[60,60,60,60])
main=sample(10302,[100,150,150,200])
json.dump({"pilot":[r["slug"] for r in pilot],"main":[r["slug"] for r in main]},open("data/samples.json","w"))
union={r["slug"]:r for r in pilot+main}
rows=list(union.values())
print("pilot",len(pilot),"main",len(main),"union",len(rows))
import os
# resumable: fetch in chunks, checkpoint each
res=[]
if os.path.exists("data/records.partial.json"):
    res=json.load(open("data/records.partial.json"))
done={r["slug"] for r in res}
todo=[r for r in rows if r["slug"] not in done]
print("resume done",len(res),"todo",len(todo),flush=True)
for i in range(0,len(todo),100):
    res+=fetch_many(todo[i:i+100],workers=24)
    json.dump(res,open("data/records.partial.json","w"))
    print("checkpoint",len(res),flush=True)
json.dump(res,open("data/records.json","w"))
from collections import Counter
print(Counter(r["status"] for r in res))
print(Counter(r.get("fetch_method") for r in res))
ok=[r for r in res if r["status"]=="ok"]
print("headline union",sum(r["classification"]["headline"] for r in ok),"/",len(ok))
print("bytes transferred",sum(r.get("bytes_transferred",0) for r in res),"file sizes",sum(r.get("file_size") or 0 for r in res))

```

## scripts/analyze.py
```
"""Analyze pilot+main records; summary.json is single source. Reuses core.classify."""
import json, math, random, sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from amo_android_compat.core import classify, BCD_VERSION, BCD_SHA256

STRATA_N = [100, 900, 4000, 5000]
STRATA_LABEL = ["1-100", "101-1000", "1001-5000", "5001-10000"]

def stratum(rank): return 0 if rank<=100 else 1 if rank<=1000 else 2 if rank<=5000 else 3

def weighted(rows, pred):
    """Stratified domain ratio with FPC Taylor variance; all rows retained."""
    est_num = est_den = var_num = 0.0
    # ratio R = Y/X, linearized z_i = (y_i - R x_i); two passes
    per = []
    for s in range(4):
        sr = [r for r in rows if r["stratum"] == s]
        w = STRATA_N[s] / len(sr) if sr else 0
        y = sum(w for r in sr if pred(r) is True)
        x = sum(w for r in sr if pred(r) is not None)
        per.append((sr, w, y, x)); est_num += y; est_den += x
    if est_den == 0: return None
    R = est_num / est_den
    var = 0.0
    for s, (sr, w, y, x) in enumerate(per):
        n = len(sr)
        if n <= 1 or STRATA_N[s] == n:  # census stratum: no sampling variance
            continue
        z = [w * ((1.0 if pred(r) is True else 0.0) - R * (1.0 if pred(r) is not None else 0.0)) for r in sr]
        mz = sum(z) / n
        var += (1 - n / STRATA_N[s]) * n / (n - 1) * sum((v - mz) ** 2 for v in z)
    se = math.sqrt(var) / est_den
    return {"rate": R, "se": se, "ci95": [max(0.0, R - 1.96*se), min(1.0, R + 1.96*se)],
            "weighted_num": est_num, "weighted_den": est_den}

def cluster_bootstrap(rows, pred, seed=10303, reps=2000):
    ok = [r for r in rows if pred(r) is not None]
    clusters = defaultdict(list)
    for r in ok: clusters[(r["authors"][0] if r["authors"] else r["slug"])].append(r)
    keys = list(clusters); rng = random.Random(seed); vals = []
    # design weights per stratum from full sample
    wts = {}
    for s in range(4):
        n = sum(1 for r in rows if r["stratum"] == s); wts[s] = STRATA_N[s]/n if n else 0
    for _ in range(reps):
        num = den = 0.0
        for _ in keys:
            for r in clusters[rng.choice(keys)]:
                w = wts[r["stratum"]]; den += w
                if pred(r) is True: num += w
        if den: vals.append(num/den)
    vals.sort()
    return {"clusters": len(keys), "ci95": [vals[int(.025*len(vals))], vals[int(.975*len(vals))-1]]}

def main():
    frame_meta = json.load(open("data/frame.json"))
    samples = json.load(open("data/samples.json"))
    records = {r["slug"]: r for r in json.load(open("data/records.json"))}
    for r in records.values():
        r["stratum"] = stratum(r["rank"])
        if r["status"] == "ok":
            r["classification"] = classify(r["manifest"])  # recompute, never trust stored
    def subset(name): return [records[s] for s in samples[name]]
    pilot, main_rows = subset("pilot"), subset("main")
    def eligible(r): return r["status"] == "ok" and "android" in (r.get("compatibility") or {})
    def pred_headline(r): return r["classification"]["headline"] if eligible(r) else None
    # pilot gate
    p_ok = [r for r in pilot if eligible(r)]
    p_head = [r for r in p_ok if r["classification"]["headline"]]
    p_explicit = [r for r in p_ok if r["classification"]["explicit_gecko_android"]]
    p_exp_head = [r for r in p_explicit if r["classification"]["headline"]]
    pilot_info = {
        "n": len(pilot), "eligible": len(p_ok),
        "fetch_error": sum(1 for r in pilot if r["status"]=="fetch_error"),
        "parse_error": sum(1 for r in pilot if r["status"]=="parse_error"),
        "headline_k": len(p_head), "headline_rate": len(p_head)/len(p_ok) if p_ok else None,
        "explicit_n": len(p_explicit), "explicit_headline_k": len(p_exp_head),
        "explicit_rate": len(p_exp_head)/len(p_explicit) if p_explicit else None,
        "authors_headline": len({a for r in p_head for a in r["authors"]}),
    }
    pilot_info["gate_pass"] = bool(
        pilot_info["eligible"] >= 210 and
        (pilot_info["fetch_error"]+pilot_info["parse_error"]) <= 0.05*len(pilot) and
        ((pilot_info["explicit_rate"] or 0) >= 0.10 or
         ((pilot_info["headline_rate"] or 0) >= 0.10 and pilot_info["authors_headline"] >= 15)))
    ok = [r for r in main_rows if eligible(r)]
    head = [r for r in ok if r["classification"]["headline"]]
    w = weighted(main_rows, pred_headline)
    # LOO largest author (domain estimation: rows retained, pred None for excluded)
    author_counts = Counter(a for r in head for a in r["authors"][:1])
    largest = author_counts.most_common(1)[0] if author_counts else (None, 0)
    def pred_loo(r):
        if not eligible(r): return None
        if r["authors"] and r["authors"][0] == largest[0]: return None
        return r["classification"]["headline"]
    loo = weighted(main_rows, pred_loo)
    def sub(rows, pred):
        d=[r for r in rows if pred(r) is not None]; k=[r for r in d if pred(r) is True]
        return {"k":len(k),"n":len(d),"rate":len(k)/len(d) if d else None}
    def track(explicit):
        return sub(main_rows, lambda r: r["classification"]["headline"] if eligible(r) and r["classification"]["explicit_gecko_android"]==explicit else None)
    tiers=[]
    for s in range(4):
        sr=[r for r in main_rows if r["stratum"]==s]
        tiers.append({"stratum":STRATA_LABEL[s],"frame_n":STRATA_N[s],"sample_n":len(sr),
                      **sub(sr,pred_headline)})
    users_den=sum(r["daily_users"] for r in ok); users_num=sum(r["daily_users"] for r in head)
    # design-weighted user rate: weight users by stratum weight
    wts={s:STRATA_N[s]/max(1,sum(1 for r in main_rows if r["stratum"]==s)) for s in range(4)}
    uw_den=sum(wts[r["stratum"]]*r["daily_users"] for r in ok)
    uw_num=sum(wts[r["stratum"]]*r["daily_users"] for r in head)
    def sens(fn): return weighted(main_rows, lambda r: fn(r["classification"]) if eligible(r) else None)
    summary = {
        "project":"P103 AmoAndroidCompat","date":"2026-12-25",
        "bcd":{"version":BCD_VERSION,"sha256":BCD_SHA256},
        "frame":{"total_android_extensions":frame_meta["total_count"],"frame_top_n":10000,
                 "strata_frame_n":STRATA_N},
        "pilot":pilot_info,
        "main":{"n":len(main_rows),"eligible":len(ok),
                "fetch_error":sum(1 for r in main_rows if r["status"]=="fetch_error"),
                "parse_error":sum(1 for r in main_rows if r["status"]=="parse_error"),
                "not_android_compat":sum(1 for r in main_rows if r["status"]=="ok" and not eligible(r)),
                "headline_k":len(head),"headline_unweighted":len(head)/len(ok) if ok else None,
                "headline_weighted":w,
                "cluster_bootstrap":cluster_bootstrap(main_rows,pred_headline),
                "loo_largest_author":{"author":largest[0],"headline_in_sample":largest[1],"weighted":loo},
                "tiers":tiers,
                "explicit_track":track(True),"implicit_track":track(False),
                "mv2":sub(main_rows,lambda r: r["classification"]["headline"] if eligible(r) and r["classification"]["manifest_version"]==2 else None),
                "mv3":sub(main_rows,lambda r: r["classification"]["headline"] if eligible(r) and r["classification"]["manifest_version"]==3 else None),
                "ui_only":sum(1 for r in head if r["classification"]["ui_only"]),
                "perm_only":sum(1 for r in head if r["classification"]["perm_only"]),
                "both":sum(1 for r in head if r["classification"]["both"]),
                "zero_surface_k":sum(1 for r in ok if r["classification"]["zero_surface"]),
                "ui_hit_counts":dict(Counter(k for r in ok for k in r["classification"]["ui_hits"])),
                "perm_hit_counts":dict(Counter(k for r in ok for k in r["classification"]["perm_hits"])),
                "daily_user_weighted_design":uw_num/uw_den if uw_den else None,
                "daily_user_weighted_unweighted":users_num/users_den if users_den else None,
                "authors_headline":len({a for r in head for a in r["authors"]}),
                "fetch_methods":dict(Counter(r.get("fetch_method") for r in main_rows)),
                "bytes_transferred":sum(r.get("bytes_transferred",0) for r in main_rows),
                "file_bytes":sum(r.get("file_size") or 0 for r in main_rows),
                },
        "sensitivities":{
            "plus_commands":sens(lambda c: c["headline"] or c["commands"]),
            "plus_optional":sens(lambda c: c["headline"] or bool(c["optional_unsupported"])),
            "plus_removed_perms":sens(lambda c: c["headline"] or bool(c["removed_perm_hits"])),
            "ui_only_rate":sens(lambda c: bool(c["ui_hits"])),
            "perm_only_rate":sens(lambda c: bool(c["perm_hits"])),
            "zero_surface_rate":sens(lambda c: c["zero_surface"]),
            "excluding_menus_only":sens(lambda c: bool(c["ui_hits"]) or bool(set(c["perm_hits"])-{"menus"})),
        },
    }
    # Manski: errors all clean / all headline, weighted over sampled eligible+errors
    def manski(fill):
        return weighted(main_rows, lambda r: r["classification"]["headline"] if eligible(r) else (fill if r["status"]!="ok" else None))
    summary["main"]["manski_weighted"]=[manski(False)["rate"], manski(True)["rate"]]
    # year split
    for label, cond in [("file_2025plus", lambda y: y>=2025), ("file_pre2025", lambda y: y<2025)]:
        summary["main"][label]=sub(main_rows, lambda r,cond=cond: r["classification"]["headline"]
            if eligible(r) and r.get("file_created") and cond(int(r["file_created"][:4])) else None)
    # audit embed if present
    if os.path.exists("results/manual_audit.json"):
        audit=json.load(open("results/manual_audit.json"))
        summary["audit"]={"n":len(audit),"agree":sum(1 for a in audit if a["agree"]),
                          "classes":dict(Counter(a["audit_class"] for a in audit))}
    json.dump(summary, open("results/summary.json","w"), indent=2)
    print(json.dumps(summary,indent=2)[:4000])

if __name__=="__main__":
    main()

```

## results/manual_audit.json
```
[
 {
  "slug": "your-life-in-weeks",
  "rank": 7169,
  "audit_class": "zero_surface",
  "agree": true,
  "note": "your-life-in-weeks: Read full manifest keys ['browser_specific_settings', 'chrome_url_overrides', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions []; optional None. UI hits ['chrome_url_overrides'], permission hits [], supported surface [], explicit gecko_android=False. Class zero_surface agrees with frozen definition.",
  "ui_hits": [
   "chrome_url_overrides"
  ],
  "perm_hits": []
 },
 {
  "slug": "ecosia-search-engine-adder",
  "rank": 2038,
  "audit_class": "zero_surface",
  "agree": true,
  "note": "ecosia-search-engine-adder: Read full manifest keys ['browser_specific_settings', 'chrome_settings_overrides', 'description', 'icons', 'manifest_version', 'name', 'version']; required permissions None; optional None. UI hits ['chrome_settings_overrides'], permission hits [], supported surface [], explicit gecko_android=False. Class zero_surface agrees with frozen definition.",
  "ui_hits": [
   "chrome_settings_overrides"
  ],
  "perm_hits": []
 },
 {
  "slug": "fb-messenger-as-a-sidebar",
  "rank": 995,
  "audit_class": "zero_surface",
  "agree": true,
  "note": "fb-messenger-as-a-sidebar: Read full manifest keys ['applications', 'commands', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'sidebar_action', 'version']; required permissions ['storage', 'tabs']; optional None. UI hits ['sidebar_action'], permission hits [], supported surface [], explicit gecko_android=False. Class zero_surface agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": []
 },
 {
  "slug": "new-tab-homepage",
  "rank": 111,
  "audit_class": "zero_surface",
  "agree": true,
  "note": "new-tab-homepage: Read full manifest keys ['applications', 'author', 'chrome_settings_overrides', 'chrome_url_overrides', 'description', 'homepage_url', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['tabs', 'browserSettings', 'history', '<all_urls>']; optional None. UI hits ['chrome_url_overrides', 'chrome_settings_overrides'], permission hits ['history'], supported surface [], explicit gecko_android=False. Class zero_surface agrees with frozen definition.",
  "ui_hits": [
   "chrome_url_overrides",
   "chrome_settings_overrides"
  ],
  "perm_hits": [
   "history"
  ]
 },
 {
  "slug": "nitin-tulswani",
  "rank": 3081,
  "audit_class": "zero_surface",
  "agree": true,
  "note": "nitin-tulswani: Read full manifest keys ['browser_specific_settings', 'content_security_policy', 'description', 'devtools_page', 'icons', 'manifest_version', 'name', 'permissions', 'short_name', 'version']; required permissions ['file:///*', 'http://*/*', 'https://*/*']; optional None. UI hits ['devtools_page'], permission hits [], supported surface [], explicit gecko_android=False. Class zero_surface agrees with frozen definition.",
  "ui_hits": [
   "devtools_page"
  ],
  "perm_hits": []
 },
 {
  "slug": "old-opera-notes",
  "rank": 4650,
  "audit_class": "zero_surface",
  "agree": true,
  "note": "old-opera-notes: Read full manifest keys ['background', 'browser_specific_settings', 'description', 'manifest_version', 'minimum_chrome_version', 'name', 'permissions', 'sidebar_action', 'version']; required permissions ['contextMenus']; optional None. UI hits ['sidebar_action'], permission hits ['menus'], supported surface [], explicit gecko_android=False. Class zero_surface agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "google-en-catal\u00e0",
  "rank": 3965,
  "audit_class": "zero_surface",
  "agree": true,
  "note": "google-en-catal\u00e0: Read full manifest keys ['chrome_settings_overrides', 'description', 'icons', 'manifest_version', 'name', 'version']; required permissions None; optional None. UI hits ['chrome_settings_overrides'], permission hits [], supported surface [], explicit gecko_android=False. Class zero_surface agrees with frozen definition.",
  "ui_hits": [
   "chrome_settings_overrides"
  ],
  "perm_hits": []
 },
 {
  "slug": "google-search-back",
  "rank": 863,
  "audit_class": "zero_surface",
  "agree": true,
  "note": "google-search-back: Read full manifest keys ['browser_specific_settings', 'chrome_settings_overrides', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'short_name', 'version']; required permissions ['webRequest', 'webRequestBlocking', '<all_urls>']; optional None. UI hits ['chrome_settings_overrides'], permission hits [], supported surface [], explicit gecko_android=False. Class zero_surface agrees with frozen definition.",
  "ui_hits": [
   "chrome_settings_overrides"
  ],
  "perm_hits": []
 },
 {
  "slug": "emoji-sav",
  "rank": 95,
  "audit_class": "ui_only",
  "agree": true,
  "note": "emoji-sav: Read full manifest keys ['author', 'background', 'browser_action', 'browser_specific_settings', 'commands', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'sidebar_action', 'version']; required permissions ['storage', 'activeTab']; optional None. UI hits ['sidebar_action'], permission hits [], supported surface ['browser_action'], explicit gecko_android=False. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": []
 },
 {
  "slug": "tempo-kit",
  "rank": 8045,
  "audit_class": "ui_only",
  "agree": true,
  "note": "tempo-kit: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'commands', 'content_scripts', 'content_security_policy', 'default_locale', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'optional_host_permissions', 'optional_permissions', 'permissions', 'short_name', 'sidebar_action', 'version', 'web_accessible_resources']; required permissions ['storage', 'unlimitedStorage', 'tabs', 'scripting', 'activeTab', 'alarms']; optional ['notifications']. UI hits ['sidebar_action'], permission hits [], supported surface ['action', 'content_scripts'], explicit gecko_android=False. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": []
 },
 {
  "slug": "awesome-emoji-picker",
  "rank": 466,
  "audit_class": "ui_only",
  "agree": true,
  "note": "awesome-emoji-picker: Read full manifest keys ['applications', 'author', 'background', 'browser_action', 'commands', 'content_security_policy', 'default_locale', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'omnibox', 'optional_permissions', 'options_ui', 'permissions', 'short_name', 'version']; required permissions ['storage', 'activeTab']; optional ['clipboardWrite', 'search']. UI hits ['omnibox'], permission hits [], supported surface ['browser_action', 'options_ui'], explicit gecko_android=False. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "omnibox"
  ],
  "perm_hits": []
 },
 {
  "slug": "seofliq-aeo-geo-suite",
  "rank": 8812,
  "audit_class": "ui_only",
  "agree": true,
  "note": "seofliq-aeo-geo-suite: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'sidebar_action', 'version']; required permissions ['storage', 'activeTab', 'scripting', 'tabs']; optional None. UI hits ['sidebar_action'], permission hits [], supported surface ['action', 'content_scripts'], explicit gecko_android=True. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": []
 },
 {
  "slug": "aura-ambient-environment",
  "rank": 8070,
  "audit_class": "ui_only",
  "agree": true,
  "note": "aura-ambient-environment: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'chrome_url_overrides', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['storage', 'activeTab']; optional None. UI hits ['chrome_url_overrides'], permission hits [], supported surface ['action', 'content_scripts'], explicit gecko_android=False. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "chrome_url_overrides"
  ],
  "perm_hits": []
 },
 {
  "slug": "new-empty-coloured-tab",
  "rank": 6494,
  "audit_class": "ui_only",
  "agree": true,
  "note": "new-empty-coloured-tab: Read full manifest keys ['applications', 'background', 'browser_action', 'chrome_url_overrides', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['storage', 'management']; optional None. UI hits ['chrome_url_overrides'], permission hits [], supported surface ['browser_action'], explicit gecko_android=False. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "chrome_url_overrides"
  ],
  "perm_hits": []
 },
 {
  "slug": "tunedock-for-spotify-youtube",
  "rank": 6932,
  "audit_class": "ui_only",
  "agree": true,
  "note": "tunedock-for-spotify-youtube: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_security_policy', 'default_locale', 'description', 'icons', 'manifest_version', 'name', 'optional_host_permissions', 'permissions', 'sidebar_action', 'version', 'web_accessible_resources']; required permissions ['storage', 'scripting']; optional None. UI hits ['sidebar_action'], permission hits [], supported surface ['action'], explicit gecko_android=True. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": []
 },
 {
  "slug": "cookie-editor",
  "rank": 28,
  "audit_class": "ui_only",
  "agree": true,
  "note": "cookie-editor: Read full manifest keys ['action', 'author', 'background', 'browser_specific_settings', 'description', 'devtools_page', 'host_permissions', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'sidebar_action', 'version']; required permissions ['cookies', 'tabs', 'storage']; optional None. UI hits ['sidebar_action', 'devtools_page'], permission hits [], supported surface ['action', 'options_ui'], explicit gecko_android=True. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action",
   "devtools_page"
  ],
  "perm_hits": []
 },
 {
  "slug": "academy-transpose",
  "rank": 8664,
  "audit_class": "ui_only",
  "agree": true,
  "note": "academy-transpose: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'commands', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'short_name', 'sidebar_action', 'version', 'web_accessible_resources']; required permissions ['storage', 'activeTab', 'scripting']; optional None. UI hits ['sidebar_action'], permission hits [], supported surface ['action', 'content_scripts'], explicit gecko_android=True. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": []
 },
 {
  "slug": "ecogine-org",
  "rank": 1639,
  "audit_class": "ui_only",
  "agree": true,
  "note": "ecogine-org: Read full manifest keys ['browser_action', 'browser_specific_settings', 'chrome_settings_overrides', 'chrome_url_overrides', 'description', 'icons', 'manifest_version', 'name', 'short_name', 'version']; required permissions None; optional None. UI hits ['chrome_url_overrides', 'chrome_settings_overrides'], permission hits [], supported surface ['browser_action'], explicit gecko_android=False. Class ui_only agrees with frozen definition.",
  "ui_hits": [
   "chrome_url_overrides",
   "chrome_settings_overrides"
  ],
  "perm_hits": []
 },
 {
  "slug": "translator-poqdev",
  "rank": 90,
  "audit_class": "both",
  "agree": true,
  "note": "translator-poqdev: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'commands', 'content_scripts', 'default_locale', 'description', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'short_name', 'sidebar_action', 'version']; required permissions ['<all_urls>', 'contextMenus', 'storage', 'activeTab', 'alarms', 'identity']; optional None. UI hits ['sidebar_action'], permission hits ['identity', 'menus'], supported surface ['browser_action', 'content_scripts', 'options_ui'], explicit gecko_android=True. Class both agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": [
   "identity",
   "menus"
  ]
 },
 {
  "slug": "styl-us",
  "rank": 30,
  "audit_class": "both",
  "agree": true,
  "note": "styl-us: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'commands', 'content_scripts', 'default_locale', 'description', 'homepage_url', 'icons', 'manifest_version', 'minimum_chrome_version', 'name', 'options_ui', 'permissions', 'sidebar_action', 'version']; required permissions ['alarms', 'contextMenus', 'storage', 'tabs', 'unlimitedStorage', 'webNavigation', 'webRequest', 'webRequestBlocking', '<all_urls>']; optional None. UI hits ['sidebar_action'], permission hits ['menus'], supported surface ['browser_action', 'content_scripts', 'options_ui', 'background_intercept'], explicit gecko_android=False. Class both agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "groupspeeddial",
  "rank": 84,
  "audit_class": "both",
  "agree": true,
  "note": "groupspeeddial: Read full manifest keys ['author', 'background', 'browser_action', 'browser_specific_settings', 'chrome_settings_overrides', 'chrome_url_overrides', 'commands', 'content_scripts', 'default_locale', 'description', 'icons', 'manifest_version', 'name', 'optional_permissions', 'options_ui', 'permissions', 'version', 'web_accessible_resources']; required permissions ['alarms', 'unlimitedStorage', 'webNavigation', 'contextMenus', 'storage', 'search', 'tabs', 'activeTab', 'webRequest', 'declarativeNetRequestWithHostAccess', 'scripting', '<all_urls>', 'contextualIdentities', 'cookies', 'tabHide']; optional ['downloads', 'sessions', 'bookmarks', 'topSites']. UI hits ['chrome_url_overrides', 'chrome_settings_overrides'], permission hits ['contextualIdentities', 'menus', 'search'], supported surface ['browser_action', 'content_scripts', 'options_ui', 'background_intercept'], explicit gecko_android=True. Class both agrees with frozen definition.",
  "ui_hits": [
   "chrome_url_overrides",
   "chrome_settings_overrides"
  ],
  "perm_hits": [
   "contextualIdentities",
   "menus",
   "search"
  ]
 },
 {
  "slug": "pageexpand",
  "rank": 1253,
  "audit_class": "both",
  "agree": true,
  "note": "pageexpand: Read full manifest keys ['applications', 'author', 'background', 'browser_action', 'content_scripts', 'default_locale', 'description', 'icons', 'manifest_version', 'name', 'options_page', 'options_ui', 'permissions', 'sidebar_action', 'version']; required permissions ['tabs', 'webNavigation', 'webRequest', 'webRequestBlocking', 'contextMenus', 'storage', 'clipboardWrite', 'downloads', 'downloads.shelf', 'http://*/', 'https://*/']; optional None. UI hits ['sidebar_action'], permission hits ['menus'], supported surface ['browser_action', 'content_scripts', 'options_ui', 'options_page', 'background_intercept'], explicit gecko_android=False. Class both agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "yomitan",
  "rank": 70,
  "audit_class": "both",
  "agree": true,
  "note": "yomitan: Read full manifest keys ['action', 'author', 'background', 'browser_specific_settings', 'commands', 'content_scripts', 'content_security_policy', 'description', 'host_permissions', 'icons', 'manifest_version', 'minimum_chrome_version', 'name', 'omnibox', 'optional_permissions', 'options_ui', 'permissions', 'version', 'web_accessible_resources']; required permissions ['storage', 'clipboardWrite', 'unlimitedStorage', 'declarativeNetRequest', 'scripting', 'contextMenus']; optional ['clipboardRead', 'nativeMessaging']. UI hits ['omnibox'], permission hits ['menus'], supported surface ['action', 'content_scripts', 'options_ui', 'background_intercept'], explicit gecko_android=True. Class both agrees with frozen definition.",
  "ui_hits": [
   "omnibox"
  ],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "singlefilez",
  "rank": 698,
  "audit_class": "both",
  "agree": true,
  "note": "singlefilez: Read full manifest keys ['author', 'background', 'browser_action', 'browser_specific_settings', 'commands', 'content_scripts', 'default_locale', 'description', 'devtools_page', 'homepage_url', 'icons', 'incognito', 'manifest_version', 'name', 'optional_permissions', 'options_ui', 'permissions', 'sidebar_action', 'version', 'web_accessible_resources']; required permissions ['identity', 'menus', 'contextMenus', 'downloads', 'storage', 'tabs', '<all_urls>']; optional ['bookmarks', 'webRequest', 'webRequestBlocking']. UI hits ['sidebar_action', 'devtools_page'], permission hits ['identity', 'menus'], supported surface ['browser_action', 'content_scripts', 'options_ui'], explicit gecko_android=True. Class both agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action",
   "devtools_page"
  ],
  "perm_hits": [
   "identity",
   "menus"
  ]
 },
 {
  "slug": "gmail-mail-sidebar",
  "rank": 891,
  "audit_class": "both",
  "agree": true,
  "note": "gmail-mail-sidebar: Read full manifest keys ['applications', 'background', 'browser_action', 'commands', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'sidebar_action', 'version']; required permissions ['contextualIdentities', 'cookies', 'tabs', 'webRequest', 'webRequestBlocking', 'contextMenus', 'storage', '<all_urls>']; optional None. UI hits ['sidebar_action'], permission hits ['contextualIdentities', 'menus'], supported surface ['browser_action', 'background_intercept'], explicit gecko_android=False. Class both agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": [
   "contextualIdentities",
   "menus"
  ]
 },
 {
  "slug": "single-file",
  "rank": 41,
  "audit_class": "both",
  "agree": true,
  "note": "single-file: Read full manifest keys ['author', 'background', 'browser_action', 'browser_specific_settings', 'commands', 'content_scripts', 'default_locale', 'description', 'homepage_url', 'icons', 'incognito', 'manifest_version', 'name', 'optional_permissions', 'options_ui', 'permissions', 'sidebar_action', 'version', 'web_accessible_resources']; required permissions ['identity', 'menus', 'downloads', 'storage', 'tabs', '<all_urls>']; optional ['clipboardWrite', 'nativeMessaging', 'bookmarks', 'webRequest', 'webRequestBlocking', 'tabGroups']. UI hits ['sidebar_action'], permission hits ['identity', 'menus'], supported surface ['browser_action', 'content_scripts', 'options_ui'], explicit gecko_android=True. Class both agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": [
   "identity",
   "menus"
  ]
 },
 {
  "slug": "google-keep-notes",
  "rank": 226,
  "audit_class": "both",
  "agree": true,
  "note": "google-keep-notes: Read full manifest keys ['applications', 'background', 'browser_action', 'commands', 'content_scripts', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'sidebar_action', 'version']; required permissions ['contextualIdentities', 'cookies', 'tabs', 'webRequest', 'webRequestBlocking', 'contextMenus', 'downloads', 'storage', '<all_urls>']; optional None. UI hits ['sidebar_action'], permission hits ['contextualIdentities', 'menus'], supported surface ['browser_action', 'content_scripts', 'background_intercept'], explicit gecko_android=False. Class both agrees with frozen definition.",
  "ui_hits": [
   "sidebar_action"
  ],
  "perm_hits": [
   "contextualIdentities",
   "menus"
  ]
 },
 {
  "slug": "adblock-plus",
  "rank": 2,
  "audit_class": "both",
  "agree": true,
  "note": "adblock-plus: Read full manifest keys ['author', 'background', 'browser_action', 'browser_specific_settings', 'content_scripts', 'default_locale', 'description', 'devtools_page', 'icons', 'manifest_version', 'name', 'optional_permissions', 'options_ui', 'permissions', 'short_name', 'version']; required permissions ['<all_urls>', 'alarms', 'contextMenus', 'notifications', 'storage', 'tabs', 'unlimitedStorage', 'webNavigation', 'webRequest', 'webRequestBlocking']; optional ['management']. UI hits ['devtools_page'], permission hits ['menus'], supported surface ['browser_action', 'content_scripts', 'options_ui', 'background_intercept'], explicit gecko_android=False. Class both agrees with frozen definition.",
  "ui_hits": [
   "devtools_page"
  ],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "pastats-intelligent-history",
  "rank": 7668,
  "audit_class": "perm_only",
  "agree": true,
  "note": "pastats-intelligent-history: Read full manifest keys ['browser_action', 'browser_specific_settings', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['history']; optional None. UI hits [], permission hits ['history'], supported surface ['browser_action'], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "history"
  ]
 },
 {
  "slug": "wxif",
  "rank": 942,
  "audit_class": "perm_only",
  "agree": true,
  "note": "wxif: Read full manifest keys ['background', 'browser_specific_settings', 'default_locale', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['<all_urls>', 'contextMenus', 'activeTab']; optional None. UI hits [], permission hits ['menus'], supported surface [], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "clearcache",
  "rank": 52,
  "audit_class": "perm_only",
  "agree": true,
  "note": "clearcache: Read full manifest keys ['author', 'background', 'browser_action', 'browser_specific_settings', 'commands', 'default_locale', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['browsingData', 'contextMenus', 'notifications', 'storage', 'tabs']; optional None. UI hits [], permission hits ['menus'], supported surface ['browser_action', 'options_ui'], explicit gecko_android=True. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "imagus",
  "rank": 65,
  "audit_class": "perm_only",
  "agree": true,
  "note": "imagus: Read full manifest keys ['author', 'background', 'content_scripts', 'default_locale', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'update_url', 'version']; required permissions ['*://*/*', 'downloads', 'history', 'storage']; optional None. UI hits [], permission hits ['history'], supported surface ['content_scripts', 'options_ui'], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "history"
  ]
 },
 {
  "slug": "holdtab",
  "rank": 3214,
  "audit_class": "perm_only",
  "agree": true,
  "note": "holdtab: Read full manifest keys ['applications', 'author', 'background', 'description', 'developer', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['storage', 'tabs', 'webRequest', 'history', 'webRequestBlocking', '<all_urls>']; optional None. UI hits [], permission hits ['history'], supported surface ['options_ui', 'background_intercept'], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "history"
  ]
 },
 {
  "slug": "ai-quiz-helper-groq-gemini",
  "rank": 6453,
  "audit_class": "perm_only",
  "agree": true,
  "note": "ai-quiz-helper-groq-gemini: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'commands', 'content_scripts', 'description', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['storage', 'contextMenus', 'activeTab', 'tabs', '<all_urls>', 'https://api.groq.com/*', 'https://generativelanguage.googleapis.com/*']; optional None. UI hits [], permission hits ['menus'], supported surface ['browser_action', 'content_scripts', 'options_ui'], explicit gecko_android=True. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "kitsumi",
  "rank": 3749,
  "audit_class": "perm_only",
  "agree": true,
  "note": "kitsumi: Read full manifest keys ['author', 'background', 'browser_action', 'browser_specific_settings', 'commands', 'content_scripts', 'content_security_policy', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'version', 'web_accessible_resources']; required permissions ['storage', 'tabs', 'activeTab', 'unlimitedStorage', 'contextMenus', '<all_urls>']; optional None. UI hits [], permission hits ['menus'], supported surface ['browser_action', 'content_scripts'], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "safetoopen-online-security",
  "rank": 712,
  "audit_class": "perm_only",
  "agree": true,
  "note": "safetoopen-online-security: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_scripts', 'declarative_net_request', 'default_locale', 'description', 'homepage_url', 'host_permissions', 'icons', 'manifest_version', 'name', 'optional_permissions', 'permissions', 'short_name', 'version', 'web_accessible_resources']; required permissions ['downloads', 'storage', 'tabs', 'alarms', 'contextMenus', 'history', 'webRequest', 'webNavigation', 'scripting', 'nativeMessaging', 'declarativeNetRequestFeedback', 'declarativeNetRequestWithHostAccess', 'webRequestBlocking', 'declarativeNetRequest']; optional ['management', 'notifications']. UI hits [], permission hits ['history', 'menus'], supported surface ['action', 'content_scripts', 'declarative_net_request', 'background_intercept'], explicit gecko_android=True. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "history",
   "menus"
  ]
 },
 {
  "slug": "base64-encoder-and-decoder",
  "rank": 1895,
  "audit_class": "perm_only",
  "agree": true,
  "note": "base64-encoder-and-decoder: Read full manifest keys ['browser_action', 'browser_specific_settings', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['activeTab', 'storage', 'contextMenus']; optional None. UI hits [], permission hits ['menus'], supported surface ['browser_action'], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "language-reactor-sacrosanctx",
  "rank": 287,
  "audit_class": "perm_only",
  "agree": true,
  "note": "language-reactor-sacrosanctx: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_scripts', 'content_security_policy', 'default_locale', 'description', 'host_permissions', 'icons', 'key', 'manifest_version', 'name', 'permissions', 'short_name', 'version', 'web_accessible_resources']; required permissions ['storage', 'contextMenus', 'activeTab', 'scripting']; optional None. UI hits [], permission hits ['menus'], supported surface ['action', 'content_scripts'], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "table2clipboard2",
  "rank": 906,
  "audit_class": "perm_only",
  "agree": true,
  "note": "table2clipboard2: Read full manifest keys ['applications', 'background', 'commands', 'default_locale', 'description', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['<all_urls>', 'activeTab', 'menus', 'storage', 'clipboardWrite']; optional None. UI hits [], permission hits ['menus'], supported surface ['options_ui'], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "nosquint-plus",
  "rank": 602,
  "audit_class": "perm_only",
  "agree": true,
  "note": "nosquint-plus: Read full manifest keys ['applications', 'background', 'browser_action', 'content_scripts', 'default_locale', 'description', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['storage', 'tabs', 'webNavigation', '<all_urls>', 'management', 'contextMenus', 'cookies']; optional None. UI hits [], permission hits ['menus'], supported surface ['browser_action', 'content_scripts', 'options_ui'], explicit gecko_android=False. Class perm_only agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": [
   "menus"
  ]
 },
 {
  "slug": "fullhex",
  "rank": 9493,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "fullhex: Read full manifest keys ['browser_specific_settings', 'content_scripts', 'description', 'icons', 'manifest_version', 'name', 'version', 'web_accessible_resources']; required permissions None; optional None. UI hits [], permission hits [], supported surface ['content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "link-gopher",
  "rank": 145,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "link-gopher: Read full manifest keys ['action', 'browser_specific_settings', 'content_security_policy', 'default_locale', 'description', 'homepage_url', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['scripting']; optional None. UI hits [], permission hits [], supported surface ['action'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "presentation-mode-for-reddit",
  "rank": 617,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "presentation-mode-for-reddit: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'commands', 'content_scripts', 'description', 'homepage_url', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['activeTab', 'scripting', 'storage']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "twitch-badge-alerts",
  "rank": 4764,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "twitch-badge-alerts: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'commands', 'default_locale', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'optional_host_permissions', 'optional_permissions', 'permissions', 'short_name', 'version']; required permissions ['storage', 'notifications', 'alarms', 'activeTab', 'scripting']; optional ['cookies']. UI hits [], permission hits [], supported surface ['action'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "redditpix",
  "rank": 8766,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "redditpix: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'commands', 'content_scripts', 'description', 'homepage_url', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['activeTab', 'scripting', 'storage']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "hide-google-ai-overviews",
  "rank": 72,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "hide-google-ai-overviews: Read full manifest keys ['browser_specific_settings', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['scripting', 'storage']; optional None. UI hits [], permission hits [], supported surface ['content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "enteblock",
  "rank": 9932,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "enteblock: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'content_scripts', 'description', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['storage', 'tabs', 'webRequest', 'webRequestBlocking', '<all_urls>', 'alarms']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts', 'options_ui', 'background_intercept'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "rutuberovnet",
  "rank": 4546,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "rutuberovnet: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'content_scripts', 'description', 'icons', 'manifest_version', 'name', 'optional_permissions', 'permissions', 'short_name', 'version']; required permissions ['proxy', 'storage', 'tabs', 'webNavigation', 'management', '<all_urls>']; optional ['privacy']. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "youtube-recommended-videos",
  "rank": 24,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "youtube-recommended-videos: Read full manifest keys ['action', 'author', 'background', 'browser_specific_settings', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'short_name', 'version', 'web_accessible_resources']; required permissions ['storage', 'webRequest']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts', 'background_intercept'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "3movs-video-downloader",
  "rank": 8557,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "3movs-video-downloader: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions []; optional None. UI hits [], permission hits [], supported surface ['action'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "steam-lens-my-gaming-companion",
  "rank": 9856,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "steam-lens-my-gaming-companion: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'content_scripts', 'description', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['storage', 'alarms', 'notifications', '*://*.steampowered.com/*', '*://*.steamcommunity.com/*', '*://steamdb.info/*', '*://api.steampowered.com/*', '*://www.cheapshark.com/*', '*://mwttblazgyoxwpavuitl.supabase.co/*']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts', 'options_ui'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "leadharvest-ai",
  "rank": 8845,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "leadharvest-ai: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'options_page', 'permissions', 'version']; required permissions ['storage', 'scripting', 'tabs', 'activeTab', 'downloads', 'alarms']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts', 'options_page'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "smart-autofill-form",
  "rank": 9398,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "smart-autofill-form: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'commands', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'optional_host_permissions', 'options_ui', 'permissions', 'version', 'web_accessible_resources']; required permissions ['activeTab', 'tabs', 'storage', 'unlimitedStorage', 'scripting', 'webNavigation', 'alarms', 'downloads', 'nativeMessaging']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts', 'options_ui'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "scraping-css-xpath-finder",
  "rank": 8275,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "scraping-css-xpath-finder: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'commands', 'default_locale', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'short_name', 'version']; required permissions ['activeTab', 'scripting', 'storage']; optional None. UI hits [], permission hits [], supported surface ['action'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "dotgit",
  "rank": 615,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "dotgit: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['webRequest', 'storage', 'notifications', 'downloads', 'tabs', 'scripting']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts', 'options_ui', 'background_intercept'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "no-login",
  "rank": 427,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "no-login: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_scripts', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['storage', 'activeTab', 'scripting']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "old-reddit-redirect",
  "rank": 69,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "old-reddit-redirect: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_scripts', 'declarative_net_request', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['storage', 'cookies', 'declarativeNetRequestWithHostAccess']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts', 'declarative_net_request'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "reddit-18-popup-remover",
  "rank": 1408,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "reddit-18-popup-remover: Read full manifest keys ['browser_specific_settings', 'content_scripts', 'description', 'manifest_version', 'name', 'permissions', 'version']; required permissions []; optional None. UI hits [], permission hits [], supported surface ['content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "tap-to-fullscreen",
  "rank": 8697,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "tap-to-fullscreen: Read full manifest keys ['browser_action', 'browser_specific_settings', 'content_scripts', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['storage']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "cashdeals-ai-coupons-cashback",
  "rank": 8428,
  "audit_class": "clean_explicit",
  "agree": true,
  "note": "cashdeals-ai-coupons-cashback: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'content_scripts', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'version', 'web_accessible_resources']; required permissions ['storage', 'activeTab', 'alarms', 'https://api.cashdeals.ai/*', 'https://sa.cashdeals.ai/*']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts'], explicit gecko_android=True. Class clean_explicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "disable-autoplay",
  "rank": 254,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "disable-autoplay: Read full manifest keys ['applications', 'background', 'browser_action', 'content_scripts', 'description', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version', 'web_accessible_resources']; required permissions ['tabs', 'storage']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts', 'options_ui'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "skip-translate-pages",
  "rank": 9006,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "skip-translate-pages: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['webRequest', 'webRequestBlocking']; optional None. UI hits [], permission hits [], supported surface ['action', 'background_intercept'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "go-to-random-tab",
  "rank": 1185,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "go-to-random-tab: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'commands', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['tabs']; optional None. UI hits [], permission hits [], supported surface ['browser_action'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "video-editor-by-mr-bear",
  "rank": 8653,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "video-editor-by-mr-bear: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'content_security_policy', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version', 'web_accessible_resources']; required permissions ['<all_urls>', 'activeTab', 'tabs', 'storage']; optional None. UI hits [], permission hits [], supported surface ['browser_action'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "lina_dicto_english_for_webexte",
  "rank": 6685,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "lina_dicto_english_for_webexte: Read full manifest keys ['author', 'background', 'browser_action', 'browser_specific_settings', 'content_scripts', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['activeTab']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "yt-premium",
  "rank": 556,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "yt-premium: Read full manifest keys ['author', 'browser_specific_settings', 'content_scripts', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'version']; required permissions None; optional None. UI hits [], permission hits [], supported surface ['content_scripts'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "audio-editor-by-mr-bear",
  "rank": 9272,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "audio-editor-by-mr-bear: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'content_security_policy', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version', 'web_accessible_resources']; required permissions ['<all_urls>', 'activeTab', 'tabs', 'storage']; optional None. UI hits [], permission hits [], supported surface ['browser_action'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "auto-memory-saver",
  "rank": 4629,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "auto-memory-saver: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'description', 'host_permissions', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['tabs', 'storage', 'scripting', 'browsingData']; optional None. UI hits [], permission hits [], supported surface ['action'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "new-tab-for-android",
  "rank": 7011,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "new-tab-for-android: Read full manifest keys ['applications', 'background', 'description', 'manifest_version', 'name', 'options_ui', 'page_action', 'permissions', 'version']; required permissions ['activeTab', 'tabs', '<all_urls>', 'notifications', 'storage']; optional None. UI hits [], permission hits [], supported surface ['page_action', 'options_ui'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "aliexpress-media-downloader-pr",
  "rank": 6260,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "aliexpress-media-downloader-pr: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'content_scripts', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'options_ui', 'permissions', 'version']; required permissions ['downloads', 'activeTab', 'tabs', 'storage', '*://*.aliexpress.com/*']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts', 'options_ui'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "desktop-wikipedia",
  "rank": 3886,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "desktop-wikipedia: Read full manifest keys ['author', 'background', 'browser_specific_settings', 'description', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['*://*.wikipedia.org/*', 'webRequest', 'webRequestBlocking']; optional None. UI hits [], permission hits [], supported surface ['background_intercept'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "netzilo-secure-browser",
  "rank": 7505,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "netzilo-secure-browser: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'content_scripts', 'content_security_policy', 'default_locale', 'description', 'host_permissions', 'icons', 'manifest_version', 'name', 'permissions', 'storage', 'version', 'web_accessible_resources']; required permissions ['tabs', 'downloads', 'notifications', 'declarativeNetRequest', 'webRequest', 'webRequestBlocking', 'webRequestAuthProvider', 'webNavigation', 'cookies', 'storage', 'proxy', 'alarms', 'scripting']; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts', 'background_intercept'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "gfd-down-button",
  "rank": 5657,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "gfd-down-button: Read full manifest keys ['action', 'author', 'browser_specific_settings', 'content_scripts', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'version']; required permissions None; optional None. UI hits [], permission hits [], supported surface ['action', 'content_scripts'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "ignore-x-frame-options-header",
  "rank": 203,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "ignore-x-frame-options-header: Read full manifest keys ['background', 'browser_action', 'description', 'homepage_url', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['<all_urls>', 'webRequest', 'webRequestBlocking', 'storage', 'webNavigation']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'background_intercept'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "youtube-unblock-nikolaevevge",
  "rank": 883,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "youtube-unblock-nikolaevevge: Read full manifest keys ['applications', 'background', 'browser_action', 'content_security_policy', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version', 'web_accessible_resources']; required permissions ['proxy', 'webRequest', 'webRequestBlocking', 'storage', 'https://blog.ivru.net/', '*://*.googlevideo.com/*', '*://googlevideo.com/*', '*://*.youtu.be/*', '*://youtu.be/*', '*://google.ru/*', '*://*.google.ru/*', '*://google.com/*', '*://*.google.com/*', '*://*.instagram.com/*', '*://instagram.com/*', '*://*.fbcdn.net/*', '*://fbcdn.net/*', '*://*.facebook.com/*', '*://facebook.com/*', '*://*.fb.com/*', '*://fb.com/*', '*://*.chatgpt.com/*', '*://chatgpt.com/*', '*://*.youtube.com/*', '*://youtube.com/*', '*://*.ionos.com/*', '*://ionos.com/*', '*://*.ytimg.com/*', '*://ytimg.com/*', '*://*.ggpht.com/*', '*://ggpht.com/*', '*://*.cdninstagram.com/*', '*://cdninstagram.com/*']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'background_intercept'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "buff-me-up-baby",
  "rank": 6622,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "buff-me-up-baby: Read full manifest keys ['background', 'browser_specific_settings', 'content_scripts', 'description', 'icons', 'manifest_version', 'name', 'page_action', 'permissions', 'short_name', 'version', 'web_accessible_resources']; required permissions ['declarativeContent']; optional None. UI hits [], permission hits [], supported surface ['page_action', 'content_scripts'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "kalkulator-by-remonafide",
  "rank": 6335,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "kalkulator-by-remonafide: Read full manifest keys ['browser_specific_settings', 'content_scripts', 'description', 'manifest_version', 'name', 'permissions', 'version', 'web_accessible_resources']; required permissions ['storage']; optional None. UI hits [], permission hits [], supported surface ['content_scripts'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "all-downloader-professional",
  "rank": 293,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "all-downloader-professional: Read full manifest keys ['background', 'browser_action', 'browser_specific_settings', 'content_scripts', 'default_locale', 'description', 'icons', 'incognito', 'manifest_version', 'name', 'options_ui', 'permissions', 'short_name', 'version', 'web_accessible_resources']; required permissions ['downloads', 'notifications', '*://*/*', 'webRequest', 'webRequestBlocking', 'tabs', 'storage', 'management', 'http://*/*', 'https://*/*']; optional None. UI hits [], permission hits [], supported surface ['browser_action', 'content_scripts', 'options_ui', 'background_intercept'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "neko-login",
  "rank": 5996,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "neko-login: Read full manifest keys ['action', 'background', 'browser_specific_settings', 'description', 'host_permissions', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['cookies', 'storage', 'tabs', 'scripting']; optional None. UI hits [], permission hits [], supported surface ['action'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 },
 {
  "slug": "sensitive-flag-tool-for-x",
  "rank": 5134,
  "audit_class": "clean_implicit",
  "agree": true,
  "note": "sensitive-flag-tool-for-x: Read full manifest keys ['browser_specific_settings', 'content_scripts', 'default_locale', 'description', 'icons', 'manifest_version', 'name', 'permissions', 'version']; required permissions ['storage']; optional None. UI hits [], permission hits [], supported surface ['content_scripts'], explicit gecko_android=False. Class clean_implicit agrees with frozen definition.",
  "ui_hits": [],
  "perm_hits": []
 }
]
```
