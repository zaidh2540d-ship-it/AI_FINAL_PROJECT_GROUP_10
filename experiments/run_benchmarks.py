"""Benchmark -> experiments/results/benchmark.csv (commit it; it feeds the report tables + plots).
    python experiments/run_benchmarks.py --depths 1 2 3 --algos minimax alphabeta alphabeta_ordered"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from chess_ai.core.board import Board        # noqa: E402
from chess_ai.engine import search           # noqa: E402
from chess_ai.positions import load_positions  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--depths", type=int, nargs="+", default=[1, 2, 3])
ap.add_argument("--algos", nargs="+", default=["minimax", "alphabeta", "alphabeta_ordered"], choices=search.available())
ap.add_argument("--positions", nargs="*")
ap.add_argument("--out", default=str(ROOT / "experiments" / "results" / "benchmark.csv"))
a = ap.parse_args()

pos, rows = load_positions(), []
for name in a.positions or pos:
    for depth in a.depths:
        for algo in a.algos:
            try: r = search.run_search(Board(pos[name]), depth, algo)
            except NotImplementedError as e: print(f"skip {algo}: {e}"); continue
            rows.append([name, depth, algo, r.score, r.move.uci(), r.stats.nodes, r.stats.prunes, round(r.stats.seconds, 4)])
            print(rows[-1])
with open(a.out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["position", "depth", "algo", "score", "move", "nodes", "prunes", "seconds"]); w.writerows(rows)
print("wrote", a.out)
