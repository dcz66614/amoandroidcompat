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
