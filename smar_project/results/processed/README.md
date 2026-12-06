# SMAR — Experimental Results
EECS 573, Fall 2026 | Experimental inventory: 438 measured rows (288 Python + 150 native gem5), including repeat controls.

## What is in this folder
- **figures/python/**: 6 distinct Python trace-driven figures, each PNG and vector PDF. These are not processor timing results.
- **figures/gem5/**: 9 distinct native gem5 figures, each PNG and vector PDF. The metadata cost in figure 07 is modeled, not synthesized.
- **metrics/**: six original experimental CSVs (438 rows), plus two derived summary tables.
- **scripts/**: all four original plot generators.
- **reproduce_figures.sh**: regenerate all plots; requires Python with numpy and matplotlib.


## Figure index
| File stem | Data source | Content |
|---|---|---|
| miss_rates | Python | LRU vs SMAR default cache miss rate |
| capacity_sweep | Python | Relative misses vs cache capacity |
| capacity_heatmap | Python | Full workload-capacity matrix |
| parameter_sensitivity | Python | Confidence and distance sweep |
| eviction_analysis | Python | Near-term reuse evictions and overrides |
| read_fill_traffic | Python | Misses times 64 B, not actual DRAM traffic |
| 01_miss_rates_4k | gem5 | Native miss rates vs LRU and SRRIP |
| 02_speedup_4k | gem5 | Native speedup for initial six workloads |
| 03_capacity_sensitivity | gem5 | All six original workloads across capacities |
| 04_mechanism_analysis | gem5 | Override selections vs net miss reduction |
| 05_speedup_capacity | gem5 | SMAR speedup across capacities |
| 06_frontier_distance | gem5 | Threshold sweep including reversal regressions |
| 07_tracker_capacity | gem5 | Tracker entries, measured speedup and modeled storage |
| 08_algorithmic_miss_rates | gem5 | Matrix multiply, sparse MVM, BFS at 4/32 KiB |
| 09_all_workloads_speedup_4k | gem5 | Performance across all nine workloads at 4 KiB |


## Experimental data provenance

The checked-in CSVs predate the Stride-prefetcher additions. Re-run
`experiments/run_gem5.py --mode full` and `experiments/run_algorithmic.py`
from `smar_project` to produce 120 matrix rows (six workloads × four cache
capacities × five policies) and 30 algorithmic rows (three kernels × two
capacities × five policies). The added `stride_lru` and `stride_smar` policies
use gem5's built-in `StridePrefetcher` on the data cache, paired with LRU and
SMAR replacement respectively. The metrics include comparisons against both
plain LRU and Stride+LRU.

| CSV | Rows | Description |
|---|---:|---|
| python_metrics.csv | 288 | Python trace-driven cache simulator |
| gem5_matrix.csv | 72 (existing); 120 after rerun | Six workloads x four cache capacities x three existing policies; rerun adds Stride+LRU and Stride+SMAR |
| gem5_ablation.csv | 4 | Mixed benchmark, LRU/SMAR/SRRIP/SMAR disabled |
| gem5_sensitivity.csv | 32 | Initial native parameter sweep |
| gem5_sensitivity_extended.csv | 24 | Extended distances and smaller tracker sizes |
| gem5_algorithms.csv | 18 (existing); 30 after rerun | Three kernels x two cache sizes x three existing policies; rerun adds Stride+LRU and Stride+SMAR |

Original simulation statistics, configuration files, execution logs, and command records are available in the [raw results directory](../raw/).

## Summary of Findings
- Python: best 59.25% relative miss reduction on a selected cyclic case.
- gem5: best 50.32% relative miss reduction and 1.38x speedup on cyclic loop;
  23.98% and 1.16x mixed; 16.67% and 1.14x matrix multiply at 4 KiB.
- Reversing stream regresses. Across 30 primary workload/capacity pairs
  the equal-weight geometric mean speedup was 0.992x vs LRU.
- Two-entry table reduces modeled incremental storage by 40.1% while
  preserving performance on the four sensitivity scenarios; not a universal
  guarantee. Simulated execution does not model added replacement latency.
