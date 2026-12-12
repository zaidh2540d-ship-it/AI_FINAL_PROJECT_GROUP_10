"""Lookup tables. Square index = row*8 + col, 0 = a8 (top-left), 63 = h1."""


def square_name(sq: int) -> str:
    return "abcdefgh"[sq % 8] + str(8 - sq // 8)          # 0 -> "a8", 63 -> "h1"


# 8 directions as (d_row, d_col): indices 0-3 = rook lines, 4-7 = bishop lines
DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def _ray(sq, dr, dc):
    r, c = divmod(sq, 8)
    out = []
    r, c = r + dr, c + dc
    while 0 <= r < 8 and 0 <= c < 8:                       # walk until the board edge
        out.append(r * 8 + c)
        r, c = r + dr, c + dc
    return out


def _jumps(sq, deltas):
    r, c = divmod(sq, 8)
    return [(r + dr) * 8 + c + dc for dr, dc in deltas if 0 <= r + dr < 8 and 0 <= c + dc < 8]


# RAYS[sq][i] = ordered squares from sq outward in direction i (stop at first blocker when using)
RAYS = [[_ray(s, dr, dc) for dr, dc in DIRS] for s in range(64)]
KING = [_jumps(s, DIRS) for s in range(64)]                # 1-step neighbours
KNIGHT = [_jumps(s, [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]) for s in range(64)]
