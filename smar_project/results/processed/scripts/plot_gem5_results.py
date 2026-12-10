#!/usr/bin/env python3
"""Create reproducible figures from native gem5 CSV results (not Python estimates)."""
import argparse
import csv
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MultipleLocator

p=argparse.ArgumentParser()
p.add_argument("--matrix",default="results/gem5_matrix/metrics.csv")
p.add_argument("--smoke",default="results/gem5_native/metrics.csv")
p.add_argument("--out",default="results/gem5_figures")
a=p.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
def read(path):
    with open(path,newline="") as f: return list(csv.DictReader(f))
rows=read(a.matrix); smoke=read(a.smoke)
workloads=["mixed","loop","scan","random","reverse","stencil"]
labels=["Mixed hot + scan","Cyclic loop","Sequential scan","Random","Reversing","Stencil"]
sizes=[2,4,8,16]; policies=["lru","srrip","smar","stride_lru","stride_smar"]
display={"lru":"LRU","srrip":"SRRIP","smar":"SMAR","stride_lru":"Stride+LRU","stride_smar":"Stride+SMAR"}
colors={"lru":"#64748b","srrip":"#d97706","smar":"#007f83","stride_lru":"#7c3aed","stride_smar":"#0891b2"}
markers={"lru":"o","srrip":"s","smar":"D","stride_lru":"^","stride_smar":"P"}
styles={"lru":"--","srrip":":","smar":"-","stride_lru":"-.","stride_smar":"-"}
lookup={(r["workload"],int(r["capacity_kib"]),r["policy"]):r for r in rows}
assert len(rows)==len(lookup)==120
assert set(lookup)=={(w,s,p) for w in workloads for s in sizes for p in policies}
def val(w,s,p,k):return float(lookup[w,s,p][k])
for w in workloads:
    for s in sizes:
        b=lookup[w,s,"lru"]
        for p in policies:
            r=lookup[w,s,p]
            assert (r["instructions"],r["checksum"])==(b["instructions"],b["checksum"])
            assert abs(float(r["miss_rate"])-int(r["misses"])/(int(r["hits"])+int(r["misses"])))<1e-10
            assert abs(float(r["speedup"])-int(b["cycles"])/int(r["cycles"]))<1e-10
plt.rcParams.update({
    "font.family":"DejaVu Sans","font.size":10,"axes.labelsize":10,
    "axes.titlesize":11,"axes.titleweight":"bold","axes.spines.top":False,
    "axes.spines.right":False,"axes.edgecolor":"#94a3b8",
    "text.color":"#172033","axes.labelcolor":"#172033","xtick.color":"#334155",
    "ytick.color":"#334155","legend.frameon":False,"pdf.fonttype":42,
    "savefig.facecolor":"white","figure.facecolor":"white",
})
def save(fig,name):
    fig.savefig(out/(name+".pdf"),bbox_inches="tight",pad_inches=.08)
    fig.savefig(out/(name+".png"),dpi=300,bbox_inches="tight",pad_inches=.08)
    plt.close(fig)
    print("Generated",name)
def grid(ax,axis="x"):
    ax.grid(axis=axis,color="#e2e8f0",linewidth=.75)
    ax.set_axisbelow(True)

# Figure 1: absolute miss rates, all policies, exact values.
fig,ax=plt.subplots(figsize=(7.7,4.4))
y=np.arange(len(workloads)); h=.14
for i,p in enumerate(policies):
    v=[100*val(w,4,p,"miss_rate") for w in workloads]
    bars=ax.barh(y+(i-(len(policies)-1)/2)*h,v,h,color=colors[p],label=display[p])
    for b,x in zip(bars,v):
        ax.text(x+.25,b.get_y()+h/2,f"{x:.1f}%",ha="left",va="center",fontsize=8,color="#334155")
ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,27)
ax.set_xlabel("Data-cache demand miss rate (%)")
ax.set_title("Demand miss rate at 4 KiB",loc="left",pad=28)
ax.legend(loc="upper left",bbox_to_anchor=(0,1.055),ncols=3,borderaxespad=0)
grid(ax);fig.tight_layout();save(fig,"01_miss_rates_4k")

# Figure 2: speedup, divergence from normalized LRU baseline.
fig,ax=plt.subplots(figsize=(7.7,3.9))
h=.18
comparison_policies=["srrip","smar","stride_lru","stride_smar"]
speedups = np.array([[val(w, 4, p, "speedup") for w in workloads] for p in comparison_policies])
for i,p in enumerate(comparison_policies):
    for j,x in enumerate(speedups[i]):
        yy=j+(i-(len(comparison_policies)-1)/2)*h
        ax.barh(yy,x-1,left=1,height=h*.84,color=colors[p],label=display[p] if j==0 else None)
        if abs(x-1)<.004:
            ax.scatter([1],[yy],marker=markers[p],s=20,color=colors[p],zorder=4)
        ax.text(x+(.012 if x>=1 else -.012),yy,f"{x:.2f}×",va="center",ha="left" if x>=1 else "right",fontsize=8,color=colors[p],fontweight="bold" if p=="smar" else "normal")
ax.axvline(1,color=colors["lru"],linewidth=1.2,linestyle="--")
ax.set_yticks(y,labels);ax.invert_yaxis()
left = min(1, speedups.min())
right = max(1, speedups.max())
padding = max(.08, .08*(right-left))
ax.set_xlim(left-padding, right+padding)
ax.set_xlabel("Speedup over LRU (LRU cycles / policy cycles)")
ax.set_title("Simulated execution speedup at 4 KiB",loc="left",pad=28)
ax.legend(loc="upper left",bbox_to_anchor=(0,1.055),ncols=2,borderaxespad=0)
grid(ax);fig.tight_layout();save(fig,"02_speedup_4k")

# Figure 3: every capacity, all workload classes, absolute miss rates.
fig,axes=plt.subplots(2,3,figsize=(9.0,5.3),sharex=True,sharey=True)
for ax,w,label in zip(axes.ravel(),workloads,labels):
    for p in policies:
        ax.plot(sizes,[100*val(w,s,p,"miss_rate") for s in sizes],
                label=display[p],color=colors[p],marker=markers[p],linestyle=styles[p],
                linewidth=1.8,markersize=4.5)
    ax.set_xscale("log",base=2);ax.set_xticks(sizes,sizes)
    ax.set_ylim(0,26);ax.set_title(label,loc="left")
    grid(ax,"y")
    ax.yaxis.set_major_locator(MultipleLocator(5))
fig.supxlabel("Data-cache capacity (KiB); 4-way, 64-byte lines",y=.015)
fig.supylabel("Demand miss rate (%)",x=.005)
handles,leglabels=axes[0,0].get_legend_handles_labels()
fig.legend(handles,leglabels,loc="upper center",ncols=3,bbox_to_anchor=(.5,.96))
fig.suptitle("Capacity sensitivity across all six workloads",x=.06,ha="left",fontweight="bold",fontsize=13)
fig.subplots_adjust(left=.09,right=.98,bottom=.12,top=.83,wspace=.19,hspace=.32)
save(fig,"03_capacity_sensitivity")

# Figure 4: which workloads trigger SMAR; overrides vs benefit.
fig,axes=plt.subplots(1,2,figsize=(9.1,3.95),sharey=True,gridspec_kw={"width_ratios":[1,1.1]})
ax,bx=axes
pct=[100*val(w,4,"smar","overrides")/val(w,4,"smar","full_set_selections") for w in workloads]
for j,(w,v) in enumerate(zip(workloads,pct)):
    ax.barh(j,v,height=.58,color=colors["smar"])
    count=int(val(w,4,"smar","overrides"))
    ax.text(v+1.9,j,f"{v:.0f}% ({count:,})",va="center",fontsize=8)
ax.set_xlim(0,116);ax.set_xticks([0,25,50,75,100]);ax.set_xlabel("Overrides / full-set selections (%)")
ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_title("Spatial decisions",loc="left");grid(ax)
for j,w in enumerate(workloads):
    v=100*val(w,4,"smar","relative_miss_reduction")
    bx.barh(j,v,height=.58,color=colors["smar"] if v>=0 else "#b64949")
    # put labels inside negative exception and on right of positive bars
    if v<-50: bx.text(v+4,j,f"{v:+.1f}%",ha="left",va="center",fontsize=8,color="white",fontweight="bold")
    else: bx.text(v+2,j,f"{v:+.1f}%",ha="left",va="center",fontsize=8)
bx.set_xlim(-115,65);bx.set_xticks([-100,-50,0,50]);bx.axvline(0,color="#64748b",lw=1)
bx.set_xlabel("Relative miss reduction vs LRU (%)")
bx.set_title("Net effect",loc="left");grid(bx)
fig.suptitle("High override activity does not guarantee useful evictions (4 KiB)",fontsize=12,fontweight="bold",x=.02,ha="left")
fig.tight_layout(rect=(0,0,1,.91));save(fig,"04_mechanism_analysis")

# Figure 5: normalized performance over all 24 points, no heatmap.
fig,ax=plt.subplots(figsize=(7.6,4.15))
for w,label,c,m in zip(workloads,labels,["#007f83","#2563eb","#8c9aa8","#725f93","#b64949","#997c4b"],["o","s","^","v","D","P"]):
    ax.plot(sizes,[val(w,s,"smar","speedup") for s in sizes],label=label,color=c,marker=m,lw=1.8,ms=5,alpha=.92)
ax.axhline(1,color="#64748b",linestyle="--",lw=1.2,label="LRU baseline")
ax.set_xscale("log",base=2);ax.set_xticks(sizes,sizes)
ax.set_ylim(.60,1.46);ax.set_ylabel("SMAR speedup over LRU")
ax.set_xlabel("Data-cache capacity (KiB)")
ax.set_title("SMAR performance is workload- and capacity-dependent",loc="left",pad=48)
ax.legend(ncols=3,loc="upper center",bbox_to_anchor=(.5,1.13),fontsize=8.2);grid(ax,"y")
fig.tight_layout();save(fig,"05_speedup_capacity")

# Compact reproducible table for analysis.
with open(out/"summary_4k.csv","w",newline="") as f:
    wr=csv.writer(f);wr.writerow(["workload","LRU misses","SRRIP misses","SMAR misses","Stride+LRU misses","Stride+SMAR misses","SMAR relative miss reduction","SMAR speedup vs LRU","SMAR speedup vs SRRIP","Stride+SMAR relative miss reduction vs Stride+LRU","Stride+SMAR speedup vs Stride+LRU","SMAR overrides"])
    for w in workloads:
        wr.writerow([w,*[int(val(w,4,p,"misses")) for p in policies],val(w,4,"smar","relative_miss_reduction"),val(w,4,"smar","speedup"),val(w,4,"srrip","cycles")/val(w,4,"smar","cycles"),val(w,4,"stride_smar","relative_miss_reduction_vs_stride_lru"),val(w,4,"stride_smar","speedup_vs_stride_lru"),int(val(w,4,"smar","overrides"))])
ss={r["policy"]:r for r in smoke}
assert len(smoke)==6
assert all(ss["lru"][k]==ss["ablation"][k] for k in ["cycles","hits","misses","instructions","checksum"])
assert int(ss["ablation"]["overrides"])==0
smar=[r for r in rows if r["policy"]=="smar"]
gm=math.exp(sum(math.log(float(r["speedup"])) for r in smar)/len(smar))
stride_smar=[r for r in rows if r["policy"]=="stride_smar"]
stride_gm=math.exp(sum(math.log(float(r["speedup_vs_stride_lru"])) for r in stride_smar)/len(stride_smar))
print(f"Validated {len(rows)} matrix rows and {len(smoke)} smoke rows; SMAR geometric speedup vs LRU = {gm:.6f}; Stride+SMAR vs Stride+LRU = {stride_gm:.6f}")
