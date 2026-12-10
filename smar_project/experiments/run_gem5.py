#!/usr/bin/env python3
"""Run matched timing experiments, preserve raw outputs and summarize stats."""
import argparse
import csv
import re
import subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--gem5", default="/root/gem5/build/X86/gem5.opt")
p.add_argument("--mode", choices=("smoke","full"), default="smoke")
p.add_argument("--out", default="results/raw/gem5_native")
a = p.parse_args()
root = Path(__file__).resolve().parents[1]
out = Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)
cases = ["mixed"] if a.mode == "smoke" else [
    "mixed","scan","loop","random","reverse","stencil"]
sizes = [4] if a.mode == "smoke" else [2,4,8,16]
policies = ["lru","smar","srrip","stride_lru","stride_smar","ablation"] if a.mode == "smoke" else [
    "lru","smar","srrip","stride_lru","stride_smar"]
rows = []
for workload in cases:
    for size in sizes:
        group = []
        for policy in policies:
            dest = out / f"{workload}_{size}KiB_{policy}"
            dest.mkdir(exist_ok=True)
            binary = root / "benchmarks" / ("benchmark" if workload=="mixed" else "benchmark_suite")
            cmd = [a.gem5, "--outdir="+str(dest), str(root/"gem5"/"gem5_smar.py"),
                   str(binary), "--policy", policy, "--size", f"{size}KiB"]
            if workload != "mixed":
                cmd += ["--workload", workload]
            print("RUN", workload, size, policy, flush=True)
            r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            (dest/"run.log").write_text(r.stdout)
            (dest/"command.txt").write_text(" ".join(cmd)+"\n")
            if r.returncode or "exiting with last active thread context" not in r.stdout:
                raise RuntimeError(f"Run failed: {dest}/run.log\n{r.stdout[-2500:]}")
            check = re.search(r"checksum=(\d+)", r.stdout)
            if not check:
                raise RuntimeError(f"No benchmark checksum: {dest}/run.log")
            stats = {}
            for line in (dest/"stats.txt").read_text().splitlines():
                f = line.split()
                if len(f)>1:
                    try: stats[f[0]]=float(f[1])
                    except ValueError: pass
            def n(key): return int(stats[key])
            def smar_stat(name):
                matches = [v for k,v in stats.items() if "dcache" in k and k.endswith("."+name)]
                if policy in ("smar","stride_smar","ablation"):
                    if len(matches)!=1:
                        raise RuntimeError(f"Missing/ambiguous SMAR stat {name}: {dest}/stats.txt")
                    return int(matches[0])
                return ""
            hits=n("system.dcache.demandHits::total")
            misses=n("system.dcache.demandMisses::total")
            cycles=n("system.cpu.numCycles")
            inst=n("simInsts")
            row=dict(workload=workload,capacity_kib=size,ways=4,policy=policy,
                checksum=check.group(1),instructions=inst,cycles=cycles,
                ipc=inst/cycles,hits=hits,misses=misses,
                miss_rate=misses/(hits+misses),
                ticks=n("simTicks"),
                demand_lookup_attempts=smar_stat("demandAccesses"),
                observations_with_pc=smar_stat("observedWithPC"),
                owned_fills=smar_stat("ownedFills"),
                full_set_selections=smar_stat("fullSetSelections"),
                frontier_selections=smar_stat("frontierSelections"),
                overrides=smar_stat("spatialOverrides"))
            if policy in ("smar","stride_smar","ablation") and row["observations_with_pc"]==0:
                raise RuntimeError("No PC information observed; check native integration")
            group.append(row)
            print(f"  miss rate={row['miss_rate']:.2%}, cycles={cycles:,}, overrides={row['overrides']}",flush=True)
        baseline=next(row for row in group if row["policy"]=="lru")
        stride_baseline=next((row for row in group if row["policy"]=="stride_lru"),None)
        for row in group:
            if row["checksum"]!=baseline["checksum"] or row["instructions"]!=baseline["instructions"]:
                raise RuntimeError(f"Unmatched execution for {workload} {size} {row['policy']}: {row}")
            if row["policy"]=="ablation" and any(row[k]!=baseline[k] for k in ("hits","misses","cycles")):
                raise RuntimeError(f"LRU ablation differs from LRU: {row}")
            row["relative_miss_reduction"]=(baseline["misses"]-row["misses"])/baseline["misses"]
            row["speedup"]=baseline["cycles"]/row["cycles"]
            row["relative_miss_reduction_vs_stride_lru"]=(stride_baseline["misses"]-row["misses"])/stride_baseline["misses"] if stride_baseline else ""
            row["speedup_vs_stride_lru"]=stride_baseline["cycles"]/row["cycles"] if stride_baseline else ""
            rows.append(row)
        with (out/"metrics.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
print(f"Completed {len(rows)} runs: {out/'metrics.csv'}")
