"""Publication-ready SMAR figures, using only measured metrics.csv.
Run from smar_project: python3 plot_results.py
Optional: python3 plot_results.py --csv results/metrics.csv --out results
"""
from pathlib import Path
import argparse, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter, MultipleLocator

p=argparse.ArgumentParser()
p.add_argument("--csv",type=Path,default=Path("results/metrics.csv"))
p.add_argument("--out",type=Path,default=Path("results"))
args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
with args.csv.open(newline="") as f:
    rows=list(csv.DictReader(f))

# Consistent, colorblind-friendly palette and visual language.
INK="#182C3A"; MUTED="#506575"; LRU="#8998A7"; SMAR="#087E8B"
BLUE="#3268A8"; ORANGE="#C2532D"; GRID="#DFE5EA"; ZERO="#F5F7F8"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,
    "axes.labelcolor":INK,"xtick.color":MUTED,"ytick.color":MUTED,
    "text.color":INK,"axes.edgecolor":"#B9C5CD","axes.spines.top":False,
    "axes.spines.right":False,"axes.spines.left":False,"axes.axisbelow":True,
    "figure.facecolor":"white","axes.facecolor":"white","savefig.facecolor":"white",
    "pdf.fonttype":42,"legend.frameon":False,"legend.fontsize":9})
labels={"sequential":"Sequential scan","strided":"Stride-4 scan","random":"Random",
    "loop":"Cyclic loop","reversing":"Reversing sweep","mixed":"Mixed sequential hot",
    "mixed_stride":"Mixed stride-4","mixed_reverse":"Mixed reversing","mixed_short":"Mixed short scan",
    "mixed_random_hot":"Mixed random hot","phase_reuse":"Phase reuse","interleaved":"Interleaved streams"}
names=list(labels)
def lookup(policy,name,size=4096,c=3,d=4):
    found=[r for r in rows if r["policy"]==policy and r["workload"]==name
        and int(r["size"])==size and int(r["confidence"])==c and int(r["distance"])==d
        and int(r["ways"])==4 and int(r["line_size"])==64]
    if len(found)!=1: raise ValueError(f"Expected one result, got {len(found)}: {policy}, {name}, {size}, {c}, {d}")
    return found[0]
def val(policy,name,col,size=4096,c=3,d=4):
    return float(lookup(policy,name,size,c,d)[col])
def reduction(n,size=4096,c=3,d=4):
    l=val("LRU",n,"misses",size,c,d); s=val("SMAR",n,"misses",size,c,d)
    return 100*(l-s)/l if l else 0.
def heading(fig,title,sub,foot):
    fig.text(.045,.965,title,fontsize=18,fontweight="bold",ha="left",va="top")
    fig.text(.045,.917,sub,fontsize=10,color=MUTED,ha="left",va="top")
    fig.text(.045,.029,foot,fontsize=8.1,color=MUTED,ha="left",va="bottom")
def save(fig,name):
    fig.savefig(args.out/f"{name}.png",dpi=240)
    fig.savefig(args.out/f"{name}.pdf")
    plt.close(fig)
def pct_axis(ax,axis="x",step=20):
    a=ax.xaxis if axis=="x" else ax.yaxis
    a.set_major_locator(MultipleLocator(step));a.set_major_formatter(PercentFormatter(100,decimals=0))
    ax.grid(axis=axis,color=GRID,lw=.7)
    ax.tick_params(axis="both",length=0,pad=6)
def fmt(x):return f"{x:.1f}%"

# 1. Default absolute misses: grouped horizontal bars, all 12 cases.
fig,ax=plt.subplots(figsize=(10.2,7.6));fig.subplots_adjust(left=.25,right=.94,top=.84,bottom=.105)
heading(fig,"Cache miss rate by workload","4 KiB · 4-way set associative · 64 B lines · confidence 3 · distance 4 strides",
    "Python trace-driven simulation · 12 synthetic workloads · Lower is better. All workloads start from an empty cache.")
y=np.arange(len(names)); h=.29
for i,n in enumerate(names):
    if i%2==0:ax.axhspan(i-.49,i+.49,color="#F5F8FA",zorder=0)
lv=[100*val("LRU",n,"miss_rate") for n in names]
sv=[100*val("SMAR",n,"miss_rate") for n in names]
ax.barh(y-h/2,lv,h,color=LRU,label="LRU",zorder=2)
ax.barh(y+h/2,sv,h,color=SMAR,label="SMAR",zorder=2)
for i,(l,s) in enumerate(zip(lv,sv)):
    ax.text(l+.9,i-h/2,fmt(l),va="center",fontsize=8,color=MUTED)
    ax.text(s+.9,i+h/2,fmt(s),va="center",fontsize=8,color=SMAR,fontweight="bold")
ax.set_yticks(y,[labels[n] for n in names]);ax.invert_yaxis();ax.set_xlim(0,112);ax.set_xticks(np.arange(0,101,20))
ax.xaxis.set_major_formatter(PercentFormatter(100,decimals=0));ax.grid(axis="x",color=GRID,lw=.7)
ax.tick_params(axis="both",length=0,pad=6);ax.set_xlabel("Demand cache miss rate")
ax.legend(loc="lower right",bbox_to_anchor=(1,1.015),ncol=2)
save(fig,"miss_rates")

# 2. Capacity sensitivity: log2-equivalent spacing for doubling capacities.
fig,ax=plt.subplots(figsize=(10.2,5.8));fig.subplots_adjust(left=.12,right=.95,top=.77,bottom=.14)
heading(fig,"Capacity sensitivity","4-way · 64 B lines · confidence 3 · distance 4 strides · selected representative workloads",
    "Python trace-driven simulation · Relative miss reduction = (LRU misses − SMAR misses) / LRU misses × 100%")
sizes=[2048,4096,8192,16384]; x=np.arange(4)
ax.axhspan(-20,0,color="#FCEDE8",alpha=.8,zorder=0)
ax.axhspan(0,65,color="#E9F6F5",alpha=.45,zorder=0)
ax.axhline(0,color=MUTED,lw=1.2)
ax.axvline(1,color="#A9B9C5",lw=1,ls=":",zorder=1)
for n,color,mark,ls in [("random",LRU,"x","--"),("loop",SMAR,"o","-"),
          ("mixed_random_hot",BLUE,"s","-"),("mixed_reverse",ORANGE,"D","-")]:
    vals=[reduction(n,s) for s in sizes]
    ax.plot(x,vals,label=labels[n],color=color,marker=mark,ls=ls,lw=2.2,ms=7,zorder=3)
    if n!="random":
        for j,v in enumerate(vals):
            if abs(v)<.05: continue
            ax.annotate(f"{v:+.2f}%",(j,v),xytext=(0,9 if v>=0 else -13),
                textcoords="offset points",ha="center",va="center",color=color,fontsize=9,fontweight="bold")
ax.set_xticks(x,["2 KiB","4 KiB","8 KiB","16 KiB"]);ax.set_xlim(-.28,3.3);ax.set_ylim(-22,69)
ax.set_ylabel("Relative miss reduction");pct_axis(ax,"y",10)
ax.text(3.27,62,"Fewer misses",ha="right",fontsize=8.5,color=SMAR)
ax.text(-.15,-19,"More misses",ha="left",fontsize=8.5,color=ORANGE)
ax.legend(loc="lower left",bbox_to_anchor=(0,1.015),ncol=4,handlelength=2.1,columnspacing=1.25)
save(fig,"capacity_sweep")

# 3. All workloads x capacity: do not selectively report only the wins.
def heatmap(matrix,xt,yt,name,title,sub,foot,basecol=None,extent=(.25,.86,.84,.115)):
    fig,ax=plt.subplots(figsize=(11.0,7.3));left,right,top,bottom=extent
    fig.subplots_adjust(left=left,right=right,top=top,bottom=bottom)
    heading(fig,title,sub,foot)
    cmap=matplotlib.colors.LinearSegmentedColormap.from_list("smar_div",[ORANGE,"#F6F8F9",SMAR])
    norm=TwoSlopeNorm(vmin=-60,vcenter=0,vmax=60)
    im=ax.imshow(matrix,cmap=cmap,norm=norm,aspect="auto",interpolation="nearest")
    ax.set_xticks(range(len(xt)),xt);ax.set_yticks(range(len(yt)),yt)
    ax.tick_params(axis="both",length=0,pad=7)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            v=matrix[i,j]; tc="white" if abs(v)>35 else INK
            ax.text(j,i,"0.0" if abs(v)<.05 else f"{v:+.1f}",ha="center",va="center",fontsize=9,color=tc,fontweight="bold" if abs(v)>0.05 else "normal")
    ax.set_xticks(np.arange(-.5,len(xt),1),minor=True);ax.set_yticks(np.arange(-.5,len(yt),1),minor=True)
    ax.grid(which="minor",color="white",lw=1.1);ax.tick_params(which="minor",bottom=False,left=False)
    if basecol is not None:
        ax.add_patch(Rectangle((basecol-.5,-.5),1,matrix.shape[0],fill=False,edgecolor=INK,lw=1.5))
    cax=fig.add_axes([right+.025,bottom,.018,top-bottom])
    cb=fig.colorbar(im,cax=cax,ticks=[-60,-30,0,30,60]); cb.ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
    cb.set_label("Relative miss reduction",fontsize=9);cb.outline.set_visible(False);cb.ax.tick_params(length=0)
    save(fig,name)
heatmap(np.array([[reduction(n,s) for s in sizes] for n in names]),
    ["2 KiB","4 KiB*","8 KiB","16 KiB"],[labels[n] for n in names],"capacity_heatmap",
    "Full workload and capacity matrix","4-way · 64 B lines · confidence 3 · distance 4 strides",
    "Python trace-driven simulation · Positive values = fewer misses than LRU; negative = more misses. *Default capacity.",basecol=1)

# 4. Parameter sweep: all workload and confidence/distance pairs at 4 KiB.
pairs=[(c,d) for c in (2,3,4) for d in (1,4,8)]
heatmap(np.array([[reduction(n,4096,c,d) for c,d in pairs] for n in names]),
    [f"C{c}\nD{d}"+("*" if (c,d)==(3,4) else "") for c,d in pairs],[labels[n] for n in names],
    "parameter_sensitivity","Sensitivity to spatial prediction parameters",
    "4 KiB · C = confidence threshold · D = minimum distance behind frontier (strides)",
    "Python trace-driven simulation · Positive = fewer misses than LRU. *Default C3/D4; same scale as capacity matrix.",basecol=4,
    extent=(.23,.87,.84,.13))

# 5. Eviction diagnostic: count per 1,000 accesses, not percent of evictions.
fig,(a,b)=plt.subplots(1,2,figsize=(12.2,7.0),sharey=True,gridspec_kw={"width_ratios":[1.25,1]})
fig.subplots_adjust(left=.205,right=.965,top=.81,bottom=.14,wspace=.18)
heading(fig,"What changes when SMAR overrides LRU?",
    "4 KiB · confidence 3 · distance 4 strides · all 12 synthetic workloads",
    "Near-term reuse: evicted line appears again within 128 accesses; not proof of an avoidable miss. Overrides count actual non-LRU choices.")
for i in range(len(names)):
    if i%2==0:
        for ax in (a,b):ax.axhspan(i-.49,i+.49,color="#F5F8FA",zorder=0)
for pol,offset,color in [("LRU",-.15,LRU),("SMAR",.15,SMAR)]:
    values=[1000*val(pol,n,"reused_within_128")/val(pol,n,"accesses") for n in names]
    a.barh(y+offset,values,.27,color=color,label=pol,zorder=2)
    for i,v in enumerate(values):
        if v>0:a.text(v+10,i+offset,f"{v:.0f}",fontsize=7.5,va="center",color=color)
ov=[100*val("SMAR",n,"spatial_overrides")/max(1,val("SMAR",n,"evictions")) for n in names]
b.barh(y,ov,.44,color=SMAR,zorder=2)
for i,v in enumerate(ov):b.text(v+1.2,i,f"{v:.1f}%",fontsize=8,va="center",color=SMAR)
a.set_yticks(y,[labels[n] for n in names]);a.invert_yaxis()
a.set_title("Near-term reuse evictions",loc="left",fontsize=12,fontweight="bold",pad=9)
b.set_title("Spatial override frequency",loc="left",fontsize=12,fontweight="bold",pad=9)
a.set_xlabel("Evictions reused per 1,000 accesses");a.set_xlim(0,1120)
b.set_xlabel("Share of SMAR evictions");b.set_xlim(0,108);b.xaxis.set_major_formatter(PercentFormatter(100,decimals=0))
for ax in (a,b):ax.grid(axis="x",color=GRID,lw=.7);ax.tick_params(length=0,pad=5)
a.legend(ncol=2,loc="lower left",bbox_to_anchor=(0,1.07))
save(fig,"eviction_analysis")

# 6. Read-fill traffic, an absolute consequence of miss counts for equal line size.
fig,ax=plt.subplots(figsize=(10.2,6.7));fig.subplots_adjust(left=.25,right=.96,top=.83,bottom=.12)
heading(fig,"Read-fill memory traffic","4 KiB · 4-way · 64 B cache blocks · default SMAR parameters",
    "Read-fill bytes = misses × 64 B. This excludes writebacks, prefetch and coherence traffic; it is not measured DRAM bandwidth.")
lv=[val("LRU",n,"read_fill_bytes")/1024 for n in names];sv=[val("SMAR",n,"read_fill_bytes")/1024 for n in names]
for i in range(len(names)):
    if i%2==0:ax.axhspan(i-.49,i+.49,color="#F5F8FA",zorder=0)
ax.barh(y-.15,lv,.27,color=LRU,label="LRU");ax.barh(y+.15,sv,.27,color=SMAR,label="SMAR")
ax.set_yticks(y,[labels[n] for n in names]);ax.invert_yaxis();ax.set_xlabel("Read-fill traffic (KiB)")
ax.set_xlim(0,max(lv)*1.12);ax.tick_params(length=0,pad=6);ax.grid(axis="x",color=GRID,lw=.7)
ax.legend(ncol=2,loc="lower right",bbox_to_anchor=(1,1.015))
save(fig,"read_fill_traffic")
print(f"Generated six figures (PNG and PDF) in {args.out}")
