#!/usr/bin/env python3
"""Generate every data figure, data table and quoted number in the paper.

Inputs : paper/data/*.csv   (produced by import_data.py / dead_line_diagnostic.py)
Outputs: paper/figures/*.pdf             (vector figures)
         paper/figures/generated/*.tex   (numbers.tex macros + data tables)

Every number quoted in the paper text is emitted here as a LaTeX macro so that
text, tables and figures cannot drift apart.

Usage: python3 paper/scripts/make_figures.py      (needs numpy + matplotlib)
"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import numpy as np  # noqa: E402

PAPER = Path(__file__).resolve().parents[1]
DATA = PAPER / "data"
FIG = PAPER / "figures"
GEN = FIG / "generated"
GEN.mkdir(parents=True, exist_ok=True)

SYS = "SMART"            # policy name used in figures (keep in sync with \sys in main.tex)
COL_W = 3.33             # ACM sigconf column width, inches
TXT_W = 7.0              # ACM sigconf text width, inches

# Validated categorical slots (dataviz reference palette, slots 1-3, light mode).
# Color encodes the replacement policy; hatching encodes "stride prefetcher on".
C_SMART, C_LRU, C_SRRIP = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
EDGE = "#333333"
HATCH = "////"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7, "axes.titlesize": 7.5,
    "axes.labelsize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
    "legend.fontsize": 6.5, "axes.edgecolor": "#9c9c9c", "axes.linewidth": .6,
    "axes.spines.top": False, "axes.spines.right": False, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "xtick.major.width": .5, "ytick.major.width": .5, "xtick.major.size": 2,
    "ytick.major.size": 2, "legend.frameon": False, "pdf.fonttype": 42,
    "hatch.linewidth": .5, "hatch.color": "white", "lines.linewidth": 1.2,
    "savefig.dpi": 300,
})

CONFIGS = {  # key: (label, color, hatched)
    "lru": ("LRU", C_LRU, False),
    "srrip": ("SRRIP", C_SRRIP, False),
    "smar": (SYS, C_SMART, False),
    "stride_lru": ("Stride+LRU", C_LRU, True),
    "stride_smar": (f"Stride+{SYS}", C_SMART, True),
}
WL_NAMES = {"mixed": "Mixed", "loop": "Loop", "scan": "Scan", "random": "Random",
            "reverse": "Reverse", "stencil": "Stencil", "matmul": "MatMul",
            "spmv": "SpMV", "bfs": "BFS"}
SYNTH = ["mixed", "loop", "scan", "random", "reverse", "stencil"]
ALGO = ["matmul", "spmv", "bfs"]

macros = {}


def macro(name, value):
    assert name.isalpha(), name
    macros[name] = value


def read(name):
    with open(DATA / name, newline="") as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("wrote", name)


def gmean(xs):
    xs = list(xs)
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


def pct(x, digits=1):
    return f"{100 * x:.{digits}f}\\%"


def neg(s):
    """Typeset a leading minus sign properly in text mode."""
    return s.replace("-", "\\textminus{}", 1) if s.startswith("-") else s


# --------------------------------------------------------------------------
# Load data
# --------------------------------------------------------------------------
G = {}
for r in read("stride_matrix.csv") + read("stride_algorithms.csv"):
    G[r["workload"], int(r["capacity_kib"]), r["policy"]] = r
assert len(G) == 150


def g(w, k, p, key):
    return float(G[w, k, p][key])


PAIRS = [(w, k) for w in SYNTH for k in (2, 4, 8, 16)] + [(w, k) for w in ALGO for k in (4, 32)]
assert len(PAIRS) == 30

# --------------------------------------------------------------------------
# Consistency check: overlapping runs of the original (main) and re-run data
# --------------------------------------------------------------------------
main_rows = read("main_gem5_matrix.csv") + read("main_gem5_algorithms.csv")
dev = []
for r in main_rows:
    o = G[r["workload"], int(r["capacity_kib"]), r["policy"]]
    dev.append(abs(float(o["speedup"]) - float(r["speedup"])))
macro("rerunMaxSpeedupDev", f"{max(dev):.3f}")
macro("rerunRuns", str(len(main_rows)))
main_gm = gmean(float(r["speedup"]) for r in main_rows if r["policy"] == "smar")
macro("gmSmartVsLruMain", f"{main_gm:.3f}")

# ablation (main branch smoke run + re-run smoke run)
abl = {r["policy"]: r for r in read("main_gem5_ablation.csv")}
assert all(abl["lru"][k] == abl["ablation"][k] for k in ("hits", "misses", "cycles", "instructions"))
abl2 = {r["policy"]: r for r in read("stride_smoke.csv")}
assert all(abl2["lru"][k] == abl2["ablation"][k] for k in ("hits", "misses", "cycles", "instructions"))
macro("ablationCycles", f"{int(abl['lru']['cycles']):,}".replace(",", "{,}"))

# --------------------------------------------------------------------------
# Headline numbers
# --------------------------------------------------------------------------
gm = {p: gmean(g(w, k, p, "speedup") for w, k in PAIRS) for p in CONFIGS}
gm_vs_slru = gmean(g(w, k, "stride_smar", "speedup_vs_stride_lru") for w, k in PAIRS)
macro("gmSmartVsLru", f"{gm['smar']:.3f}")
macro("gmSrripVsLru", f"{gm['srrip']:.3f}")
macro("gmStrideLruVsLru", f"{gm['stride_lru']:.3f}")
macro("gmStrideSmartVsLru", f"{gm['stride_smar']:.3f}")
macro("gmStrideSmartVsStrideLru", f"{gm_vs_slru:.3f}")
macro("numPairs", str(len(PAIRS)))
macro("numRuns", str(len(G)))

wins = [(w, k) for w, k in PAIRS if g(w, k, "smar", "speedup") > 1.005]
losses = [(w, k) for w, k in PAIRS if g(w, k, "smar", "speedup") < 0.995]
neutral = len(PAIRS) - len(wins) - len(losses)
macro("smartWins", str(len(wins)))
macro("smartLosses", str(len(losses)))
macro("smartNeutral", str(neutral))
pw = [(w, k) for w, k in PAIRS if g(w, k, "stride_smar", "speedup_vs_stride_lru") > 1.005]
pl = [(w, k) for w, k in PAIRS if g(w, k, "stride_smar", "speedup_vs_stride_lru") < 0.995]
macro("pfWins", str(len(pw)))
macro("pfLosses", str(len(pl)))
macro("pfNeutral", str(len(PAIRS) - len(pw) - len(pl)))
zero_ovr = [(w, k) for w, k in PAIRS if int(G[w, k, "smar"]["overrides"]) <= 2]
macro("zeroOverridePairs", str(len(zero_ovr)))

names = {"mixed": "Mixed", "loop": "Loop", "matmul": "MatMul", "reverse": "Reverse",
         "scan": "Scan", "random": "Random", "stencil": "Stencil", "spmv": "SpMV", "bfs": "BFS"}
for w in SYNTH + ALGO:
    for k in ((2, 4, 8, 16) if w in SYNTH else (4, 32)):
        tag = names[w] + {2: "Two", 4: "Four", 8: "Eight", 16: "Sixteen", 32: "ThirtyTwo"}[k]
        macro(f"spd{tag}", f"{g(w, k, 'smar', 'speedup'):.3f}")
        macro(f"red{tag}", neg(pct(g(w, k, "smar", "relative_miss_reduction"))))
        macro(f"srrip{tag}", f"{g(w, k, 'srrip', 'speedup'):.3f}")
        macro(f"slru{tag}", f"{g(w, k, 'stride_lru', 'speedup'):.3f}")
        macro(f"ssmart{tag}", f"{g(w, k, 'stride_smar', 'speedup'):.3f}")
        macro(f"inc{tag}", f"{g(w, k, 'stride_smar', 'speedup_vs_stride_lru'):.3f}")
        macro(f"incred{tag}", neg(pct(g(w, k, "stride_smar", "relative_miss_reduction_vs_stride_lru"))))
        macro(f"missLru{tag}", f"{int(g(w, k, 'lru', 'misses')):,}".replace(",", "{,}"))
        macro(f"missSmart{tag}", f"{int(g(w, k, 'smar', 'misses')):,}".replace(",", "{,}"))
        macro(f"missRatio{tag}", f"{g(w, k, 'smar', 'misses') / g(w, k, 'lru', 'misses'):.1f}")
        macro(f"missSlru{tag}", f"{int(g(w, k, 'stride_lru', 'misses')):,}".replace(",", "{,}"))
        macro(f"missSsmart{tag}", f"{int(g(w, k, 'stride_smar', 'misses')):,}".replace(",", "{,}"))
        fs = g(w, k, "smar", "full_set_selections")
        macro(f"ovrFrac{tag}", pct(g(w, k, "smar", "overrides") / fs, 0) if fs else "0\\%")
        for p, pn in (("stride_lru", "Slru"), ("stride_smar", "Ssmart")):
            macro(f"mshrMiss{pn}{tag}", f"{int(g(w, k, p, 'demand_mshr_misses')):,}".replace(",", "{,}"))
            macro(f"mshrHit{pn}{tag}", f"{int(g(w, k, p, 'demand_mshr_hits')):,}".replace(",", "{,}"))
            macro(f"pfIssued{pn}{tag}", f"{int(g(w, k, p, 'pf_issued')):,}".replace(",", "{,}"))
        reqs = {p: g(w, k, p, "demand_mshr_misses") + g(w, k, p, "pf_issued") for p in ("stride_lru", "stride_smar")}
        macro(f"reqRatio{tag}", f"{reqs['stride_smar'] / reqs['stride_lru']:.2f}")
        macro(f"pfRatio{tag}", f"{g(w, k, 'stride_smar', 'pf_issued') / g(w, k, 'stride_lru', 'pf_issued'):.1f}")
        macro(f"mshrMissRed{tag}", pct(1 - g(w, k, 'stride_smar', 'demand_mshr_misses') / g(w, k, 'stride_lru', 'demand_mshr_misses'), 0))

# Python reference-model numbers
PY = read("main_python_metrics.csv")
macro("pyRows", str(len(PY)))
pyd = {(r["workload"], int(r["size"]), int(r["confidence"]), int(r["distance"]), r["policy"]): r for r in PY}


def py(w, size=4096, c=3, d=4, p="SMAR", key="relative_miss_reduction"):
    return float(pyd[w, size, c, d, p][key])


macro("pyLoopFour", pct(py("loop")))
macro("pyLoopTwo", pct(py("loop", 2048)))
macro("pyMrhFour", pct(py("mixed_random_hot")))
macro("pyMrhTwo", pct(py("mixed_random_hot", 2048)))
macro("pyMixedFour", pct(py("mixed")))
macro("pyMixedShortTwo", pct(py("mixed_short", 2048)))
macro("pyMixedRevEight", neg(pct(py("mixed_reverse", 8192))))
macro("pyMixedRevEightMag", pct(-py("mixed_reverse", 8192)))
macro("pyMixedRevSixteen", neg(pct(py("mixed_reverse", 16384))))
macro("pyLoopLruMR", pct(py("loop", p="LRU", key="miss_rate"), 0))
macro("pyLoopSmartMR", pct(py("loop", key="miss_rate")))
macro("pyMixedDOne", pct(py("mixed", d=1)))
macro("pyMixedDEight", pct(py("mixed", d=8)))
macro("pyRevOvr", str(int(py("reversing", key="spatial_overrides"))))

# gem5 parameter sweeps
SENS = read("main_gem5_sensitivity.csv") + read("main_gem5_sensitivity_extended.csv")
S = {(r["workload"], int(r["capacity_kib"]), int(r["confidence"]), int(r["distance"]), int(r["entries"])): r for r in SENS}
assert len(S) == 56
macro("sensRuns", str(len(SENS)))
macro("distMixedThirtyTwo", f"{float(S['mixed', 4, 3, 32, 16]['speedup']):.3f}")
macro("distLoopThirtyTwo", f"{float(S['loop', 4, 3, 32, 16]['speedup']):.3f}")
macro("distRevFourThirtyTwo", f"{float(S['reverse', 4, 3, 32, 16]['speedup']):.3f}")
macro("distRevEightSixtyFour", f"{float(S['reverse', 8, 3, 64, 16]['speedup']):.3f}")
# confidence and table size: report the max spread across the sweep
spread_c = max(abs(float(S[w, k, c, 4, 16]["speedup"]) - float(S[w, k, 3, 4, 16]["speedup"]))
               for w, k in [("mixed", 4), ("loop", 4), ("reverse", 4), ("reverse", 8)] for c in (2, 3, 5))
spread_e = max(abs(float(S[w, k, 3, 4, e]["speedup"]) - float(S[w, k, 3, 4, 16]["speedup"]))
               for w, k in [("mixed", 4), ("loop", 4), ("reverse", 4), ("reverse", 8)] for e in (2, 4, 8, 16, 32))
macro("confSpread", f"{spread_c:.4f}")
macro("entrySpread", f"{spread_e:.4f}")

# Dead-line diagnostic
DL = {(int(r["size_kib"]), r["trace"], int(r["dead_lines_per_set"])): r for r in read("dead_line_diagnostic.csv")}
for (k, t, d), r in DL.items():
    tag = {4: "Four", 8: "Eight"}[k] + {"reversing": "Rev", "forward_rescan": "Fwd"}[t] + ["Zero", "One", "Two"][d]
    macro(f"dlLru{tag}", f"{int(r['lru_misses']):,}".replace(",", "{,}"))
    macro(f"dlSmart{tag}", f"{int(r['smar_misses']):,}".replace(",", "{,}"))

# Storage model.  (a) the estimate used in the project repository
# (plot_sensitivity.py): 49 b/line (48-b PC + owned) and 166 b/tracker entry
# (48-b PC, 42-b frontier, 8-b stride, 3-b confidence, 64-b timestamp, valid).
# (b) a compact encoding we did NOT evaluate (see paper): per line a 4-b
# tracker index + owned bit; per entry 16-b partial PC tag, 42-b frontier,
# 8-b stride, 3-b confidence, 8-b relative age, valid = 78 b.
def storage(kib, line_bits, entry_bits, entries=16):
    lines = kib * 1024 // 64
    return (lines * line_bits + entries * entry_bits) / 8


for kib in (4, 32):
    t = {4: "Four", 32: "ThirtyTwo"}[kib]
    a, b = storage(kib, 49, 166), storage(kib, 5, 78)
    macro(f"stRepo{t}", f"{a:,.0f}".replace(",", "{,}"))
    macro(f"stRepoPct{t}", f"{100 * a / (kib * 1024):.1f}\\%")
    macro(f"stCompact{t}", f"{b:,.0f}".replace(",", "{,}"))
    macro(f"stCompactPct{t}", f"{100 * b / (kib * 1024):.1f}\\%")
    macro(f"stSrrip{t}", f"{kib * 1024 // 64 * 2 / 8:,.0f}".replace(",", "{,}"))
macro("stRepoTwoEntryRed", pct(1 - storage(4, 49, 166, 2) / storage(4, 49, 166, 16)))

# --------------------------------------------------------------------------
# Figure: Python reference model heatmap
# --------------------------------------------------------------------------
py_order = ["loop", "mixed_random_hot", "mixed_short", "interleaved", "mixed", "mixed_stride",
            "mixed_reverse", "phase_reuse", "reversing", "sequential", "strided", "random"]
py_labels = {"sequential": "Sequential scan", "strided": "Stride-4 scan", "random": "Random",
             "loop": "Cyclic loop", "reversing": "Reversing sweep", "mixed": "Seq. hot + scan",
             "mixed_stride": "Seq. hot + stride-4 scan", "mixed_reverse": "Seq. hot + rev. scan",
             "mixed_short": "Seq. hot + short scan", "mixed_random_hot": "Shuffled hot + scan",
             "phase_reuse": "Phase reuse", "interleaved": "Interleaved fwd/rev"}
sizes = [2048, 4096, 8192, 16384]
M = np.array([[100 * py(w, s) for s in sizes] for w in py_order])
div = LinearSegmentedColormap.from_list("div", ["#c0272d", "#ec4647", "#f3a9a9", "#efefef",
                                                 "#9dc8f7", "#338ced", "#1757ac"])
fig, ax = plt.subplots(figsize=(COL_W, 2.55))
im = ax.imshow(M, cmap=div, norm=TwoSlopeNorm(vcenter=0, vmin=-60, vmax=60), aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M[i, j]
        txt = "0" if abs(v) < 0.05 else f"{v:+.1f}"
        ax.text(j, i, txt, ha="center", va="center", fontsize=6,
                color="white" if abs(v) > 35 else INK)
ax.set_xticks(range(4), ["2 KiB", "4 KiB", "8 KiB", "16 KiB"])
ax.set_yticks(range(len(py_order)), [py_labels[w] for w in py_order])
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.set_xticks(np.arange(-.5, 4), minor=True)
ax.set_yticks(np.arange(-.5, len(py_order)), minor=True)
ax.grid(which="minor", color="white", linewidth=1.2)
ax.tick_params(which="minor", length=0)
ax.xaxis.tick_top()
cb = fig.colorbar(im, ax=ax, fraction=.05, pad=.03)
cb.set_label("Miss reduction vs. LRU (%)", fontsize=6.5)
cb.ax.tick_params(labelsize=6, length=2)
cb.outline.set_visible(False)
save(fig, "fig_python_heatmap")

# --------------------------------------------------------------------------
# Figure: gem5 speedup at 4 KiB, nine workloads, five configurations
# --------------------------------------------------------------------------
order = ["mixed", "loop", "matmul", "scan", "random", "stencil", "spmv", "bfs", "reverse"]
plot_cfg = ["srrip", "smar", "stride_lru", "stride_smar"]
fig, ax = plt.subplots(figsize=(TXT_W, 1.42))
n = len(plot_cfg)
w_bar = .19
x = np.arange(len(order) + 1)
for i, p in enumerate(plot_cfg):
    lab, col, hat = CONFIGS[p]
    vals = [g(w, 4, p, "speedup") for w in order]
    allp = [(ww, kk) for ww, kk in PAIRS]
    vals.append(gm[p])
    xs = x + (i - (n - 1) / 2) * w_bar
    ax.bar(xs, vals, w_bar * .92, color=col, edgecolor=EDGE, linewidth=.4,
           hatch=HATCH if hat else None, label=lab, zorder=3)
    if p in ("smar", "stride_smar"):
        for xx, v in zip(xs, vals):
            ax.text(xx, max(v, 1.0) + .03, f"{v:.2f}", ha="center", va="bottom", fontsize=5,
                    rotation=90, color=INK)
ax.axhline(1, color=INK, lw=.7, ls="--", zorder=4)
ax.text(len(order) + .62, 1.0, "LRU", va="center", ha="left", fontsize=6, color=INK)
ax.axvline(len(order) - .5, color="#9c9c9c", lw=.5)
ax.set_xticks(x, [WL_NAMES[w] for w in order] + [f"Geomean\n({len(PAIRS)} pairs)"])
ax.set_xlim(-.55, len(order) + .55)
ax.set_ylim(0, 2.65)
ax.set_ylabel("Speedup over LRU")
ax.yaxis.grid(True, color=GRID, lw=.5, zorder=0)
ax.legend(ncols=4, loc="upper left", bbox_to_anchor=(0, 1.2), handlelength=1.6, columnspacing=1.2)
save(fig, "fig_speedup_4k")

# --------------------------------------------------------------------------
# Figure: capacity sensitivity (small multiples, synthetic workloads)
# --------------------------------------------------------------------------
fig, axs = plt.subplots(2, 3, figsize=(COL_W, 2.2), sharex=True)
caps = [2, 4, 8, 16]
for ax, w in zip(axs.flat, ["mixed", "loop", "reverse", "scan", "random", "stencil"]):
    a = [g(w, k, "smar", "speedup") for k in caps]
    b = [g(w, k, "stride_smar", "speedup_vs_stride_lru") for k in caps]
    ax.axhline(1, color="#9c9c9c", lw=.6, ls="--")
    ax.plot(range(4), a, color=C_SMART, marker="o", ms=3, lw=1.1, label=f"{SYS} / LRU")
    ax.plot(range(4), b, color=C_SMART, marker="s", ms=3, lw=1.1, ls=":", mfc="white",
            label=f"Stride+{SYS} / Stride+LRU")
    ax.set_title(WL_NAMES[w], pad=2)
    ax.set_xticks(range(4), ["2", "4", "8", "16"])
    ax.set_ylim(.6, 1.45)
    ax.set_yticks([.6, .8, 1, 1.2, 1.4])
    ax.yaxis.grid(True, color=GRID, lw=.4)
for ax in axs[1]:
    ax.set_xlabel("L1D capacity (KiB)")
for ax in axs[:, 0]:
    ax.set_ylabel("Speedup")
for ax in axs[:, 1:].flat:
    ax.tick_params(labelleft=False)
h, lab = axs[0, 0].get_legend_handles_labels()
fig.legend(h, lab, loc="upper center", ncols=2, bbox_to_anchor=(.5, 1.06))
fig.tight_layout(h_pad=.4, w_pad=.3)
save(fig, "fig_capacity")

# --------------------------------------------------------------------------
# Figure: frontier distance sweep
# --------------------------------------------------------------------------
D = [2, 4, 8, 16, 32, 64, 96, 128]
cases = [("mixed", 4, "Mixed, 4 KiB", "o", "-"), ("loop", 4, "Loop, 4 KiB", "s", "-"),
         ("reverse", 4, "Reverse, 4 KiB", "D", "--"), ("reverse", 8, "Reverse, 8 KiB", "^", "--")]
cols = [C_SMART, C_SRRIP, C_LRU, "#6a4ce2"]
fig, ax = plt.subplots(figsize=(COL_W, 1.42))
ax.axhline(1, color="#9c9c9c", lw=.6, ls="--")
for (w, k, lab, m, ls), c in zip(cases, cols):
    ax.plot(range(len(D)), [float(S[w, k, 3, d, 16]["speedup"]) for d in D], marker=m, ms=3.5,
            color=c, ls=ls, lw=1.1, label=lab)
for xv, lab in ((D.index(16), "16 sets\n(4 KiB)"), (D.index(32), "32 sets\n(8 KiB)")):
    ax.axvline(xv, color="#9c9c9c", lw=.5, ls=":")
    ax.text(xv - .08, .875, lab, fontsize=5.3, color=MUTED, va="bottom", ha="right")
ax.set_xticks(range(len(D)), D)
ax.set_xlabel("Frontier distance threshold $D$ (strides)")
ax.set_ylabel("Speedup over LRU")
ax.set_ylim(.6, 1.45)
ax.yaxis.grid(True, color=GRID, lw=.4)
ax.legend(ncols=4, loc="lower left", bbox_to_anchor=(-.12, 1.0), handlelength=1.8, columnspacing=.8, fontsize=5.6)
save(fig, "fig_distance")

# --------------------------------------------------------------------------
# Figure: memory read requests with the stride prefetcher
# --------------------------------------------------------------------------
pcases = [("mixed", 4), ("loop", 4), ("matmul", 4), ("reverse", 4), ("reverse", 8)]
fig, ax = plt.subplots(figsize=(COL_W, 1.38))
yl = []
for j, (w, k) in enumerate(pcases):
    base = g(w, k, "stride_lru", "demand_mshr_misses") + g(w, k, "stride_lru", "pf_issued")
    for i, p in enumerate(["stride_lru", "stride_smar"]):
        y = j * 1.0 + (i - .5) * .38
        dm = g(w, k, p, "demand_mshr_misses") / base
        pf = g(w, k, p, "pf_issued") / base
        _, col, _ = CONFIGS[p]
        ax.barh(y, dm, .34, color=col, edgecolor=EDGE, lw=.4, zorder=3)
        ax.barh(y, pf, .34, left=dm, color=col, alpha=.45, edgecolor=EDGE, lw=.4, hatch=HATCH, zorder=3)
        ax.text(dm + pf + .05, y, f"{dm + pf:.2f}", va="center", fontsize=5.5)
    yl.append(f"{WL_NAMES[w]}, {k} KiB")
ax.set_yticks(range(len(pcases)), yl)
ax.invert_yaxis()
ax.axvline(1, color="#9c9c9c", lw=.5, ls="--", zorder=1)
ax.set_xlabel("Memory read requests, normalized to Stride+LRU")
ax.set_xlim(0, 6.6)
ax.xaxis.grid(True, color=GRID, lw=.4, zorder=0)
legend = [Patch(facecolor=C_LRU, edgecolor=EDGE, lw=.4, label="Stride+LRU"),
          Patch(facecolor=C_SMART, edgecolor=EDGE, lw=.4, label=f"Stride+{SYS}"),
          Patch(facecolor="#bbbbbb", edgecolor=EDGE, lw=.4, label="Demand (MSHR miss)"),
          Patch(facecolor="#dddddd", edgecolor=EDGE, lw=.4, hatch=HATCH, label="Prefetch issued")]
ax.legend(handles=legend, ncols=2, loc="lower left", bbox_to_anchor=(-.02, 1.0), fontsize=5.8)
save(fig, "fig_prefetch_requests")

# --------------------------------------------------------------------------
# Table: per-workload gem5 results
# --------------------------------------------------------------------------
rows_tex = []
for w, k in [(w, 4) for w in order] + [(w, 32) for w in ALGO]:
    lm = 100 * g(w, k, "lru", "miss_rate")
    red = 100 * g(w, k, "smar", "relative_miss_reduction")
    fs = g(w, k, "smar", "full_set_selections")
    ov = 100 * g(w, k, "smar", "overrides") / fs if fs else 0
    cells = [f"{WL_NAMES[w]}", f"{k}", f"{lm:.1f}", f"{100 * g(w, k, 'smar', 'miss_rate'):.1f}",
             neg(f"{red:+.1f}") if abs(red) >= .05 else "0.0", f"{ov:.0f}",
             f"{g(w, k, 'srrip', 'speedup'):.2f}", f"{g(w, k, 'smar', 'speedup'):.2f}",
             f"{g(w, k, 'stride_lru', 'speedup'):.2f}", f"{g(w, k, 'stride_smar', 'speedup'):.2f}",
             f"{g(w, k, 'stride_smar', 'speedup_vs_stride_lru'):.2f}"]
    for idx in (7, 10):
        v = float(cells[idx])
        if v >= 1.005:
            cells[idx] = f"\\textbf{{{cells[idx]}}}"
        elif v <= 0.995:
            cells[idx] = f"\\textit{{{cells[idx]}}}"
    rows_tex.append(" & ".join(cells) + r" \\")
    if (w, k) == ("reverse", 4):
        rows_tex.append(r"\midrule")
(GEN / "tab_results.tex").write_text("\n".join(rows_tex) + "\n")

# --------------------------------------------------------------------------
# Numbers
# --------------------------------------------------------------------------
with open(GEN / "numbers.tex", "w") as f:
    f.write("% Auto-generated by paper/scripts/make_figures.py -- do not edit by hand.\n")
    for k in sorted(macros):
        f.write(f"\\newcommand{{\\{k}}}{{{macros[k]}\\xspace}}\n")
print(f"wrote {len(macros)} macros; geomean SMART/LRU={gm['smar']:.4f}, "
      f"Stride+SMART/Stride+LRU={gm_vs_slru:.4f}, rerun max dev={max(dev):.4f}")
