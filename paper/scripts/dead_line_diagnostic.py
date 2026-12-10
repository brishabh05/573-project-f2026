#!/usr/bin/env python3
"""Supplementary diagnostic (added while writing the paper; NOT part of the
original project evaluation).

Question: why does the reversing workload regress badly in gem5 while the
Python reference model shows no change for its 'reversing' trace?

Hypothesis: SMAR's eligibility test has absolute priority over recency.  A
resident line with no confident owner (e.g., data touched once by unrelated
instructions before the kernel) is never chosen while any frontier-eligible
line exists, so it stays resident and removes a way from the stream.  Under
LRU such a line ages out after one eviction.

Method: the unmodified reference model (smar_project/python/smar.py) with
k "dead" lines per set touched once, in shuffled order by several PCs,
before (a) the reversing sweep used in the paper and (b) a forward-only
re-scan with an identical footprint.

Usage: python3 paper/scripts/dead_line_diagnostic.py
"""
import csv
import random
import subprocess
import sys
from pathlib import Path

REPO = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
sys.path.insert(0, str(REPO / "smar_project" / "python"))
from smar import Access, Config, simulate  # noqa: E402


def trace(dead_lines, kind, seed=1):
    rng = random.Random(seed)
    blocks = list(range(dead_lines))
    rng.shuffle(blocks)
    out = [Access(f"init{b % 7}", (100000 + b) * 64) for b in blocks]
    for _ in range(40):
        for b in range(96):
            out.append(Access("sweep", b * 64))
        back = range(94, -1, -1) if kind == "reversing" else range(95)
        for b in back:
            out.append(Access("sweep", b * 64))
    return out


def main():
    rows = []
    for size in (4096, 8192):
        sets = size // (4 * 64)
        for kind in ("reversing", "forward_rescan"):
            for per_set in (0, 1, 2):
                cfg = Config(size=size)
                t = trace(per_set * sets, kind)
                lru = simulate(t, cfg, "LRU")
                smar = simulate(t, cfg, "SMAR")
                rows.append(dict(size_kib=size // 1024, trace=kind, dead_lines_per_set=per_set,
                                 accesses=len(t), lru_misses=lru["misses"], smar_misses=smar["misses"],
                                 smar_overrides=smar["spatial_overrides"]))
                print(rows[-1])
    out = REPO / "paper" / "data" / "dead_line_diagnostic.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", out)


if __name__ == "__main__":
    main()
