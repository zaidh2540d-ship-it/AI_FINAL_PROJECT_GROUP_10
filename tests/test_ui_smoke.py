"""Headless UI smoke test (skipped if pygame is not installed)."""
import os
import time
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pytest

pygame = pytest.importorskip("pygame")
from chess_ai.ui.app import App  # noqa: E402


def test_menu_setup_and_game_flow():
    app = App(scale=2)
    t = time.time()
    app.menu.draw(t); app.goto_setup(); app.setup.draw(t)
    for _ in range(4): app.setup.cycle(); app.setup.draw(time.time())            # colour cycle: random, P1 W, P1 B, random
    app.setup.dd[1]["kind"].open = True; app.setup.draw(time.time())             # open dropdown list renders
    app.setup.dd[0]["kind"].index = 1; app.setup.dd[1]["algo"].index = 0          # P1 = AI, P2 algo = random
    app.setup.start()
    g = app.current
    assert g.__class__.__name__ == "GameScreen"
    g.cfg = {"w": {"kind": "human"}, "b": {"kind": "human"}}                      # drive it by hand
    g.new_game()
    for uci in ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6", "e1g1"):         # last move = castling (rook animates too)
        g.play([m for m in g.legal if m.uci() == uci][0]); g.update(time.time()); g.draw(time.time())
    assert g.board.piece_at(62) == "K" and g.board.piece_at(61) == "R"
    assert [s for _, s in g.move_log] == ["e4", "e5", "f3", "c6", "c4", "f6", "O-O"]
    g.anims = []                                                                  # skip waiting for the slide to finish
    g.on_draw(); assert g.popup == "b"; g.draw(time.time())                       # draw offer popup (human vs human)
    g.answer_offer(True); assert g.result == "1/2-1/2" and "agreement" in g.status
    g.undo(); g.draw(time.time())
    assert g.board.piece_at(60) == "K" and g.can_redo()                           # undo/redo works in human vs human
    g.redo(); assert g.board.piece_at(62) == "K"
    g.cfg = {"w": {"kind": "human"}, "b": {"kind": "random", "depth": 1}}
    g.new_game()
    for uci in ("e2e4", "e7e5"):
        g.play([m for m in g.legal if m.uci() == uci][0])
    g.anims = []
    assert g.can_undo()
    g.undo(); assert len(g.board.history) == 0 and g.can_redo()
    g.redo(); assert len(g.board.history) == 2 and not g.can_redo()
    g.cfg = {"w": {"kind": "random", "depth": 1}, "b": {"kind": "random", "depth": 1}}
    g.new_game()
    g.play([m for m in g.legal if m.uci() == "e2e4"][0]); g.anims = []
    g.undo(); assert g.paused and len(g.board.history) == 0 and g.can_redo()
    g.redo(); assert g.paused and len(g.board.history) == 1
    assert g.eval_target == 0.5                                                   # balanced bar when TODO(7) not done
    assert g._eval_fraction(300) > 0.5 and g._eval_fraction(-300) < 0.5           # White > 0.5, Black < 0.5
    g.eval_pos, g.eval_target = 0.5, g._eval_fraction(400)
    g.update(g._last_t + 0.05)
    assert 0.5 < g.eval_pos < g.eval_target                                       # smooth animation toward target
