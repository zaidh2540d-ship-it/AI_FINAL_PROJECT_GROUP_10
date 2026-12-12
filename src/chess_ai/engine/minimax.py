"""TODO(8) - plain minimax.   Owner: Engine teammate.

Conventions the tests/grader rely on (read them!):
  * Scores are WHITE's point of view. A White-to-move node MAXIMISES, a Black-to-move node MINIMISES.
  * depth == 0  -> return evaluate(board) (do not generate moves at leaves).
  * Otherwise call board.legal_moves() ONCE per node, in the order it returns them.
    No legal moves -> return no_moves_score(board, ply)   (ply = 0 at the root, +1 per move).
  * stats.nodes += 1 at the START of every call of your recursive function (root and leaves included).
  * Always unmake what you make: the board must be identical after the search.
  * Ties: keep the FIRST best move found (use strict > / <).
  * Return (score, best_move). best_move may be None for non-root nodes.
Loop pattern:  for m in moves: board.make_move(m); s = ...recurse...; board.unmake_move()
"""
from .evaluation import evaluate          # noqa: F401
from .helpers import MATE, no_moves_score  # noqa: F401


def minimax(board, depth: int, stats) -> tuple:
    """TODO(8): return (score, best_move) for the side to move. Tip: write an inner helper value(depth, ply)."""
    "*** YOUR CODE HERE ***"
    raise NotImplementedError("TODO(8): minimax")
