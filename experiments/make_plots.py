"""benchmark.csv -> experiments/plots/*.png (average over positions, log scale). Needs matplotlib."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "experiments" / "results" / "benchmark.csv"
acc = defaultdict(list)                                   # (metric, algo, depth) -> values
for r in csv.DictReader(open(src)):
    for metric in ("nodes", "seconds"):
        acc[(metric, r["algo"], int(r["depth"]))].append(float(r[metric]))
for metric in ("nodes", "seconds"):
    plt.figure(figsize=(6, 4))
    for algo in sorted({k[1] for k in acc}):
        pts = sorted((k[2], sum(v) / len(v)) for k, v in acc.items() if k[0] == metric and k[1] == algo)
        plt.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", label=algo)
    plt.yscale("log"); plt.xlabel("search depth"); plt.ylabel(f"average {metric}"); plt.legend(); plt.grid(alpha=.3)
    plt.title(f"{metric} vs depth"); plt.tight_layout()
    out = ROOT / "experiments" / "plots" / f"{metric}_vs_depth.png"
    plt.savefig(out, dpi=150); print("wrote", out)
