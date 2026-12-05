#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 scripts/plot_python.py --csv metrics/python_metrics.csv --out figures/python
python3 scripts/plot_gem5_results.py --matrix metrics/gem5_matrix.csv --smoke metrics/gem5_ablation.csv --out figures/gem5
python3 scripts/plot_sensitivity.py --initial metrics/gem5_sensitivity.csv --extended metrics/gem5_sensitivity_extended.csv --out figures/gem5
python3 scripts/plot_algorithmic.py --algorithms metrics/gem5_algorithms.csv --matrix metrics/gem5_matrix.csv --out figures/gem5
