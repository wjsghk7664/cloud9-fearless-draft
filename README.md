English | [한국어](README.ko.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

# FEARLESS DESK

**Competitive League of Legends Bo5 Hard Fearless Draft Solver & Macro Scouting Workbench**  
Built for the **Cloud9 × JetBrains: Sky's The Limit Hackathon** (*LoL Macro Scouting & Draft Management* + *Best AI-Powered Workflow Story*).

- **Live Demo (HTTPS)**: https://fearless-desk.onrender.com
- **Repository**: https://github.com/wjsghk7664/cloud9-fearless-draft

> Zero external runtime dependencies (pure Python 3.12 standard library). Grounded in **10,002 real 2026 pro LoL matches** (`160` champions, `24` Tier-1 teams, `216` empirical lane counters, `180` empirical teammate synergies) with live **GRID Esports GraphQL** support.

---

## Core Capabilities

- **Empirical 2026 Pro Corpus (`fearless_draft/pro_2026.json`)**:
  - Compiled by `scripts/build_pro_dataset.py` from `10,002` real 2026 competitive matches (`20,004` team rows, `100,020` player rows).
  - Covers **`160` pro champions** (empirical pick/ban presence, win rates, and multi-role flex distributions), **`24` Tier-1 rosters** across LCS (`Cloud9`, `FlyQuest`, `Team Liquid`, `LYON`, `Sentinels`, `Shopify Rebellion`), LCK (`T1`, `Gen.G`, `Hanwha Life Esports`, `Dplus Kia`, `KT Rolster`, `BNK FEARX`), LEC (`G2 Esports`, `Karmine Corp`, `Movistar KOI`, `Fnatic`, `GiantX`), and LPL (`Bilibili Gaming`, `JD Gaming`, `Top Esports`, `Anyone's Legend`, `Invictus Gaming`, `Weibo Gaming`, `Team WE`).
  - Encodes **`216` directed empirical lane-matchup counters** (`n >= 18`) and **`180` empirical teammate synergies** (`n >= 24`), displayed with live sample sizes (`n`) on the board.
- **Official 20-Step Tournament State Machine (`BB1`–`R5`)**:
  - Enforces Phase 1 and Phase 2 ban/pick rules across **Hard Fearless** (up to 40 globally locked champions by Game 5), **Soft Fearless**, and **Standard** formats, plus Side Swap, Undo (`Ctrl+Z`), Game Lock-In, and a 30-second stage timer.
- **Exact `5! = 120` Bipartite Role Solver & 2-Ply Expectimax**:
  - Exhaustively resolves optimal `TOP / JGL / MID / BOT / SUP` assignments over all 120 permutations for multi-role flex drafts.
  - Ranks Top-5 picks/bans every turn with explicit breakdowns (`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`, `lookahead_adj`) and **Bo5 Hold-Risk economy pills** (`BURN · 0S`, `WATCH · 1S`, `SAFE`).
- **Calibrated Win-Probability Swing Curve & Phase-2 Threat Predictor**:
  - Partial-draft comp strength is centered against a neutral pro-meta baseline (`0.72 × n/5`) so staggered pick order (`B1` / `R1-R2`) never causes pick-first artifacts.
  - Hoverable Tufte SVG timeline tracks every turn's swing; an incoming **Enemy Phase-2 Target Ban Predictor** surfaces the Top-3 bans targeting your open roles.
- **Pool Burn-Down, Empirical-Bayes Side Advisor & Fearless Tree**:
  - Filters small-sample scrim flukes with a one-sided **90% Wilson score lower bound (`z = 1.645`)** across `STAGE`, `SCRIM`, and `EMERGENCY` comfort tiers.
  - Recommends Game `N+1` **Blue B1 vs Red R5 Side Selection** using Empirical-Bayes sample-size damping (`damp = min(1.0, n_games / 10.0)`).
  - Supports **Fearless Tree What-If Branching**, **1-Click Shareable Series Links** (`#state=...`), `⌘K` Command Palette, Archival Paper / Stage Dark modes, and **Printable Coach Binder** export (`/api/export/brief`).
- **Live GRID GraphQL, Authentic 2026 Bo5 Hydration & Oracle's Elixir CSV**:
  - Queries `https://api-op.grid.gg/live-data-feed/series-state/graphql` (`POST /api/grid_live`, header-only `x-api-key`, never stored).
  - Bundles the authentic **`2026-05-23` LCS Playoffs Bo5 (`Cloud9 vs FlyQuest`)** Games 1–2 GRID payload to hydrate Game 3 with 20 locked champions in one click.
  - Auto-detects multi-row **Oracle's Elixir 2026 CSV** and compact **Coach Scrim CSV** uploads.

---

## Project Layout

```text
cloud9-fearless-draft/
├── fearless_draft/
│   ├── data.py              # 2026 empirical corpus loader & team/champion normalization
│   ├── pro_2026.json        # 10,002-match 2026 pro dataset (160 champs, 24 teams, 396 edges)
│   ├── engine.py            # 20-step Bo5 state machine, 5! solver, Expectimax, side advisor
│   ├── ingest.py            # Live GRID GraphQL, GRID JSON, Oracle's Elixir & Scrim CSV parsers
│   ├── brief.py             # Printable Markdown stage binder generator
│   ├── server.py            # Zero-dependency ThreadingHTTPServer REST & static asset server
│   └── static/              # Zero-build HTML / CSS / JS broadsheet workbench
├── scripts/build_pro_dataset.py
├── tests/test_engine.py     # 12 deterministic unit, mock GRID GraphQL & HTTP E2E tests
├── .idea/                   # PyCharm Pro run configs & native HTTP Client (.http)
├── .junie/guidelines.md     # JetBrains AI / Junie architectural contract
├── docs/AI_WORKFLOW_STORY.md
├── Dockerfile
├── render.yaml
└── pyproject.toml
```

---

## Quick Start

```bash
# 1. Run all 12 unit, dataset-integrity, mock GRID GraphQL & HTTP E2E tests
python -m unittest discover -s tests -v

# 2. Launch the web workbench (opens http://127.0.0.1:8787)
python -m fearless_draft.server --host 127.0.0.1 --port 8787 --open
```

### Docker / Cloud Deployment

```bash
docker build -t fearless-desk .
docker run -p 8787:8787 -e PORT=8787 fearless-desk
```

Or deploy directly via the included [`render.yaml`](render.yaml) Blueprint (health check at `GET /api/health`).

---

## JetBrains PyCharm Pro Integration

- `.idea/runConfigurations/Run_Unit_Tests.xml` — executes all `12/12` tests inside PyCharm.
- `.idea/runConfigurations/Run_Fearless_Desk.xml` — starts the local server at `http://127.0.0.1:8787`.
- `.idea/httpRequests/fearless-desk-api.http` — native JetBrains HTTP Client collection for `/api/health`, `/api/bootstrap`, `/api/import_grid`, `/api/auto_step`, and `/api/export/brief`.
- `.junie/guidelines.md` & [`docs/AI_WORKFLOW_STORY.md`](docs/AI_WORKFLOW_STORY.md) — full iterative engineering log for the Best AI-Powered Workflow Story track.

---

## Verification

- `python -m unittest discover -s tests -v`: **`12/12` PASS** (empirical 2026 corpus integrity, Wilson LB, exact `5!` flex matching, 40-lock Game 5 Hard Fearless simulation, Oracle's Elixir & Scrim CSV parsing, authentic `2026-05-23` C9 vs FLY GRID hydration, live GRID GraphQL mock transport, calibrated win-probability timeline, side advisor, Phase-2 ban threats, and live HTTP E2E).

## License

MIT License — see [`LICENSE`](LICENSE). Zero third-party game art assets are bundled.
