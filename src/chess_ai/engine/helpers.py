"""PROVIDED - do not edit. Shared constants/helpers for the engine TODOs."""
MATE = 100_000                                                              # mate score; mate found at ply p scores MATE - p
PIECE_VALUE = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 0}    # centipawns; use piece.upper() for black pieces


def no_moves_score(board, ply: int = 0) -> int:
    """Score (WHITE's view) when the side to move has NO legal moves: checkmate (side to move loses) or stalemate (0).
    ply = distance from the root (root = 0); a faster mate scores higher."""
    if not board.in_check(): return 0
    return -(MATE - ply) if board.turn == "w" else (MATE - ply)


def perft(board, depth: int) -> int:
    """Number of leaf positions after `depth` plies. Used to prove the rules code is correct."""
    if depth == 0: return 1
    n = 0
    for m in board.legal_moves():
        board.make_move(m); n += perft(board, depth - 1); board.unmake_move()
    return n
