"""PROVIDED - do not edit (except REGISTRY when you add an algorithm).
Single entry point for every AI. The UI, runner.py, tests and experiments call ONLY this file."""
import importlib
import random
import time
from dataclasses import dataclass

from .stats import Stats

# name -> (module, function). To add an algorithm: write fn(board, depth, stats) -> (score, move) and add ONE line here.
REGISTRY = {
    "minimax": ("minimax", "minimax"),                       # TODO(8)
    "alphabeta": ("alphabeta", "alphabeta"),                 # TODO(9)
    "alphabeta_ordered": ("alphabeta", "alphabeta_ordered"), # TODO(10)
}
last_stats = Stats()                                         # stats of the most recent best_move() (UI panel reads this)


@dataclass
class SearchResult:
    score: int            # White's point of view, centipawns
    move: object          # Move
    stats: Stats


def available() -> list:
    return ["random"] + list(REGISTRY)


def run_search(board, depth: int, algo: str) -> SearchResult:
    """Run one search ON `board` (it must be identical afterwards). Raises NotImplementedError if the TODO is not done."""
    stats, t0 = Stats(), time.perf_counter()
    if algo == "random":
        score, move = 0, random.choice(board.legal_moves())
    elif algo in REGISTRY:
        module, name = REGISTRY[algo]
        fn = getattr(importlib.import_module("." + module, __package__), name)   # imported lazily: stubs never break the app
        score, move = fn(board, depth, stats)
    else:
        raise ValueError(f"unknown algo '{algo}', choose from {available()}")
    stats.seconds = time.perf_counter() - t0
    return SearchResult(score, move, stats)


def best_move(board, depth: int = 3, algo: str = "alphabeta"):
    """Returns a Move. Searches a COPY, so the caller's board is never touched (safe for the UI thread)."""
    global last_stats
    result = run_search(board.copy(), depth, algo)
    last_stats = result.stats
    return result.move
