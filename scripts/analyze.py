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
