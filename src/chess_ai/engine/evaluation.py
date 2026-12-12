"""TODO(7) - static evaluation.   Owner: Evaluation teammate.

evaluate(board) -> int : centipawns from WHITE's point of view (+ = White better, - = Black better).

Conventions the tests rely on:
  * Pure function of the position: do NOT make/unmake moves here, do not depend on whose turn it is.
  * Colour symmetry: a position and its colour-flipped mirror image must score exactly opposite values.
  * Start position = 0.

Tools:  board.pieces() -> [(square, letter)], PIECE_VALUE (helpers.py), board.squares.
Hint for tables (7b): a piece-square table is indexed by square 0..63 (0 = a8). Black can reuse the White
table by mirroring the row:  table[sq ^ 56].
"""
from .helpers import PIECE_VALUE, MATE  # noqa: F401


def evaluate(board) -> int:
    """TODO(7a) material only: White pieces add PIECE_VALUE, Black pieces subtract it.
    TODO(7b) add piece-square tables (keep 7a available so experiments can compare 'material' vs 'PST')."""
    "*** YOUR CODE HERE ***"
    raise NotImplementedError("TODO(7): evaluate")
