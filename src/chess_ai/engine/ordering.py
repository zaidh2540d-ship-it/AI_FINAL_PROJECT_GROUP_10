"""TODO(10) - move ordering.   Owner: Engine teammate.  Better ordering => more alpha-beta cutoffs."""
from .helpers import PIECE_VALUE  # noqa: F401


def order_moves(board, moves: list) -> list:
    """TODO(10): return the SAME moves, best-looking first. Captures first, ranked MVV-LVA
    (Most Valuable Victim, Least Valuable Attacker); promotions early; quiet moves last.
    Must be deterministic (stable sort) and must not drop or add moves.
    Tools: board.is_capture(m), board.piece_at(m.to), board.piece_at(m.frm), m.promo, PIECE_VALUE."""
    "*** YOUR CODE HERE ***"
    raise NotImplementedError("TODO(10): order_moves")
