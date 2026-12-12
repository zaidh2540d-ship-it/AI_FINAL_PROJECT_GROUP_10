"""Auto-grader for the TODOs. A test whose TODO is not written yet is SKIPPED (not failed).
    pytest tests/test_engine.py -v        (-k evaluate | -k minimax | -k alphabeta | -k ordered)"""
import pytest
from chess_ai.core.board import Board
from chess_ai.engine import search
from chess_ai.engine.evaluation import evaluate
from chess_ai.engine.helpers import MATE
from chess_ai.positions import load_positions

POS = load_positions()
ALL = list(POS)


def todo(fn, *args):
    try: return fn(*args)
    except NotImplementedError as e: pytest.skip(str(e))


def run(algo, name, depth): return todo(search.run_search, Board(POS[name]), depth, algo)


# ---- TODO(7) evaluation -------------------------------------------------------------
def test_evaluate_start_is_zero():
    assert todo(evaluate, Board(POS["start"])) == 0


def test_evaluate_material_direction():
    assert todo(evaluate, Board("4k3/8/8/8/8/8/8/3QK3 w - - 0 1")) > 0      # White has an extra queen
    assert todo(evaluate, Board("3qk3/8/8/8/8/8/8/4K3 b - - 0 1")) < 0      # Black has an extra queen


@pytest.mark.parametrize("name", ["italian", "kiwipete", "tactical"])
def test_evaluate_colour_symmetry(name):
    """Flip the board vertically and swap colours: the score must be exactly negated (checks your PST mirroring)."""
    b = Board(POS[name])
    mirrored = Board(b.to_fen())
    rows = [mirrored.squares[r * 8:r * 8 + 8] for r in range(8)][::-1]
    mirrored.squares = [p.swapcase() if p != "." else p for row in rows for p in row]
    mirrored.turn = "b" if b.turn == "w" else "w"
    assert todo(evaluate, b) == -todo(evaluate, mirrored)


# ---- TODO(8) minimax -----------------------------------------------------------------
def test_minimax_finds_mate_in_1():
    r = run("minimax", "mate_in_1", 2)
    assert r.move.uci() == "a1a8" and r.score > MATE // 2


def test_minimax_takes_free_queen():
    assert run("minimax", "win_queen", 2).move.uci() == "d1d5"


def test_search_leaves_board_unchanged():
    for algo in ("minimax", "alphabeta", "alphabeta_ordered"):
        b = Board(POS["italian"]); before = b.to_fen()
        todo(search.run_search, b, 2, algo)
        assert b.to_fen() == before and not b.history, f"{algo} did not unmake all its moves"


# ---- TODO(9) alpha-beta --------------------------------------------------------------
@pytest.mark.parametrize("name", ALL)
def test_alphabeta_equals_minimax_depth2(name):
    assert run("alphabeta", name, 2).score == run("minimax", name, 2).score


@pytest.mark.parametrize("name", ["italian", "pawn_endgame"])
def test_alphabeta_equals_minimax_depth3(name):
    assert run("alphabeta", name, 3).score == run("minimax", name, 3).score


def test_alphabeta_prunes():
    mm, ab = run("minimax", "italian", 3), run("alphabeta", "italian", 3)
    assert ab.stats.prunes > 0 and ab.stats.nodes < mm.stats.nodes
    assert mm.stats.nodes > 1000                          # sanity: nodes really are being counted


# ---- TODO(10) ordering ---------------------------------------------------------------
def test_ordered_alphabeta_same_score_fewer_nodes():
    ab, ordered = run("alphabeta", "kiwipete", 3), run("alphabeta_ordered", "kiwipete", 3)
    assert ordered.score == ab.score
    assert ordered.stats.nodes <= ab.stats.nodes, "ordering should not expand MORE nodes on a capture-rich position"


def test_order_moves_keeps_same_moves():
    from chess_ai.engine.ordering import order_moves
    b = Board(POS["kiwipete"]); moves = b.legal_moves()
    out = todo(order_moves, b, moves)
    assert sorted(m.uci() for m in out) == sorted(m.uci() for m in moves)
    assert b.is_capture(out[0])                           # Kiwipete has captures: one must come first
