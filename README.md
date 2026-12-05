# SMAR: Spatial Momentum-Aware Replacement

### A Stream-Aware Cache Replacement Policy Using Access Frontiers

University of Michigan — EECS 573: Advanced Topics in Computer Architecture  
Fall 2026

**Authors:** Rishabh Bhattarai, Galen Mui, Owen Su, Richard Feng, Evan Han

## Overview

Spatial Momentum-Aware Replacement (SMAR) is a hardware-oriented cache replacement policy that incorporates spatial memory access patterns into cache eviction decisions.

Conventional Least Recently Used (LRU) replacement relies on temporal recency to estimate future reuse. However, predictable memory access streams can provide additional information about which cache lines are unlikely to be accessed again in the near future.

SMAR exploits this information by detecting directional memory access patterns and maintaining access frontiers. Cache lines sufficiently far behind a confident access frontier become preferred eviction candidates, while conventional LRU remains the fallback policy.

Unlike stride prefetching, SMAR does not fetch additional cache lines. Instead, it improves cache residency decisions using observed spatial access behavior.

## Key Contributions

- A bounded, per-instruction stream tracker that identifies signed strides and maintains access frontiers.
- A spatially informed replacement mechanism with confidence-based LRU fallback.
- A standalone Python trace-driven cache simulator for controlled policy evaluation.
- A native C++ implementation integrated into the gem5 memory system.
- Comparative evaluation against LRU and Static Re-Reference Interval Prediction (SRRIP).
- Sensitivity analysis of cache capacity, frontier distance, prediction confidence, and tracker capacity.
- Characterization of workloads that benefit from spatial replacement and workloads that exhibit performance regressions.
- An analytical estimate of additional metadata storage requirements.

## SMAR Architecture

For each tracked memory access stream, SMAR maintains:

| Parameter | Default Configuration |
|---|---:|
| Tracker entries | 16 |
| Confidence threshold | 3 |
| Maximum confidence | 7 |
| Frontier distance | 4 strides |
| Stream expiration | 128 accesses |
| Maximum tracked stride | 64 cache lines |
| Cache line size | 64 bytes |

The replacement process consists of four stages:

1. **Observe:** Identify the instruction responsible for a memory access.
2. **Learn:** Update its stride, confidence, and access frontier.
3. **Classify:** Identify resident cache lines sufficiently far behind their associated access frontiers.
4. **Replace:** Select the least recently used eligible line, or fall back to conventional LRU when no spatial candidate qualifies.

SMAR does not require knowledge of future memory accesses.

## Experimental Methodology

The evaluation consists of two complementary simulation environments.

### Python Reference Model

The trace-driven simulator isolates replacement behavior using controlled memory access patterns.

- 12 workload patterns
- 12 cache and policy configurations
- 288 experimental measurements
- Cache miss rate, eviction behavior, and estimated read-fill traffic

### Native gem5 Implementation

SMAR is implemented directly within gem5's classic cache replacement infrastructure.

| Component | Configuration |
|---|---|
| Simulator | gem5 26.0.0.0 |
| ISA | x86-64 |
| CPU | TimingSimpleCPU |
| Clock frequency | 2 GHz |
| Cache associativity | 4-way |
| Cache line size | 64 B |
| Data cache capacities | 2–32 KiB, depending on workload |
| Instruction cache | 32 KiB |
| Replacement policies | LRU, SRRIP, SMAR |
| Hardware prefetching | Disabled |

The native evaluation includes 150 simulation runs covering replacement-policy comparisons, ablation experiments, algorithmic workloads, and parameter sensitivity.

## Experimental Results

### Performance Across Workloads

![Native gem5 performance](smar_project/results/processed/figures/gem5/09_all_workloads_speedup_4k.png)

Representative native gem5 results using a 4 KiB data cache:

| Workload | Relative Miss Reduction vs. LRU | Speedup vs. LRU |
|---|---:|---:|
| Cyclic loop | 50.32% | 1.380x |
| Mixed memory accesses | 23.98% | 1.160x |
| Matrix multiplication | 16.67% | 1.140x |
| Sequential scan | 0.34% | 1.000x |
| Random accesses | 0.00% | 1.000x |
| Stencil | 0.00% | 1.000x |
| Sparse matrix-vector multiplication | 0.00% | 1.000x |
| Breadth-first search | 0.00% | 1.000x |
| Reversing stream | -104.10% | 0.766x |

SMAR achieves its strongest improvements on predictable access patterns with cache capacity pressure.

The reversing workload demonstrates an important limitation: predictable forward progress does not necessarily imply that previously accessed cache lines are dead.

Across 30 primary workload-capacity combinations, SMAR achieves a geometric mean speedup of approximately 0.992x relative to LRU. These results characterize SMAR as a targeted replacement optimization rather than a universally superior policy.

### Cache Capacity Sensitivity

![Cache capacity sensitivity](smar_project/results/processed/figures/gem5/05_speedup_capacity.png)

SMAR's effectiveness depends on the relationship between the workload's working set, spatial reuse behavior, and available cache capacity.

### Frontier Distance Sensitivity

![Frontier distance sensitivity](smar_project/results/processed/figures/gem5/06_frontier_distance.png)

Increasing the minimum frontier distance suppresses spatial replacement decisions, reducing both potential performance improvements and regressions.

### Tracker Capacity and Metadata Overhead

![Tracker capacity sensitivity](smar_project/results/processed/figures/gem5/07_tracker_capacity.png)

Reducing the tracker from 16 entries to two entries preserves performance across the four evaluated sensitivity scenarios while reducing estimated incremental metadata storage by approximately 40%.

Metadata costs are analytical estimates rather than synthesized hardware area measurements.

## Repository Structure

| Directory | Description |
|---|---|
| [docs/](docs/) | Research documentation |
| [smar_project/python/](smar_project/python/) | Python reference simulator and unit tests |
| [smar_project/gem5/](smar_project/gem5/) | Native gem5 patch, configurations, and tracker tests |
| [smar_project/gem5/source/](smar_project/gem5/source/) | SMAR C++ implementation |
| [smar_project/benchmarks/](smar_project/benchmarks/) | Synthetic and algorithmic C benchmarks |
| [smar_project/experiments/](smar_project/experiments/) | Experiment automation scripts |
| [smar_project/results/raw/](smar_project/results/raw/) | Original simulation statistics, configurations, and logs |
| [smar_project/results/processed/](smar_project/results/processed/) | Experimental CSVs, analysis, figures, and plotting tools |

## Reproducibility

The repository contains the source implementation, benchmark programs, experiment scripts, raw simulation output, and processed experimental data.

### Run the Python Simulator

```sh
cd smar_project/python
python3 -m unittest -v
python3 smar.py --sweep --out ../results/python_reproduced
```

### Regenerate Experimental Figures

```sh
cd smar_project
python3 -m pip install numpy matplotlib
bash results/processed/reproduce_figures.sh
```

### Build and Run the Native gem5 Implementation

Detailed build instructions, benchmark compilation commands, and experiment configurations are available in the [implementation documentation](smar_project/README.md).

The native implementation targets gem5 commit:

`a299b7808e6128fb4668107492699dbb93e990e7`

## Research Artifacts

- [Project Proposal](docs/573_Project_Proposal.pdf)
- [Native gem5 Patch](smar_project/gem5/gem5_smar.patch)
- [Complete Experimental Results](smar_project/results/processed/README.md)
- [Experimental CSV Data](smar_project/results/processed/metrics/)
- [Publication-Quality Figures](smar_project/results/processed/figures/)

The complete experimental dataset contains 438 measured rows and 15 distinct figures, provided in PNG and PDF formats.

## Limitations

- SMAR can incorrectly predict eviction suitability when access streams reverse direction.
- Performance improvements depend on workload characteristics and cache capacity.
- The evaluation uses controlled synthetic and algorithmic workloads rather than comprehensive application benchmark suites.
- Additional replacement decision latency is not modeled in gem5.
- Metadata overhead is estimated analytically; physical area, timing, and power have not been evaluated through RTL synthesis.
- Multicore workloads and interactions with hardware prefetchers are outside the evaluated scope.

## Conclusion

SMAR demonstrates that directional spatial access information can complement conventional temporal cache replacement heuristics.

The experimental results establish both the potential benefits and limitations of frontier-based eviction. In particular, the sensitivity results identify opportunities for reducing metadata overhead and controlling aggressive replacement decisions.

These findings motivate further investigation into adaptive replacement mechanisms that combine spatial predictability with dynamic reuse estimation.

## Acknowledgments

This research was conducted as part of EECS 573: Advanced Topics in Computer Architecture at the University of Michigan.
