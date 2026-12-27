# JetBrains Junie / AI Assistant Project Guidelines — Fearless Desk

## Architecture
- Pure Python 3.12 standard-library backend split into cohesive modules:
  - `fearless_draft/data.py` + `fearless_draft/pro_2026.json` (10,002 real 2026 pro LoL matches, 160 champions, 24 Tier-1 teams, 216 empirical lane counters, 180 empirical teammate synergies)
  - `fearless_draft/engine.py` (20-step Bo5 state machine, exact `5! = 120` bipartite flex solver, 2-ply Expectimax, side-selection advisor, Phase-2 ban threat predictor)
  - `fearless_draft/ingest.py` (live GRID GraphQL client, GRID Series State JSON, Oracle's Elixir CSV, Coach Scrim CSV, 90% Wilson lower bound)
  - `fearless_draft/brief.py` (printable Markdown stage binder generator)
  - `fearless_draft/server.py` (ThreadingHTTPServer REST API + static asset server)
- Zero-build frontend served from `fearless_draft/static/`.
- Do NOT bundle copyrighted third-party game art assets or hardcode API keys.

## Verification Commands
- Unit & HTTP E2E tests: `python -m unittest discover -s tests -v`
- Local server: `python -m fearless_draft.server --port 8787`
- Dataset rebuild from open 2026 pro telemetry: `python scripts/build_pro_dataset.py`

## Coding Standards
- Keep all math scoring functions deterministic and unit-tested.
- Every recommendation must expose a transparent factor breakdown (`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`).
- Partial draft win-probability evaluations must normalize against neutral baseline strength so pick-first turns never produce artificial probability spikes.
