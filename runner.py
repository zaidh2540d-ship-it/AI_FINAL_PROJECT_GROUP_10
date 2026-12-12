"""Headless runner (no window) - your 'grader table'. Examples:
    python runner.py positions                              # list test positions
    python runner.py bestmove -p italian -a alphabeta -d 3  # one search, with stats
    python runner.py compare -d 3                           # minimax vs alphabeta vs ordered, all positions
    python runner.py selfplay --white alphabeta --black random -d 2 -n 4
    python runner.py perft -d 4                             # prove the rules code is correct
"""
import argparse
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from chess_ai.core.board import Board                 # noqa: E402
from chess_ai.engine import search                    # noqa: E402
from chess_ai.engine.helpers import perft             # noqa: E402
from chess_ai.positions import load_positions         # noqa: E402

POS = load_positions()


def cmd_positions(a):
    for name, fen in POS.items(): print(f"{name:14} {fen}")


def cmd_bestmove(a):
    b = Board(a.fen or POS[a.position])
    print(b)
    try: r = search.run_search(b, a.depth, a.algo)
    except NotImplementedError as e: sys.exit(f"\nTODO not implemented yet: {e}")
    print(f"\n{a.algo} depth {a.depth}: move {r.move.uci()}  score {r.score}  nodes {r.stats.nodes}  "
          f"prunes {r.stats.prunes}  time {r.stats.seconds:.3f}s")


def cmd_compare(a):
    head = f"{'position':14}{'algorithm':19}{'score':>8}{'move':>7}{'nodes':>10}{'prunes':>9}{'time(s)':>9}"
    print(head); print("-" * len(head))
    for name in a.positions or list(POS):
        res = {}
        for algo in ("minimax", "alphabeta", "alphabeta_ordered"):
            try: r = search.run_search(Board(POS[name]), a.depth, algo)
            except NotImplementedError as e: print(f"{name:14}{algo:19}  not done yet ({str(e).split(':')[0]})"); continue
            res[algo] = r
            print(f"{name:14}{algo:19}{r.score:>8}{r.move.uci():>7}{r.stats.nodes:>10}{r.stats.prunes:>9}{r.stats.seconds:>9.3f}")
        if "minimax" in res and "alphabeta" in res:
            ok = res["minimax"].score == res["alphabeta"].score
            saved = 100 * (1 - res["alphabeta"].stats.nodes / max(1, res["minimax"].stats.nodes))
            print(f"{'':14}-> scores {'MATCH' if ok else 'MISMATCH !!'}; alpha-beta saved {saved:.0f}% of the nodes")


def play_game(white, black, depth, max_plies):
    b, algos = Board(), {"w": white, "b": black}
    for _ in range(max_plies):
        res = b.result() or ("1/2-1/2" if b.claimable_draw() else "")   # engines always claim a claimable draw
        if res: return res
        b.make_move(search.best_move(b, depth, algos[b.turn]))
    return "1/2-1/2"                                      # adjudicated draw at max plies


def cmd_selfplay(a):
    tally, rows = {"A": 0, "B": 0, "draw": 0}, []
    for i in range(a.games):
        a_white = i % 2 == 0                              # swap colours every game for fairness
        w, bl = (a.white, a.black) if a_white else (a.black, a.white)
        t0 = time.perf_counter()
        try: res = play_game(w, bl, a.depth, a.max_plies)
        except NotImplementedError as e: sys.exit(f"TODO not implemented yet: {e}")
        who = "draw" if res == "1/2-1/2" else ("A" if (res == "1-0") == a_white else "B")
        tally[who] += 1
        rows.append([i + 1, w, bl, res, who, round(time.perf_counter() - t0, 2)])
        print(f"game {i + 1}: white={w} black={bl} -> {res}  ({who})")
    print(f"\nA={a.white}: {tally['A']}   B={a.black}: {tally['B']}   draws: {tally['draw']}")
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            wr = csv.writer(f); wr.writerow(["game", "white", "black", "result", "winner", "seconds"]); wr.writerows(rows)


def cmd_perft(a):
    for d in range(1, a.depth + 1):
        t0 = time.perf_counter(); n = perft(Board(a.fen or POS["start"]), d)
        print(f"perft({d}) = {n}   {time.perf_counter() - t0:.2f}s")


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(dest="cmd", required=True)
sub.add_parser("positions").set_defaults(fn=cmd_positions)
p = sub.add_parser("bestmove"); p.set_defaults(fn=cmd_bestmove)
p.add_argument("-p", "--position", default="start", choices=list(POS)); p.add_argument("--fen")
p.add_argument("-a", "--algo", default="alphabeta", choices=search.available()); p.add_argument("-d", "--depth", type=int, default=3)
p = sub.add_parser("compare"); p.set_defaults(fn=cmd_compare)
p.add_argument("-d", "--depth", type=int, default=2); p.add_argument("-p", "--positions", nargs="*", choices=list(POS))
p = sub.add_parser("selfplay"); p.set_defaults(fn=cmd_selfplay)
p.add_argument("--white", default="alphabeta", choices=search.available()); p.add_argument("--black", default="random", choices=search.available())
p.add_argument("-d", "--depth", type=int, default=2); p.add_argument("-n", "--games", type=int, default=2)
p.add_argument("--max-plies", type=int, default=200); p.add_argument("--csv", help="e.g. experiments/results/selfplay.csv")
p = sub.add_parser("perft"); p.set_defaults(fn=cmd_perft)
p.add_argument("-d", "--depth", type=int, default=3); p.add_argument("--fen")
a = ap.parse_args()
a.fn(a)
