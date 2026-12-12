"""PROVIDED. Loads test positions from experiments/positions/*.fen (line 1 '# description', line 2 FEN)."""
from pathlib import Path

POS_DIR = Path(__file__).resolve().parents[2] / "experiments" / "positions"


def load_positions() -> dict:
    """Returns {name: fen}, sorted by name. Add your own: drop a new .fen file in experiments/positions/."""
    out = {}
    for f in sorted(POS_DIR.glob("*.fen")):
        lines = [l.strip() for l in f.read_text().splitlines() if l.strip() and not l.startswith("#")]
        out[f.stem] = lines[0]
    return out
