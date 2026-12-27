# JetBrains Junie / AI Assistant Project Guidelines — FearlessDraft Studio

## Architecture
- Pure Python 3.12 standard library backend (`fearless_draft/data.py`, `fearless_draft/engine.py`, `fearless_draft/server.py`).
- Zero-build frontend served from `fearless_draft/static/`.
- Do NOT introduce copyrighted third-party Riot Games artwork or external paid APIs.

## Verification Commands
- Unit tests: `python -m unittest discover -s tests -v`
- Local run: `python -m fearless_draft.server --port 8787`

## Coding Standards
- Keep all math scoring functions deterministic and unit-tested.
- Every recommendation must return a transparent factor breakdown (`winprob_delta`, `matchup_ev`, `flex_value`, `pinch_value`).
