"""TODO(9) + TODO(10) - alpha-beta pruning.   Owner: Engine teammate.

Same conventions as minimax.py, plus:
  * Your score at the root MUST equal minimax's score at the same depth (tests check this).
  * stats.prunes += 1 every time you cut off (break) because alpha >= beta.
  * Keep the same tie rule (first best move) and the same node-counting rule as minimax,
    so the minimax-vs-alphabeta node comparison in the report is fair.
"""
from .evaluation import evaluate          # noqa: F401
from .helpers import MATE, no_moves_score  # noqa: F401
from .ordering import order_moves          # noqa: F401


def alphabeta(board, depth: int, stats) -> tuple:
    """TODO(9): minimax + alpha-beta, moves in the natural order of board.legal_moves(). Return (score, best_move)."""
    "*** YOUR CODE HERE ***"
    raise NotImplementedError("TODO(9): alphabeta")


def alphabeta_ordered(board, depth: int, stats) -> tuple:
    """TODO(10): same as alphabeta but loop over order_moves(board, moves). Tip: write one shared helper
    _search(board, depth, stats, ordered) and let both public functions call it."""
    "*** YOUR CODE HERE ***"
    raise NotImplementedError("TODO(10): alphabeta_ordered")
