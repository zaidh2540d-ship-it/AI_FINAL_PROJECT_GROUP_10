# TODO order (the "grader" is `pytest tests/test_engine.py -v`; skipped = TODO not written yet)

| # | TODO | File | Owner | Done when (command) |
|---|------|------|-------|---------------------|
| 7a | `evaluate` material only | `engine/evaluation.py` | Eval | `pytest -k evaluate` passes; UI panel shows `eval +x.xx` |
| 7b | piece-square tables | `engine/evaluation.py` | Eval | same tests still pass (colour symmetry!) |
| 8  | `minimax` | `engine/minimax.py` | Engine | `pytest -k minimax` passes; `python runner.py bestmove -a minimax -d 2` |
| 9  | `alphabeta` | `engine/alphabeta.py` | Engine | `pytest -k alphabeta`: same score as minimax, fewer nodes |
| 10 | `order_moves` + `alphabeta_ordered` | `engine/ordering.py`, `alphabeta.py` | Engine | `pytest -k ordered` passes |

Find open work: `grep -rn "TODO(" src/`   |   See the numbers: `python runner.py compare -d 3`

## Extensions (originality bonus, only after 7-10 pass)
Iterative deepening with a time limit, quiescence search, Zobrist transposition table (`engine/transposition.py`),
killer moves, a better evaluation (king safety, mobility). Each = one new function + one line in `search.REGISTRY`,
then compare it in `experiments/run_benchmarks.py`.

## Provided (do NOT edit; ask the team if you must)
`core/*` (rules), `engine/search.py`, `engine/helpers.py`, `engine/stats.py`, `ui/*`, `runner.py`, `tests/`.
