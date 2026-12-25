import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
s=json.load(open("results/summary.json")); m=s["main"]
fig,axes=plt.subplots(1,2,figsize=(7,2.8))
tiers=m["tiers"]
axes[0].bar([t["stratum"] for t in tiers],[100*t["rate"] for t in tiers],color="#4477aa")
for i,t in enumerate(tiers): axes[0].text(i,100*t["rate"]+1,f"{t['k']}/{t['n']}",ha="center",fontsize=8)
axes[0].set_ylabel("headline %"); axes[0].set_title("By rank stratum"); axes[0].set_ylim(0,55)
labels=["headline","excl.menus","UI key","permission","zero surf."]
vals=[100*m["headline_weighted"]["rate"],100*s["sensitivities"]["excluding_menus_only"]["rate"],
      100*s["sensitivities"]["ui_only_rate"]["rate"],100*s["sensitivities"]["perm_only_rate"]["rate"],
      100*s["sensitivities"]["zero_surface_rate"]["rate"]]
axes[1].bar(labels,vals,color="#228833")
for i,v in enumerate(vals): axes[1].text(i,v+0.7,f"{v:.1f}%",ha="center",fontsize=8)
axes[1].set_ylabel("frame-weighted %"); axes[1].set_title("Decomposition"); axes[1].set_ylim(0,30)
for ax in axes:
    for lbl in ax.get_xticklabels(): lbl.set_fontsize(7.5)
fig.tight_layout(); fig.savefig("figures/fig1.pdf"); fig.savefig("figures/fig1.png",dpi=150)
print(vals)
