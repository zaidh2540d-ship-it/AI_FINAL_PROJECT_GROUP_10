from dataclasses import dataclass
from .constants import square_name


@dataclass(frozen=True)          # frozen -> hashable, usable in sets/dicts
class Move:
    frm: int                     # 0..63, 0 = a8
    to: int
    promo: str = ""              # 'q','r','b','n' or ""
    flag: str = ""               # "", "ep", "castle_k", "castle_q", "double"

    def uci(self) -> str:        # e.g. "e2e4", "e7e8q" (handy for logs/debug)
        return square_name(self.frm) + square_name(self.to) + self.promo
