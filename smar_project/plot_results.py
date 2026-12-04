from pathlib import Path
import csv
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.ticker import PercentFormatter

# --------------------------------------------------
# Configuration
# --------------------------------------------------

OUT = Path("results")

with (OUT / "metrics.csv").open() as f:
    rows = list(csv.DictReader(f))

LRU = "#8998A7"
SMAR = "#087E8B"
BLUE = "#3268A8"
ORANGE = "#C2532D"
INK = "#182C3A"
GRID = "#DFE5EA"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 17,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.labelcolor": INK,
    "text.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.axisbelow": True,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "legend.frameon": False,
    "pdf.fonttype": 42,
})

LABELS = {
    "sequential": "Sequential Scan",
    "strided": "Stride-4 Scan",
    "random": "Random",
    "loop": "Cyclic Loop",
    "reversing": "Reversing Sweep",
    "mixed": "Mixed Sequential Hot",
    "mixed_stride": "Mixed Stride-4",
    "mixed_reverse": "Mixed Reversing",
    "mixed_short": "Mixed Short Scan",
    "mixed_random_hot": "Mixed Random Hot",
    "phase_reuse": "Phase Reuse",
    "interleaved": "Interleaved Streams",
}

names = list(LABELS)
labels = list(LABELS.values())


def get(policy, workload, size=4096,
        confidence=3, distance=4):
    return next(
        r for r in rows
        if r["policy"] == policy
        and r["workload"] == workload
        and int(r["size"]) == size
        and int(r["confidence"]) == confidence
        and int(r["distance"]) == distance
    )


def reduction(workload, size=4096,
              confidence=3, distance=4):
    lru = float(get(
        "LRU", workload, size,
        confidence, distance
    )["misses"])

    smar = float(get(
        "SMAR", workload, size,
        confidence, distance
    )["misses"])

    return 100 * (lru - smar) / max(lru, 1)


def save(fig, name):
    fig.savefig(
        OUT / f"{name}.png",
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )
    fig.savefig(
        OUT / f"{name}.pdf",
        bbox_inches="tight"
    )
    plt.close(fig)
    print(f"Generated {name}")


def style(ax):
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.tick_params(length=0, pad=6)


# --------------------------------------------------
# Figure 1: Cache Miss Rates
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(10, 7))

y = np.arange(len(names))
height = 0.32

lru = [
    100 * float(get("LRU", n)["miss_rate"])
    for n in names
]

smar = [
    100 * float(get("SMAR", n)["miss_rate"])
    for n in names
]

ax.barh(y - height / 2, lru, height,
        label="LRU", color=LRU)

ax.barh(y + height / 2, smar, height,
        label="SMAR", color=SMAR)

for i, (l, s) in enumerate(zip(lru, smar)):
    ax.text(l + 1, i - height / 2,
            f"{l:.1f}%", va="center", fontsize=9)

    ax.text(s + 1, i + height / 2,
            f"{s:.1f}%", va="center",
            fontsize=9, color=SMAR,
            fontweight="bold")

ax.set_yticks(y, labels)
ax.invert_yaxis()
ax.set_xlim(0, 112)
ax.set_xticks(range(0, 101, 20))
ax.xaxis.set_major_formatter(PercentFormatter(100))

ax.set_xlabel("Cache Miss Rate")
ax.set_title("LRU vs. SMAR — Cache Miss Rate", loc="left")

ax.legend(loc="lower right", bbox_to_anchor=(1, 1.01),
          ncol=2)

style(ax)
save(fig, "miss_rates")


# --------------------------------------------------
# Figure 2: Capacity Sensitivity
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(10, 5.5))

sizes = [2048, 4096, 8192, 16384]
x = np.arange(len(sizes))

ax.axhspan(0, 65, color="#E9F6F5", alpha=0.7)
ax.axhspan(-22, 0, color="#FCEDE8", alpha=0.8)

workloads = [
    ("loop", SMAR, "o"),
    ("mixed_random_hot", BLUE, "s"),
    ("mixed_reverse", ORANGE, "D"),
    ("random", LRU, "x"),
]

for name, color, marker in workloads:

    values = [reduction(name, s) for s in sizes]

    ax.plot(
        x, values,
        color=color,
        marker=marker,
        linewidth=2.5,
        markersize=7,
        label=LABELS[name]
    )

    for j, value in enumerate(values):

        if abs(value) > 0.1:
            ax.annotate(
                f"{value:+.2f}%",
                (j, value),
                xytext=(0, 10 if value > 0 else -15),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                color=color,
                fontweight="bold"
            )

ax.axhline(0, color="#506575", linewidth=1.2)

ax.set_xticks(x, ["2 KiB", "4 KiB", "8 KiB", "16 KiB"])
ax.set_ylim(-22, 68)

ax.yaxis.set_major_formatter(PercentFormatter(100))

ax.set_xlabel("Cache Capacity")
ax.set_ylabel("Relative Miss Reduction")
ax.set_title("SMAR Capacity Sensitivity", loc="left")

ax.legend(
    loc="lower left",
    bbox_to_anchor=(0, 1.01),
    ncol=4,
    fontsize=9
)

ax.grid(axis="y", color=GRID)
ax.tick_params(length=0)

save(fig, "capacity_sweep")


# --------------------------------------------------
# Helper: Heatmaps
# --------------------------------------------------

def heatmap(data, columns, title, filename):

    fig, ax = plt.subplots(figsize=(11, 7))

    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "smar", [ORANGE, "#F5F7F8", SMAR]
    )

    norm = TwoSlopeNorm(
        vmin=-60,
        vcenter=0,
        vmax=60
    )

    image = ax.imshow(
        data,
        cmap=cmap,
        norm=norm,
        aspect="auto"
    )

    ax.set_xticks(range(len(columns)), columns)
    ax.set_yticks(range(len(labels)), labels)

    for i in range(data.shape[0]):
        for j in range(data.shape[1]):

            value = data[i, j]

            ax.text(
                j, i,
                f"{value:.1f}" if value == 0
                else f"{value:+.1f}",
                ha="center",
                va="center",
                fontsize=10,
                color="white" if abs(value) > 35 else INK
            )

    ax.set_title(title, loc="left", pad=16)

    ax.tick_params(length=0)

    cbar = fig.colorbar(image, ax=ax, pad=0.025)
    cbar.set_label("Relative Miss Reduction (%)")

    save(fig, filename)


# --------------------------------------------------
# Figure 3: Full Capacity Heatmap
# --------------------------------------------------

capacity_data = np.array([
    [reduction(n, s) for s in sizes]
    for n in names
])

heatmap(
    capacity_data,
    ["2 KiB", "4 KiB", "8 KiB", "16 KiB"],
    "Miss Reduction Across Cache Capacities",
    "capacity_heatmap"
)


# --------------------------------------------------
# Figure 4: Parameter Sensitivity
# --------------------------------------------------

parameters = [
    (c, d)
    for c in [2, 3, 4]
    for d in [1, 4, 8]
]

parameter_data = np.array([
    [
        reduction(n, 4096, c, d)
        for c, d in parameters
    ]
    for n in names
])

parameter_labels = [
    f"C={c}\nD={d}"
    for c, d in parameters
]

heatmap(
    parameter_data,
    parameter_labels,
    "Confidence and Frontier Distance Sensitivity",
    "parameter_sensitivity"
)


# --------------------------------------------------
# Figure 5: Eviction Analysis
# --------------------------------------------------

fig, (ax1, ax2) = plt.subplots(
    1, 2,
    figsize=(13, 7),
    sharey=True
)

for policy, offset, color in [
    ("LRU", -0.16, LRU),
    ("SMAR", 0.16, SMAR)
]:

    values = []

    for n in names:
        r = get(policy, n)

        values.append(
            1000 * float(r["reused_within_128"])
            / float(r["accesses"])
        )

    ax1.barh(
        y + offset, values, 0.29,
        label=policy, color=color
    )

ax1.set_yticks(y, labels)
ax1.invert_yaxis()

ax1.set_title("Near-Term Reuse Evictions", fontsize=13)
ax1.set_xlabel("Reused Evictions per 1,000 Accesses")
ax1.legend()

overrides = []

for n in names:
    r = get("SMAR", n)

    overrides.append(
        100 * float(r["spatial_overrides"])
        / max(float(r["evictions"]), 1)
    )

ax2.barh(y, overrides, 0.45, color=SMAR)

for i, v in enumerate(overrides):
    ax2.text(
        v + 1, i,
        f"{v:.1f}%",
        va="center",
        fontsize=9
    )

ax2.set_xlim(0, 110)
ax2.xaxis.set_major_formatter(PercentFormatter(100))
ax2.set_title("Spatial Override Frequency", fontsize=13)
ax2.set_xlabel("Share of SMAR Evictions")

style(ax1)
style(ax2)

fig.suptitle(
    "SMAR Eviction Behavior",
    fontsize=18,
    fontweight="bold"
)

fig.tight_layout()
save(fig, "eviction_analysis")


# --------------------------------------------------
# Figure 6: Read-Fill Memory Traffic
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(10, 7))

lru_traffic = [
    float(get("LRU", n)["read_fill_bytes"]) / 1024
    for n in names
]

smar_traffic = [
    float(get("SMAR", n)["read_fill_bytes"]) / 1024
    for n in names
]

ax.barh(y - height / 2, lru_traffic, height,
        color=LRU, label="LRU")

ax.barh(y + height / 2, smar_traffic, height,
        color=SMAR, label="SMAR")

ax.set_yticks(y, labels)
ax.invert_yaxis()

ax.set_xlabel("Read-Fill Traffic (KiB)")
ax.set_title("LRU vs. SMAR — Memory Traffic", loc="left")

ax.legend(
    loc="lower right",
    bbox_to_anchor=(1, 1.01),
    ncol=2
)

style(ax)
save(fig, "read_fill_traffic")

print("\nAll six figures generated successfully.")