#!/usr/bin/env python3
"""Snapshot every measurement the paper uses into paper/data/.

Sources (nothing is modified in either place):
  * commit 3b49cac (main before the prefetcher merge):
      smar_project/results/processed/metrics/*.csv
      - Python reference-model sweep, gem5 sensitivity sweeps, ablation, and
        the original three-policy gem5 matrix.
  * commit 05198a1 (stride-prefetcher work, merged into main as 914a85f):
      smar_project/results/raw/reproduced_{matrix,algorithms,smoke}/
      - A complete re-run of the gem5 matrix with five configurations
        (LRU, SRRIP, SMAR, Stride+LRU, Stride+SMAR).  Prefetcher statistics are
        read directly from each run's stats.txt.

The paper's headline gem5 comparisons use the re-run (single consistent
dataset with all five configurations).  The original matrix is kept for a
run-to-run consistency check (see check_consistency in make_figures.py).

Usage (from the repository root or anywhere inside it):
    python3 paper/scripts/import_data.py
"""
import csv
import subprocess
from pathlib import Path

REPO = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
OUT = REPO / "paper" / "data"
# Both inputs are pinned to commits so that later changes to main (for example
# the prefetcher merge, which replaced the processed CSVs) do not alter the data.
BRANCH = "05198a1"
MAIN_COMMIT = "3b49cac"
MAIN_METRICS = "smar_project/results/processed/metrics"

PF_KEYS = {
    "pf_issued": "system.dcache.prefetcher.pfIssued",
    "pf_useful": "system.dcache.prefetcher.pfUseful",
    "pf_unused": "system.dcache.prefetcher.pfUnused",
    "pf_late": "system.dcache.prefetcher.pfLate",
    "pf_accuracy": "system.dcache.prefetcher.accuracy",
    "pf_coverage": "system.dcache.prefetcher.coverage",
}
CACHE_KEYS = {
    "demand_mshr_hits": "system.dcache.demandMshrHits::total",
    "demand_mshr_misses": "system.dcache.demandMshrMisses::total",
    "writebacks": "system.dcache.writebacks::total",
}


def git_show(path, rev=BRANCH):
    return subprocess.check_output(["git", "-C", str(REPO), "show", f"{rev}:{path}"], text=True)


def parse_stats(text):
    stats = {}
    for line in text.splitlines():
        f = line.split()
        if len(f) > 1:
            try:
                stats[f[0]] = float(f[1])
            except ValueError:
                pass
    return stats


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "--short", BRANCH], text=True).strip()

    # 1. Original processed metrics (copied verbatim).
    for name in ["python_metrics.csv", "gem5_matrix.csv", "gem5_algorithms.csv", "gem5_ablation.csv",
                 "gem5_sensitivity.csv", "gem5_sensitivity_extended.csv"]:
        (OUT / f"main_{name}").write_text(git_show(f"{MAIN_METRICS}/{name}", MAIN_COMMIT))

    # 2. Five-configuration re-run from the stride-prefetcher branch, augmented
    #    with per-run cache/prefetcher statistics from stats.txt.
    for group in ["matrix", "algorithms", "smoke"]:
        base = f"smar_project/results/raw/reproduced_{group}"
        rows = list(csv.DictReader(git_show(f"{base}/metrics.csv").splitlines()))
        for r in rows:
            run = f"{r['workload']}_{r['capacity_kib']}KiB_{r['policy']}"
            st = parse_stats(git_show(f"{base}/{run}/stats.txt"))
            for k, key in {**CACHE_KEYS, **PF_KEYS}.items():
                r[k] = st.get(key, "")
            r["source"] = f"{commit}:{base}/{run}"
        with open(OUT / f"stride_{group}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"stride_{group}.csv: {len(rows)} rows")

    # 3. Record the prefetcher configuration actually simulated.
    cfg = git_show("smar_project/results/raw/reproduced_matrix/mixed_4KiB_stride_lru/config.ini")
    block = cfg.split("[system.dcache.prefetcher]")[1].split("\n\n")[0]
    (OUT / "stride_prefetcher_config.ini").write_text("[system.dcache.prefetcher]" + block + "\n")
    (OUT / "PROVENANCE.txt").write_text(
        f"main_*.csv   <- {MAIN_METRICS} at commit {MAIN_COMMIT}\n"
        f"stride_*.csv <- commit {commit}, results/raw/reproduced_*/metrics.csv\n"
        f"                plus demand-MSHR and prefetcher counters parsed from each run's stats.txt\n"
        "dead_line_diagnostic.csv <- paper/scripts/dead_line_diagnostic.py (Python reference model)\n")
    print("done")


if __name__ == "__main__":
    main()
