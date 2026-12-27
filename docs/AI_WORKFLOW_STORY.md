# AI-Powered Workflow Story: Iterative Engineering of Fearless Desk with JetBrains PyCharm Pro & Junie

> Submission companion for the **Cloud9 × JetBrains: Sky's The Limit Hackathon** (*Category: League of Legends Macro Scouting & Draft Management* + *Bonus Track: Best AI-Powered Workflow Story*).

## 1. The Coaching Bottleneck

Under competitive Bo5 **Hard Fearless Draft**, every champion picked by either team in Games 1 through 4 is locked globally for the rest of the series (up to **40 locked champions entering Game 5**). Manual coaching spreadsheets break down under a 30-second stage timer across five real operational dimensions:

1. **Multi-role flex ambiguity** (`Ambessa`, `Poppy`, `Aurora`, `Jayce`, `Anivia`) where early Phase-1 picks mask final lane assignments.
2. **Bo5 series economy ("Spend Now vs Hold for G4–G5")** where burning a player's final Stage-proven pick in Game 2 leaves a pinch trap in Games 4–5.
3. **Phase-2 target bans** where opponents snipe an open role's last comfort picks right after Phase 1.
4. **Game N+1 side selection** where Blue B1 power-pick value declines as S-tier picks burn out while Red R5 counter-pick leverage climbs.
5. **Feed heterogeneity** across live **GRID Esports GraphQL**, **GRID Series State JSON**, **Oracle's Elixir 2026 multi-row CSV**, and internal **Coach Scrim CSV** logs.

## 2. Contract-First Co-Engineering + Adversarial Audit Loops in JetBrains PyCharm Pro

Instead of shipping a single-pass demo, we ran **five structured engineering and adversarial audit cycles** anchored in **JetBrains PyCharm Pro**, `.junie/guidelines.md`, `.idea/runConfigurations/`, and `.idea/httpRequests/fearless-desk-api.http`:

### Cycles 1–2: Mathematical Core & Editorial Broadsheet Architecture
- Enforced zero external runtime dependencies (pure Python 3.12 stdlib) and deterministic regression assertions inside `.junie/guidelines.md`.
- Implemented exact `5! = 120` bipartite role assignment, one-sided 90% Wilson lower-bound comfort scoring (`z = 1.645`), `STAGE / SCRIM / EMERGENCY` readiness tiering, 2-ply Expectimax Top-5 recommendations, and a dual-polarity broadsheet UI (`Archival Paper` / `Stage Dark` + `⌘K` Command Palette).

### Cycle 3: Adversarial Catch of Two Real Analytical Bugs
Running live browser QA as a coaching staff surfaced **two subtle domain flaws that naive unit tests missed**:
1. **Staggered-Turn Pick-First Win-Probability Artifact (`+37.1%` at B1)**: Comparing an empty Red side (`0.0`) against a 1-pick Blue side (`~0.72`) inflated the B1 turn delta. **Fix**: Normalized partial draft comp scores against neutral pro-meta baseline strength (`(comp_score - 0.72) * (n / 5.0)`), locked with a hard regression assertion (`abs(b1_delta) < 0.12`).
2. **GRID Bo5 Hydration Pool Wipe**: Hydrating a 2-game GRID JSON initially populated player pools *only* from those 2 played games—causing all 10 players to show `0S` remaining on Game 3. **Fix**: Merged live GRID series telemetry onto each team's full 2026 baseline profile so Game 1–2 locks burn down realistic season pools.

### Cycle 4: Pro Coaching Endgame Tools & Empirical-Bayes Calibration
- Added **Game N+1 Side Selection Advisor** with Empirical-Bayes sample-size damping (`damp = min(1.0, n_games / 10.0)`) so a 2-game series never claims a `+100%` side edge.
- Added **Enemy Phase-2 Target Ban Predictor** (`predict_enemy_phase2_bans`), **1-Click Shareable Series Links** (`#state=...` + `/api/restore_snapshot`), and **`.idea/httpRequests/fearless-desk-api.http`** for native JetBrains HTTP Client execution.

### Cycle 5: Real 2026 Pro Corpus (`10,002` Matches), Live GRID GraphQL & Modular Refactor
- Built `scripts/build_pro_dataset.py` to compile **`fearless_draft/pro_2026.json`** directly from **`10,002` real 2026 pro LoL matches (`20,004` team rows, `100,020` player rows)**:
  - **`160` real 2026 pro champions** (empirical pick/ban presence, win rate, and role flex distributions)
  - **`24` Tier-1 teams** across LCS (`Cloud9`, `FlyQuest`, `Team Liquid`, `LYON`, `Sentinels`, `Shopify Rebellion`), LCK (`T1`, `Gen.G`, `Hanwha Life Esports`, `Dplus Kia`, `KT Rolster`, `BNK FEARX`), LEC (`G2 Esports`, `Karmine Corp`, `Movistar KOI`, `Fnatic`, `GiantX`), and LPL (`Bilibili Gaming`, `JD Gaming`, `Top Esports`, `Anyone's Legend`, `Invictus Gaming`, `Weibo Gaming`, `Team WE`)
  - **`216` empirical lane-matchup counter edges** (`n >= 18`) and **`180` empirical teammate synergy edges** (`n >= 24`)
  - **Authentic `2026-05-23` LCS Playoffs Bo5 `Cloud9 vs FlyQuest` Games 1 & 2** formatted in GRID Series State JSON
- Split the 1,440-line monolith into cohesive modules (`data.py`, `ingest.py`, `brief.py`, `engine.py`, `server.py`), added a live **GRID GraphQL client** (`fetch_live_grid_series` -> `POST /api/grid_live`), and packaged `Dockerfile`, `render.yaml`, and `pyproject.toml`.

## 3. Executable JetBrains IDE Artifacts
- `.idea/runConfigurations/Run_Unit_Tests.xml` — executes **`12/12` passing tests** (`tests/test_engine.py`).
- `.idea/runConfigurations/Run_Fearless_Desk.xml` — launches `http://127.0.0.1:8787` inside PyCharm's Run/Debug console.
- `.idea/httpRequests/fearless-desk-api.http` — 1-click native JetBrains HTTP Client workflow.
- `.junie/guidelines.md` — reproducible architecture & verification contract for JetBrains AI / Junie.
