"""Pixel Chess:  python main.py   -> main menu -> setup screen -> play.
Optional shortcut that skips the menus:  python main.py --white human --black alphabeta --depth 3"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))   # lets `python main.py` find chess_ai without installing

from chess_ai.engine import search  # noqa: E402
from chess_ai.ui.app import App     # noqa: E402

KINDS = ["human"] + search.available()                    # new algorithms in search.REGISTRY show up here automatically
ap = argparse.ArgumentParser()
ap.add_argument("--white", choices=KINDS)
ap.add_argument("--black", choices=KINDS)
ap.add_argument("--depth", type=int, default=3)
ap.add_argument("--scale", type=int, default=None, help="pixel size (auto by default); use 3 on small screens")
ap.add_argument("--windowed", action="store_true", help="open in a window instead of fullscreen")
a = ap.parse_args()
app = App(a.scale, fullscreen=not a.windowed)
if a.white or a.black:                                    # shortcut: skip menu and setup
    app.start_game({"kind": a.white or "human", "depth": a.depth}, {"kind": a.black or "random", "depth": a.depth})
app.run()
