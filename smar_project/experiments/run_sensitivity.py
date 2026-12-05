import csv
import subprocess
from pathlib import Path

gem5 = "/root/gem5/build/X86/gem5.opt"
out = Path("results/raw/gem5_sensitivity").resolve()
out.mkdir(parents=True, exist_ok=True)

with open("results/raw/gem5_matrix/metrics.csv") as f:
    baseline = {
        (r["workload"], int(r["capacity_kib"])): r
        for r in csv.DictReader(f)
        if r["policy"] == "lru"
    }

# Confidence, frontier distance, tracker entries
configs = [
    (3, 4, 16),
    (2, 4, 16),
    (5, 4, 16),
    (3, 2, 16),
    (3, 8, 16),
    (3, 16, 16),
    (3, 4, 8),
    (3, 4, 32),
]

cases = [
    ("mixed", 4),
    ("loop", 4),
    ("reverse", 4),
    ("reverse", 8),
]

rows = []

for workload, size in cases:
    for confidence, distance, entries in configs:

        name = (
            f"{workload}_{size}k"
            f"_c{confidence}_d{distance}_e{entries}"
        )
        dest = out / name
        dest.mkdir(exist_ok=True)

        binary = "benchmark" if workload == "mixed" else "benchmark_suite"

        cmd = [
            gem5,
            f"--outdir={dest}",
            "gem5/gem5_smar.py",
            str((Path("benchmarks") / binary).resolve()),
            "--policy", "smar",
            "--size", f"{size}KiB",
            "--confidence", str(confidence),
            "--distance", str(distance),
            "--entries", str(entries),
        ]

        if workload != "mixed":
            cmd += ["--workload", workload]

        print("RUN", name, flush=True)

        result = subprocess.run(
            cmd, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True
        )

        (dest / "run.log").write_text(result.stdout)
        (dest / "command.txt").write_text(" ".join(cmd))

        if result.returncode or "exiting with last active thread context" not in result.stdout:
            raise RuntimeError(result.stdout)

        stats = {}

        for line in (dest / "stats.txt").read_text().splitlines():
            fields = line.split()
            if len(fields) >= 2:
                try:
                    stats[fields[0]] = float(fields[1])
                except ValueError:
                    pass

        hits = int(stats["system.dcache.demandHits::total"])
        misses = int(stats["system.dcache.demandMisses::total"])
        cycles = int(stats["system.cpu.numCycles"])
        instructions = int(stats["simInsts"])

        overrides = next(
            int(v) for k, v in stats.items()
            if k.endswith(".spatialOverrides")
        )

        ref = baseline[(workload, size)]

        assert instructions == int(ref["instructions"])
        assert f'checksum={ref["checksum"]}' in result.stdout

        row = {
            "workload": workload,
            "capacity_kib": size,
            "confidence": confidence,
            "distance": distance,
            "entries": entries,
            "hits": hits,
            "misses": misses,
            "miss_rate": misses / (hits + misses),
            "cycles": cycles,
            "instructions": instructions,
            "ipc": instructions / cycles,
            "overrides": overrides,
            "relative_miss_reduction":
                1 - misses / int(ref["misses"]),
            "speedup": int(ref["cycles"]) / cycles,
        }

        rows.append(row)

        with open(out / "metrics.csv", "w") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(rows)

        print(
            f"  Miss rate: {row['miss_rate']:.2%} | "
            f"Speedup: {row['speedup']:.3f}x | "
            f"Overrides: {overrides}", flush=True
        )

print(f"Completed {len(rows)} experiments.")
