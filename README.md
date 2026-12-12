# Chess Engine (Minimax + Alpha-Beta) - CS220 AI Project

Pixel-art chess in Python (pygame-ce). Rules, UI and test harness are provided; the AI algorithms are our TODOs.

## Setup
```bash
python -m venv .venv && .venv\Scripts\activate        # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```
## Run
```bash
python main.py            # main menu -> setup (players, AI algorithm/depth, colours) -> play
pytest                    # perft + draw rules + TODO tests (skipped = not written yet)
python runner.py compare -d 3                            # minimax vs alpha-beta table
python experiments/run_benchmarks.py && python experiments/make_plots.py
python main.py --white human --black alphabeta --depth 3 # optional shortcut: skip the menus
```
In game: click = move | H offer/claim draw | U undo | R new | A switch AI | D depth | Esc back to setup.
Draw rules: stalemate, dead position, 75-move and fivefold repetition are automatic; threefold repetition and the 50-move rule can be claimed; a draw can be offered (an AI accepts if it is not ahead).

## Results
_(fill in: benchmark table, plots from `experiments/plots/`, self-play results)_

See `docs/TODO_ORDER.md` for who does what, `docs/MASTER_PROMPT.md` for the AI-assistant prompt.
