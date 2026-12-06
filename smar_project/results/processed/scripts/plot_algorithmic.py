#!/usr/bin/env python3
"""Draw report-ready figures from the completed native gem5 datasets."""
import argparse,csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

p=argparse.ArgumentParser()
p.add_argument("--algorithms",default="results/gem5_algorithms/metrics.csv")
p.add_argument("--matrix",default="results/gem5_matrix/metrics.csv")
p.add_argument("--out",default="results/gem5_figures")
a=p.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
def read(path):
    with open(path) as f: return list(csv.DictReader(f))
alg=read(a.algorithms); matrix=read(a.matrix)
assert len(alg)==30 and len(matrix)==120
rows={(x["workload"],int(x["capacity_kib"]),x["policy"]):x for x in alg+matrix}
assert len(rows)==150
pnames={"lru":"LRU","srrip":"SRRIP","smar":"SMAR","stride_lru":"Stride+LRU","stride_smar":"Stride+SMAR"}
colors={"lru":"#64748b","srrip":"#d97706","smar":"#007f83","stride_lru":"#7c3aed","stride_smar":"#0891b2"}
names={"matmul":"Matrix multiply","spmv":"Sparse MVM","bfs":"Graph BFS","mixed":"Mixed hot + scan","loop":"Cyclic loop","scan":"Sequential scan","random":"Random","reverse":"Reversing","stencil":"Stencil"}
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.labelsize":10,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#94a3b8","axes.titlesize":11,"axes.titleweight":"bold","legend.frameon":False,"pdf.fonttype":42,"text.color":"#172033"})
def val(w,k,p,key):return float(rows[w,k,p][key])
def save(fig,n):
    for suffix in ("pdf","png"):
        fig.savefig(out/(n+"."+suffix),dpi=300,bbox_inches="tight",pad_inches=.08)
    plt.close(fig)
def grid(ax):
    ax.grid(axis="x",color="#e2e8f0");ax.set_axisbelow(True)
work=["matmul","spmv","bfs"]
y=np.arange(len(work))
h=.14
fig,axs=plt.subplots(1,2,figsize=(9,3.4),sharey=True)
for ax,k,limit in zip(axs,[4,32],[55,6.4]):
    plot_policies=["lru","srrip","smar","stride_lru","stride_smar"]
    for i,p in enumerate(plot_policies):
        v=[100*val(w,k,p,"miss_rate") for w in work]
        bars=ax.barh(y+(i-(len(plot_policies)-1)/2)*h,v,h,color=colors[p],label=pnames[p])
        for bar,x in zip(bars,v):
            ax.text(x+limit*.013,bar.get_y()+h/2,f"{x:.2f}%",va="center",fontsize=8)
    ax.set_xlim(0,limit);ax.set_title(f"{k} KiB D-cache",loc="left")
    ax.set_xlabel("Demand miss rate (%)");grid(ax)
axs[0].set_yticks(y,[names[w] for w in work]);axs[0].invert_yaxis()
fig.suptitle("Algorithmic kernels: SMAR helps constrained matrix multiplication",fontsize=12,fontweight="bold",x=.02,ha="left")
fig.legend(*axs[0].get_legend_handles_labels(),loc="upper center",bbox_to_anchor=(.5,.91),ncols=3)
fig.tight_layout(rect=(0,0,1,.80));save(fig,"08_algorithmic_miss_rates")

# One compact cross-workload summary; mark synthetic/algorithmic groups.
work=["mixed","loop","scan","random","reverse","stencil","matmul","spmv","bfs"]
y=np.arange(len(work))
fig,ax=plt.subplots(figsize=(8.25,5.25))
comparison_policies=["srrip","smar","stride_lru","stride_smar"]
speedups = np.array([[val(w, 4, p, "speedup") for w in work] for p in comparison_policies])
for i,p in enumerate(comparison_policies):
    for j,x in enumerate(speedups[i]):
        yy=j+(i-(len(comparison_policies)-1)/2)*.22
        ax.barh(yy,x-1,left=1,height=.18,color=colors[p],label=pnames[p] if j==0 else None)
        if abs(x-1)<.002:
            ax.scatter([1],[yy],marker="D" if p=="smar" else "s",s=16,color=colors[p],zorder=4)
        ax.text(x+(.012 if x>=1 else -.012),yy,f"{x:.2f}×",va="center",ha="left" if x>=1 else "right",fontsize=8,color=colors[p],weight="bold" if p=="smar" else "normal")
ax.axvline(1,color=colors["lru"],ls="--",linewidth=1.2)
ax.axhline(5.5,color="#94a3b8",ls=":",lw=1)
ax.set_yticks(y,[names[w] for w in work]);ax.invert_yaxis()
left = min(1, speedups.min())
right = max(1, speedups.max())
padding = max(.08, .08*(right-left))
ax.set_xlim(left-padding, right+padding)
ax.set_xlabel("Speedup over LRU (LRU cycles / policy cycles)")
ax.set_title("Nine workloads at 4 KiB: native gem5 performance",loc="left",pad=29)
ax.legend(loc="upper left",bbox_to_anchor=(0,1.055),ncols=2,borderaxespad=0)
grid(ax);fig.tight_layout();save(fig,"09_all_workloads_speedup_4k")

with open(out/"summary_algorithms.csv","w",newline="") as f:
    wr=csv.writer(f)
    wr.writerow(["workload","capacity_kib","lru_misses","srrip_misses","smar_misses","stride_lru_misses","stride_smar_misses","smar_speedup_vs_lru","smar_speedup_vs_srrip","smar_relative_miss_reduction","stride_smar_speedup_vs_stride_lru","stride_smar_relative_miss_reduction_vs_stride_lru","overrides"])
    for w in ["matmul","spmv","bfs"]:
        for k in [4,32]:
            wr.writerow([w,k,*[int(val(w,k,p,"misses")) for p in ["lru","srrip","smar","stride_lru","stride_smar"]],val(w,k,"smar","speedup"),val(w,k,"srrip","cycles")/val(w,k,"smar","cycles"),val(w,k,"smar","relative_miss_reduction"),val(w,k,"stride_smar","speedup_vs_stride_lru"),val(w,k,"stride_smar","relative_miss_reduction_vs_stride_lru"),int(val(w,k,"smar","overrides"))])
print("Generated algorithmic and combined summary figures.")
