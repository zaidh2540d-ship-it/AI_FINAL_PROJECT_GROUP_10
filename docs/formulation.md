# Formal problem formulation (review and edit as a team)
- **Agent:** the chess engine playing one colour.   **Environment:** a chess game against an opponent (deterministic, fully observable, turn-based, zero-sum, discrete).
- **State:** board (64 squares), side to move, castling rights, en-passant square, half-move clock (+ position history for repetition).
- **Actions:** legal moves from `Board.legal_moves()` (incl. castling, en passant, promotion).
- **Transition model:** `make_move` / `unmake_move`.   **Terminal test:** `Board.result()` (mate, stalemate, 50-move, repetition, dead position).
- **Utility:** +MATE for a win, 0 draw, -MATE loss; non-terminal leaves use `evaluate()` (centipawns, White's view).
- **Algorithms:** minimax, alpha-beta, alpha-beta + move ordering (+ our extensions). **Measures:** nodes, prunes, time, score equality, self-play results.
