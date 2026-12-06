# Spatial Momentum-Aware Replacement (SMAR)
EECS 573 Fall 2026 | Research implementation and reproducibility

## Start here
- python/smar.py — standalone reference model (trace-driven).
- python/test_smar.py — reference-model correctness tests.
- gem5/gem5_smar.patch — authoritative native gem5 implementation.
- gem5/source/ — readable copies of native SMAR C++ source, if included.
- gem5/gem5_smar.py — matched simulation configurations (LRU, SRRIP, SMAR, Stride+LRU, Stride+SMAR, ablation).
- gem5/tracker_test.cc — standalone C++ tracker tests.
- benchmarks/ — C workload sources (original mixed, synthetic suite, algorithmic kernels).
- experiments/ — native evaluation scripts.
- results/raw/ — per-run gem5 configuration, stats, logs and command records.
- results/processed/ — existing measurements and figures, plus plotting scripts. Re-run the gem5 experiment scripts to produce the expanded Stride-prefetcher datasets before regenerating figures.
  Read results/processed/README.md for the figure index and research interpretation.

## Python reference model
From smar_project:
    cd python
    python3 -m unittest -v
    python3 smar.py --sweep --out ../results/python_reproduced
    cd ..

## Native gem5 evaluation
Use the exact gem5 commit a299b7808e6128fb4668107492699dbb93e990e7 (gem5 26.0.0.0).
Build an X86 gem5 simulator in a Linux environment from the upstream source.
From the gem5 checkout, with the absolute SMAR project directory in PROJECT:

    git apply --check "$PROJECT/gem5/gem5_smar.patch"
    git apply "$PROJECT/gem5/gem5_smar.patch"
    g++ -std=c++20 -I src "$PROJECT/gem5/tracker_test.cc" -o /tmp/smar_tracker_test
    /tmp/smar_tracker_test
    scons build/X86/gem5.opt -j4 --limit-ld-memory-usage

The matched runs were produced in Ubuntu 24.04 ARM64 Docker with an X86-target
gem5 executable and statically linked x86-64 benchmarks. On ARM64 Linux,
install gcc-x86-64-linux-gnu and libc6-dev-amd64-cross. On x86-64 Linux,
ordinary gcc can replace x86_64-linux-gnu-gcc below.

From smar_project:
    x86_64-linux-gnu-gcc -O2 -static benchmarks/benchmark.c -o benchmarks/benchmark
    x86_64-linux-gnu-gcc -O2 -static -fno-tree-vectorize -fno-unroll-loops benchmarks/benchmark_suite.c -o benchmarks/benchmark_suite
    x86_64-linux-gnu-gcc -O2 -static -fno-tree-vectorize -fno-unroll-loops benchmarks/benchmark_algorithms.c -o benchmarks/benchmark_algorithms

Run in the same /root/gem5 Docker layout used in the experiments,
or set --gem5 for run_gem5.py/run_algorithmic.py. The two sensitivity scripts
use /root/gem5/build/X86/gem5.opt directly; adjust that path if necessary.

    python3 experiments/run_gem5.py --mode smoke --out results/raw/reproduced_smoke
    python3 experiments/run_gem5.py --mode full --out results/raw/reproduced_matrix
    python3 experiments/run_algorithmic.py --out results/raw/reproduced_algorithms

The sensitivity scripts use the original results/raw/gem5_matrix/metrics.csv
as the LRU baseline. To rerun without replacing recorded outputs, change
their output directory to a new name in the script first.

## Figures
    python3 -m pip install numpy matplotlib
    bash results/processed/reproduce_figures.sh

## Evaluation limits
Native gem5 timing uses a single X86TimingSimpleCPU, classic caches,
no prefetching, and no extra SMAR decision latency. The reference Python
simulator uses selected read-only traces; its metrics are distinct from
native gem5 cycle measurements. Metadata storage is estimated, not RTL
area or power. See the processed-results README for positive and negative
results, including the reversal failure case.
