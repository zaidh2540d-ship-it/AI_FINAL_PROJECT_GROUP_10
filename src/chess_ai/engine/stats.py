from dataclasses import dataclass


@dataclass
class Stats:                     # PROVIDED. Fill nodes/prunes inside your search; the UI, runner and experiments read them
    nodes: int = 0               # stats.nodes += 1 at every call of your recursive function
    prunes: int = 0              # stats.prunes += 1 every time you cut off on alpha >= beta
    seconds: float = 0.0         # set automatically by search.run_search
