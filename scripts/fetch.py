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
