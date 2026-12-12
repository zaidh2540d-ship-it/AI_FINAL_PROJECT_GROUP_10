# AI-tool disclosure (tool, purpose, what we changed)
| Date | Tool | Purpose | What we changed / how we verified |
|------|------|---------|-----------------------------------|
| 2026-12-01 | Claude | Generated the environment: `core/` (rules), pixel UI, `runner.py`, tests, experiment scripts, doc templates | Verified with published perft counts (`pytest tests/test_perft.py`); we reviewed it and can explain it |
| | | Core algorithms (`evaluate`, minimax, alpha-beta, ordering) | Written by us. Log any hint/debug help from AI here |
