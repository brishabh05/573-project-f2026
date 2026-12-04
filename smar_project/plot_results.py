from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
d=Path("results")
rows=list(csv.DictReader((d/"metrics.csv").open()))
def get(c,p):
    return {r["workload"]:r for r in rows if r["config"]==str(c) and r["policy"]==p}
l,s=get(0,"LRU"),get(0,"SMAR")
names=list(l); labels=[n.replace("_","\n") for n in names]
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
fig,ax=plt.subplots(figsize=(13,5));x=np.arange(len(names))
ax.bar(x-.18,[100*float(l[n]["miss_rate"]) for n in names],.36,label="LRU",color="#64748b")
ax.bar(x+.18,[100*float(s[n]["miss_rate"]) for n in names],.36,label="SMAR",color="#167e82")
ax.set_xticks(x,labels,fontsize=9);ax.set_ylabel("Miss rate (%)");ax.set_ylim(0,110)
ax.set_title("SMAR vs. LRU | 4 KiB, 4-way, 64-byte lines")
ax.legend(frameon=False);ax.grid(axis="y",alpha=.15);fig.tight_layout();fig.savefig(d/"miss_rates.png",dpi=180);plt.close(fig)
fig,ax=plt.subplots(figsize=(10,4.8))
for n,color in [("loop","#167e82"),("mixed_random_hot","#3b82f6"),("mixed_reverse","#c25e33"),("random","#64748b")]:
    pts=sorted((int(r["size"])/1024,100*float(r["relative_miss_reduction"])) for r in rows if r["policy"]=="SMAR" and r["workload"]==n and r["confidence"]=="3" and r["distance"]=="4")
    ax.plot(*zip(*pts),marker="o",label=n, color=color)
ax.axhline(0,color="#64748b",lw=1);ax.set_xticks([2,4,8,16]);ax.set_xlabel("Cache capacity (KiB)")
ax.set_ylabel("Relative miss reduction (%)");ax.set_title("Capacity sensitivity: gains and regressions")
ax.legend(frameon=False);ax.grid(alpha=.15);fig.tight_layout();fig.savefig(d/"capacity_sweep.png",dpi=180);plt.close(fig)
