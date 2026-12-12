from chess_ai.core.board import Board


def play(b, ucis):
    for u in ucis: b.make_move([m for m in b.legal_moves() if m.uci() == u][0])


def test_stalemate_is_automatic_draw():
    b = Board("k7/2Q5/1K6/8/8/8/8/8 b - - 0 1")
    assert b.result() == "1/2-1/2" and b.draw_reason() == "stalemate"


def test_insufficient_material():
    for fen in ("8/8/4k3/8/8/4K3/8/8 w - - 0 1", "8/8/4k3/8/8/4K3/4N3/8 w - - 0 1",
                "8/8/4kb2/8/8/4K3/3B4/8 w - - 0 1"):                    # last: bishops on the same colour
        assert Board(fen).draw_reason() == "insufficient material", fen
    assert Board("8/8/4kb2/8/8/4K3/4B3/8 w - - 0 1").draw_reason() == ""   # opposite-colour bishops can still mate


def test_threefold_is_claimable_not_automatic_fivefold_is_automatic():
    b, cycle = Board(), ["g1f3", "g8f6", "f3g1", "f6g8"]
    play(b, cycle * 2)
    assert b.claimable_draw() == "threefold repetition" and b.result() == ""
    play(b, cycle * 2)
    assert b.draw_reason() == "fivefold repetition" and b.result() == "1/2-1/2"


def test_fifty_and_seventy_five_move_rules():
    assert Board("8/8/4k3/8/8/4K3/4P3/8 w - - 100 80").claimable_draw() == "50-move rule"
    assert Board("8/8/4k3/8/8/4K3/4P3/8 w - - 100 80").result() == ""
    assert Board("8/8/4k3/8/8/4K3/4P3/8 w - - 150 100").result() == "1/2-1/2"
    assert Board("8/8/4k3/8/8/4K3/4P3/8 w - - 10 80").claimable_draw() == ""
