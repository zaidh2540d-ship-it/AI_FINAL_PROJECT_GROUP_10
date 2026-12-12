"""Board with FULL chess rules (castling, en passant, promotion, check, mate, draws).
Frozen API: load_fen, piece_at, make_move, unmake_move, pseudo_legal_moves,
is_square_attacked, legal_moves, in_check, to_fen, result, copy."""
from .constants import RAYS, KING, KNIGHT, square_name
from .move import Move

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
CORNER_RIGHT = {63: "K", 56: "Q", 7: "k", 0: "q"}      # touching a rook corner kills that castling right


class Board:
    def __init__(self, fen: str = START_FEN):
        self.load_fen(fen)

    # ------------------------------------------------------------ setup / info
    def load_fen(self, fen: str):
        parts = fen.split()
        self.squares = []
        for ch in parts[0].replace("/", ""):                # rank 8 first, so index 0 = a8
            if ch.isdigit(): self.squares += ["."] * int(ch)
            else: self.squares.append(ch)
        self.turn = parts[1]
        self.castling = "" if parts[2] == "-" else parts[2]
        self.ep = None if parts[3] == "-" else self._sq(parts[3])
        self.halfmove = int(parts[4]) if len(parts) > 4 else 0   # plies since pawn move/capture (50-move rule)
        self.fullmove = int(parts[5]) if len(parts) > 5 else 1
        self.history = []                                   # undo stack

    @staticmethod
    def _sq(name: str) -> int:                              # "e4" -> index
        return (8 - int(name[1])) * 8 + "abcdefgh".index(name[0])

    def piece_at(self, sq: int) -> str:
        return self.squares[sq]

    def copy(self) -> "Board":                              # independent board (use for threads / experiments)
        return Board(self.to_fen())

    # ---- small helpers for evaluation / ordering / debugging (PROVIDED) ----
    def pieces(self) -> list:                               # [(square, piece_letter), ...] for every piece on the board
        return [(s, p) for s, p in enumerate(self.squares) if p != "."]

    def is_capture(self, m: Move) -> bool:                  # True if move m takes a piece (incl. en passant)
        return self.squares[m.to] != "." or m.flag == "ep"

    def king_square(self, color: str) -> int:               # color 'w' / 'b'
        return self.squares.index("K" if color == "w" else "k")

    def __str__(self) -> str:                               # print(board) -> ASCII diagram
        rows = [f"{8 - r} " + " ".join(self.squares[r * 8:r * 8 + 8]) for r in range(8)]
        return "\n".join(rows) + "\n  a b c d e f g h"

    def to_fen(self) -> str:
        rows = []
        for r in range(8):
            s, empty = "", 0
            for ch in self.squares[r * 8:r * 8 + 8]:
                if ch == ".": empty += 1
                else: s += (str(empty) if empty else "") + ch; empty = 0
            rows.append(s + (str(empty) if empty else ""))
        ep = "-" if self.ep is None else square_name(self.ep)
        return f"{'/'.join(rows)} {self.turn} {self.castling or '-'} {ep} {self.halfmove} {self.fullmove}"

    # ------------------------------------------------------------ make / unmake
    def make_move(self, m: Move):
        sq, white = self.squares, self.turn == "w"
        piece, captured, cap_sq = sq[m.frm], sq[m.to], m.to
        if m.flag == "ep":                                  # captured pawn sits behind the target square
            cap_sq = m.to + (8 if white else -8)
            captured, sq[cap_sq] = sq[cap_sq], "."
        # save everything unmake needs to restore exactly
        self.history.append((m, piece, captured, cap_sq, self.castling, self.ep, self.halfmove))
        sq[m.frm] = "."
        sq[m.to] = (m.promo.upper() if white else m.promo) if m.promo else piece
        rook = "R" if white else "r"
        if m.flag == "castle_k": sq[m.to + 1], sq[m.to - 1] = ".", rook   # h-rook -> f
        elif m.flag == "castle_q": sq[m.to - 2], sq[m.to + 1] = ".", rook  # a-rook -> d
        if piece == "K": self.castling = self.castling.replace("K", "").replace("Q", "")
        elif piece == "k": self.castling = self.castling.replace("k", "").replace("q", "")
        for corner, right in CORNER_RIGHT.items():          # rook moved away or got captured
            if m.frm == corner or m.to == corner: self.castling = self.castling.replace(right, "")
        self.ep = (m.frm + m.to) // 2 if m.flag == "double" else None   # square the pawn skipped over
        self.halfmove = 0 if (piece in "Pp" or captured != ".") else self.halfmove + 1
        if not white: self.fullmove += 1
        self.turn = "b" if white else "w"

    def unmake_move(self):
        m, piece, captured, cap_sq, self.castling, self.ep, self.halfmove = self.history.pop()
        self.turn = "b" if self.turn == "w" else "w"        # back to the side that moved
        white, sq = self.turn == "w", self.squares
        sq[m.frm] = piece                                   # un-promotes automatically (piece was the pawn)
        sq[m.to] = "." if m.flag == "ep" else captured
        if m.flag == "ep": sq[cap_sq] = captured
        rook = "R" if white else "r"
        if m.flag == "castle_k": sq[m.to + 1], sq[m.to - 1] = rook, "."
        elif m.flag == "castle_q": sq[m.to - 2], sq[m.to + 1] = rook, "."
        if not white: self.fullmove -= 1

    # ------------------------------------------------------------ move generation
    def pseudo_legal_moves(self) -> list:
        """Moves ignoring 'own king left in check'. Includes castling/ep/promotions."""
        out, sq, white = [], self.squares, self.turn == "w"
        for s in range(64):
            p = sq[s]
            if p == "." or p.isupper() != white: continue   # empty or enemy piece
            t = p.upper()
            if t == "P": self._pawn_moves(s, white, out)
            elif t in "NK":
                for d in (KNIGHT[s] if t == "N" else KING[s]):
                    if sq[d] == "." or sq[d].isupper() != white: out.append(Move(s, d))
                if t == "K": self._castle_moves(white, out)
            else:
                for i in (range(8) if t == "Q" else range(4) if t == "R" else range(4, 8)):
                    for d in RAYS[s][i]:                    # slide until blocked
                        q = sq[d]
                        if q == ".": out.append(Move(s, d)); continue
                        if q.isupper() != white: out.append(Move(s, d))   # capture, then stop
                        break
        return out

    def _pawn_moves(self, s, white, out):
        sq, (r, c) = self.squares, divmod(s, 8)
        step, start, last = (-8, 6, 0) if white else (8, 1, 7)
        t = s + step
        if sq[t] == ".":
            self._add_pawn(s, t, last, out)
            if r == start and sq[t + step] == ".": out.append(Move(s, t + step, flag="double"))
        for dc in (-1, 1):
            if not 0 <= c + dc < 8: continue                # no wrap-around
            tt = t + dc
            if sq[tt] != "." and sq[tt].isupper() != white: self._add_pawn(s, tt, last, out)
            elif tt == self.ep: out.append(Move(s, tt, flag="ep"))

    @staticmethod
    def _add_pawn(s, t, last, out):
        if t // 8 == last: out.extend(Move(s, t, promo=p) for p in "qrbn")   # 4 promotion choices
        else: out.append(Move(s, t))

    def _castle_moves(self, white, out):
        base, K, Q, R, them = (60, "K", "Q", "R", "b") if white else (4, "k", "q", "r", "w")
        sq = self.squares
        if sq[base] != K: return
        if (K in self.castling and sq[base + 3] == R and sq[base + 1] == sq[base + 2] == "."
                and not self.is_square_attacked(base, them) and not self.is_square_attacked(base + 1, them)):
            out.append(Move(base, base + 2, flag="castle_k"))   # can't castle out of / through check
        if (Q in self.castling and sq[base - 4] == R and sq[base - 1] == sq[base - 2] == sq[base - 3] == "."
                and not self.is_square_attacked(base, them) and not self.is_square_attacked(base - 1, them)):
            out.append(Move(base, base - 2, flag="castle_q"))   # landing square checked by legal_moves

    def is_square_attacked(self, s: int, by: str) -> bool:
        """Look outward from `s` for attackers of colour `by` ('w'/'b')."""
        sq, w = self.squares, by == "w"
        P, N, B, R, Q, K = "PNBRQK" if w else "pnbrqk"
        r, c = divmod(s, 8)
        pr = r + 1 if w else r - 1                          # white pawns attack upward, so they sit below s
        if 0 <= pr < 8:
            for cc in (c - 1, c + 1):
                if 0 <= cc < 8 and sq[pr * 8 + cc] == P: return True
        if any(sq[t] == N for t in KNIGHT[s]): return True
        if any(sq[t] == K for t in KING[s]): return True
        for i, ray in enumerate(RAYS[s]):
            for t in ray:
                p = sq[t]
                if p == ".": continue
                if p == Q or p == (R if i < 4 else B): return True   # first blocker decides
                break
        return False

    def legal_moves(self) -> list:
        out, me = [], self.turn
        them = "b" if me == "w" else "w"
        king = "K" if me == "w" else "k"
        for m in self.pseudo_legal_moves():
            self.make_move(m)
            if king not in self.squares or not self.is_square_attacked(self.squares.index(king), them):
                out.append(m)                               # own king safe after the move
            self.unmake_move()
        return out

    def in_check(self) -> bool:
        king = "K" if self.turn == "w" else "k"
        if king not in self.squares: return False
        return self.is_square_attacked(self.squares.index(king), "b" if self.turn == "w" else "w")

    # ------------------------------------------------------------ game end
    def result(self) -> str:
        """'' ongoing | '1-0' | '0-1' | '1/2-1/2'. AUTOMATIC game ends only: mate, stalemate, dead position,
        75-move rule, fivefold repetition. (50-move / threefold are CLAIMABLE: see claimable_draw().)"""
        if not self.legal_moves():
            if self.in_check(): return "0-1" if self.turn == "w" else "1-0"
            return "1/2-1/2"
        return "1/2-1/2" if self._auto_draw() else ""

    def draw_reason(self) -> str:
        """Why the game is drawn automatically ('' if it is not): stalemate | insufficient material | 75-move rule | fivefold repetition."""
        if not self.legal_moves(): return "" if self.in_check() else "stalemate"
        return self._auto_draw()

    def claimable_draw(self) -> str:
        """A player may CLAIM a draw now: '50-move rule' | 'threefold repetition' | ''."""
        if self.halfmove >= 100: return "50-move rule"                 # halfmove counts plies: 100 plies = 50 moves each
        if self._repetitions() >= 3: return "threefold repetition"
        return ""

    def _auto_draw(self) -> str:                                       # assumes the side to move HAS legal moves
        if self._insufficient(): return "insufficient material"
        if self.halfmove >= 150: return "75-move rule"
        if self._repetitions() >= 5: return "fivefold repetition"
        return ""

    def _insufficient(self) -> bool:                                   # K v K, K+minor v K, bishops all on one colour
        rest = [(s, p) for s, p in self.pieces() if p not in "Kk"]
        if not rest: return True
        if len(rest) == 1: return rest[0][1] in "NBnb"
        if all(p in "Bb" for _, p in rest): return len({(s // 8 + s % 8) % 2 for s, _ in rest}) == 1
        return False

    def _repetitions(self) -> int:                                     # how often the current position has occurred
        key = lambda: (tuple(self.squares), self.turn, self.castling, self.ep)
        now, count, undone = key(), 1, []
        for _ in range(self.halfmove):                                 # positions can only repeat since the last irreversible move
            if not self.history: break
            undone.append(self.history[-1][0]); self.unmake_move()
            if key() == now: count += 1
        for m in reversed(undone): self.make_move(m)                   # restore the board exactly
        return count
