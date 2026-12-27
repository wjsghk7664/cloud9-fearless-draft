# AI-Powered Workflow Story: Iterative Adversarial Engineering of FEARLESS DESK v4 with JetBrains PyCharm Pro & Junie

> Submission companion for the **Cloud9 × JetBrains: Sky's The Limit Hackathon** (*Category: League of Legends Macro Scouting & Draft Management* + *Bonus Track: Best AI-Powered Workflow Story*).

## 1. The Coaching Bottleneck We Started From

Under competitive Bo5 **Hard Fearless Draft**, every champion picked by either team in Games 1 through 4 is locked globally for the rest of the series (up to **40 locked champions entering Game 5**). Manual coaching spreadsheets fail under a 30-second draft clock across five real operational dimensions:

1. **Multi-role flex ambiguity** (`Rumble`, `Poppy`, `Aurora`, `Maokai`, `Gragas`, `Smolder`) where 2–3 early picks leave multiple lane mappings open.
2. **Bo5 series economy ("Spend Now vs Hold for G4–G5")** where spending a player's last Stage-proven comfort pick in Game 2 creates an irreversible pinch trap in Games 4–5.
3. **Phase-2 surgical target bans** where opponents snipe an unfilled role's remaining comfort champions right after Phase 1.
4. **Game N+1 side selection** where Blue B1 power-pick leverage declines as S-tier picks burn out while Red R5 counter-pick value climbs.
5. **Real esports feed heterogeneity** across official **GRID Series State JSON**, **Oracle's Elixir 2025/2026 multi-row CSV**, and internal **Coach Scrim CSV** logs.

## 2. Contract-First Co-Engineering + Adversarial Audit Loops in JetBrains PyCharm Pro

Instead of shipping a single-pass AI mockup, we ran **four structured engineering & adversarial self-audit cycles** anchored in **JetBrains PyCharm Pro**, `.junie/guidelines.md`, `.idea/runConfigurations/`, and `.idea/httpRequests/fearless-desk-api.http`:

### Cycle 1–2: Mathematical Core & Editorial Monolith Redesign
- Locked zero external runtime dependencies (pure Python 3.12 stdlib) and deterministic unit verification in `.junie/guidelines.md`.
- Built exact `5! = 120` bipartite flex matching, Wilson 90% lower-bound small-sample filtering (`z = 1.645`), `STAGE / SCRIM / EMERGENCY` pool tiering, 2-ply Expectimax top-5 recommendations, and **Editorial Monolith** dual-polarity OKLCH broadsheet UI (`Archival Paper` / `Stage Dark` + `⌘K` Command Palette).

### Cycle 3: Native GRID Series State JSON + Adversarial Catch of Real Domain Bugs
During our live browser adversarial audit acting as a Cloud9 Head Coach, our automated review caught **two subtle analytical bugs that unit tests alone had missed**:
1. **Staggered-Turn Pick-First Win-Probability Artifact (`+37.1%` at B1)**: Comparing an empty Red side (`0.0`) against a 1-pick Blue side (`~0.72`) created a massive artificial B1 swing on the Win-Probability Timeline. **Fix**: Normalized partial draft scores against neutral pro-meta comp strength (`(comp_score - 0.72) * (n / 5.0)`), verified with a hard regression assertion (`abs(b1_delta) < 12%`) in `tests/test_engine.py`.
2. **GRID Bo5 Hydration Pool Wipe**: Hydrating a 2-game GRID Series JSON initially initialized player comfort pools *only* from the 2 played games—causing all 10 players to show `0S` remaining when entering Game 3. **Fix**: Merged live GRID series stats onto baseline season pools so Game 1–2 locks burn down realistic 6–8 champion player pools.

### Cycle 4: Pro Coach Endgame Tools + Native JetBrains HTTP Client
- Added **Game N+1 Side Selection Advisor** (`BLUE` vs `RED` based on unlocked S-tier pool size + enemy shallow roles + historical side edge).
- Added **Enemy Phase-2 Target Ban Predictor** (`predict_enemy_phase2_bans`) highlighting the Top-3 incoming ban threats before Phase 2 starts.
- Added **1-Click Shareable Draft State Links** (`#state=...` URL hash + `/api/restore_snapshot`) for instant multi-laptop staff sync.
- Committed **`.idea/httpRequests/fearless-desk-api.http`** so JetBrains judges can execute live GRID hydration, Expectimax stepping, and Coach Binder export directly from PyCharm Pro / IntelliJ IDEA.

## 3. Executable JetBrains IDE Artifacts
- `.idea/runConfigurations/Run_Unit_Tests.xml` — executes **`11/11` passing tests** (`tests/test_engine.py`, `0` warnings).
- `.idea/runConfigurations/Run_FearlessDraft_Studio.xml` — launches `http://127.0.0.1:8787` inside PyCharm's Run/Debug console.
- `.idea/httpRequests/fearless-desk-api.http` — 1-click native JetBrains HTTP Client workflow.
- `.junie/guidelines.md` — reproducible coding & verification contract for JetBrains AI / Junie.
