import pytest
from chess_ai.core.board import Board
from chess_ai.engine.helpers import perft
from chess_ai.positions import load_positions

POS = load_positions()


@pytest.mark.parametrize("name,d,expected", [
    ("start", 3, 8902), ("kiwipete", 3, 97862), ("rook_endgame", 4, 43238), ("tactical", 3, 9467),   # published counts
])
def test_perft(name, d, expected):
    assert perft(Board(POS[name]), d) == expected


def test_fen_roundtrip():
    for fen in POS.values(): assert Board(fen).to_fen() == fen
