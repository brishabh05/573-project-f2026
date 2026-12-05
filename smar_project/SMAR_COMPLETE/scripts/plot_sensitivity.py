#!/usr/bin/env python3
import argparse,csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
p=argparse.ArgumentParser()
p.add_argument("--initial",default="results/gem5_sensitivity/metrics.csv")
p.add_argument("--extended",default="results/gem5_sensitivity_extended/metrics.csv")
p.add_argument("--out",default="results/gem5_figures")
a=p.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
def load(path):
    with open(path) as f: return list(csv.DictReader(f))
rows=load(a.initial)+load(a.extended)
r={(x["workload"],int(x["capacity_kib"]),int(x["confidence"]),int(x["distance"]),int(x["entries"])):x for x in rows}
assert len(r)==56
cases=[("mixed",4),("loop",4),("reverse",4),("reverse",8)]
labels=["Mixed (4 KiB)","Loop (4 KiB)","Reverse (4 KiB)","Reverse (8 KiB)"]
colors=["#007f83","#2563eb","#b64949","#d97706"]
markers=["o","s","D","^"]
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#94a3b8","legend.frameon":False,"pdf.fonttype":42})
def save(fig,name):
    fig.savefig(out/(name+".pdf"),bbox_inches="tight")
    fig.savefig(out/(name+".png"),dpi=300,bbox_inches="tight")
    plt.close(fig)
d=[2,4,8,16,32,64,96,128]
fig,axs=plt.subplots(1,2,figsize=(9.0,4.0))
for (w,k),label,c,m in zip(cases,labels,colors,markers):
    found=[r[w,k,3,i,16] for i in d]
    for ax,key in zip(axs,["speedup","overrides"]):
        ax.plot(range(len(d)),[float(x[key]) for x in found],label=label,color=c,marker=m,lw=1.8,ms=5)
for ax in axs:
    ax.set_xticks(range(len(d)),d)
    ax.set_xlabel("Frontier distance (strides)")
    ax.grid(axis="y",color="#e2e8f0");ax.set_axisbelow(True)
    ax.axvline(d.index(16),color="#64748b",ls=":",lw=1)
    ax.axvline(d.index(32),color="#64748b",ls=":",lw=1)
axs[0].axhline(1,color="#64748b",linestyle="--",lw=1.2)
axs[0].set_ylim(.60,1.45);axs[0].set_ylabel("Speedup over LRU")
axs[0].set_title("Performance trade-off",loc="left",fontweight="bold")
axs[1].set_ylabel("Spatial override selections")
axs[1].set_title("Mechanism activity",loc="left",fontweight="bold")
fig.suptitle("Larger frontier distances suppress both benefits and regressions",fontweight="bold",x=.01,ha="left")
fig.legend(*axs[0].get_legend_handles_labels(),loc="upper center",bbox_to_anchor=(.5,.91),ncols=4,fontsize=9)
fig.tight_layout(rect=[0,0,1,.81]);save(fig,"06_frontier_distance")
# Store model separately from measured speedups: 48-bit PC, reconstructed
# physical 42-bit line address, 8-bit stride, 3-bit confidence, 64-bit age,
# one valid bit; one 49-bit PC/valid owner per data-cache line.
entries=[2,4,8,16,32]
fig,axs=plt.subplots(1,2,figsize=(9,3.85))
for (w,k),label,c,m in zip(cases,labels,colors,markers):
    axs[0].plot(entries,[float(r[w,k,3,4,e]["speedup"]) for e in entries],label=label,color=c,marker=m,ms=5,lw=1.8)
for k,c,marker in [(4,"#007f83","o"),(8,"#64748b","s")]:
    bits_per_cache=(k*1024//64)*49
    axs[1].plot(entries,[(bits_per_cache+166*e)/8 for e in entries],marker=marker,color=c,label=f"{k} KiB cache")
for ax in axs:
    ax.set_xscale("log",base=2);ax.set_xticks(entries,entries)
    ax.set_xlabel("Tracker entries");ax.grid(axis="y",color="#e2e8f0");ax.set_axisbelow(True)
axs[0].axhline(1,color="#64748b",ls="--");axs[0].set_ylim(.60,1.45)
axs[0].set_title("Measured speedup",loc="left",fontweight="bold");axs[0].set_ylabel("Speedup over LRU")
axs[1].set_title("Estimated metadata storage",loc="left",fontweight="bold");axs[1].set_ylabel("Additional bytes (modeled)")
axs[1].legend(loc="upper left")
fig.suptitle("Smaller tracker tables preserve performance on the tested kernels",fontweight="bold",x=.01,ha="left")
fig.legend(*axs[0].get_legend_handles_labels(),loc="upper center",bbox_to_anchor=(.5,.90),ncols=4,fontsize=9)
fig.tight_layout(rect=[0,0,1,.80]);save(fig,"07_tracker_capacity")
print("Generated sensitivity figures")
