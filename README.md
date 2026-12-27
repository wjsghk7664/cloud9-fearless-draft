[English](README.md) | [한국어](README.ko.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

# FEARLESS DESK v4

**Bo5 Hard Fearless Draft Solver, Official GRID Series State JSON & Oracle's Elixir Scouting Engine, Side Selection Advisor, Enemy Phase-2 Ban Predictor & Editorial Stage War Room for Competitive League of Legends**

Built for the **Cloud9 × JetBrains: Sky's The Limit Hackathon** (*Category: League of Legends Macro Scouting & Draft Management* + *Bonus Track: Best AI-Powered Workflow Story*).

---

## Why FEARLESS DESK?

Under modern **Bo5 Hard Fearless Draft**, every champion picked by *either* team is locked out for the remainder of the series — removing up to **40 champions by Game 5**. Manual coaching spreadsheets break down under a 30-second stage clock when tracking simultaneous role-pool burn-down, triple-flex ambiguity, Bo5 spend-vs-hold opportunity cost, Wilson-filtered sample confidence, damage-profile skew, and opponent macro tendencies.

**FEARLESS DESK v4** replaces ad-hoc coaching spreadsheets with a deterministic, zero-dependency Python 3.12 analytical engine and a Swiss-broadsheet web command desk (**ROOFLINE ATELIER — Skin 02 `EDITORIAL MONOLITH`**).

---

## Key Capabilities

1. **Official 20-Step Pro Draft State Machine (Games 1–5)**
   - Enforces the exact tournament sequence (`6` Phase-1 bans → `6` Phase-1 picks → `4` Phase-2 bans → `4` Phase-2 picks) with instant Undo (`Ctrl+Z`), Side Swap, Reset, Stage 30-Second Clock, and Game Lock-In across a full Bo5 series.
   - Supports **Hard Fearless** (global Bo5 lockout), **Soft Fearless** (team-only lockout), and **Standard Draft** modes.
2. **Exact Bipartite Role Solver (`5! = 120` Permutations) & Live Active Board Edges**
   - Resolves multi-role flex picks (`Rumble`, `Poppy`, `Aurora`, `Maokai`, `Gragas`, `Smolder`, etc.) to optimal `TOP / JGL / MID / BOT / SUP` assignments using player comfort tiers.
   - Surfaces **Live Directed Counter & Synergy Edges** (`COUNTER` / `SYNERGY`) directly inside the Draft Room so coaches immediately verify why win probability moved.
3. **2-Ply Expectimax Recommender + Bo5 Hold-Risk Economy + Turn-by-Turn WP Swing SVG**
   - Ranks Top-5 legal Picks or Bans (`1`–`5` hotkeys) with factor breakdowns (`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`, `lookahead_adj`) plus **Bo5 Fearless Hold-Risk tags** (`BURN · 0S`, `WATCH · 1S`, `SAFE · 2+S`) quantifying Game 4–5 pool depletion cost.
   - Renders an interactive **Broadsheet Win-Probability Swing Curve (Inline Tufte SVG)** with hoverable turn nodes and calibrated partial-draft normalization (zero pick-first artifact).
4. **Native Official GRID Series State JSON + Oracle's Elixir 2025/2026 CSV + Scrim CSV**
   - Parses official **GRID Esports GraphQL `seriesState` JSON** (`games[].draftActions`, `teams[].objectives`, `players[].character`), merging series picks with baseline season pools and **hydrating completed Bo5 games directly into the Fearless Lockout Vault** (e.g., jumping straight to Game 3 with 20 champions locked).
   - Auto-detects **Oracle's Elixir** multi-row match CSVs (`gameid,participantid,void_grubs,golddiffat15,ban1..ban5`) and Coach Scrim CSVs, scoring comfort via **Wilson 90% Lower Bound**.
5. **Bo5 Side Selection Advisor, Enemy Phase-2 Ban Predictor, Pool Burn-Down & Shareable Series Links**
   - **Next-Game Side Selection Advisor**: Weighs remaining unlocked S-tier champions (`tier >= 0.91`), enemy shallow-role pools, and Empirical-Bayes damped side edge to recommend **BLUE B1** vs **RED R5** for Games 2–5.
   - **Enemy Phase-2 Target Ban Predictor**: Forecasts the Top-3 incoming enemy target bans against our unfilled roles before Phase 2 starts.
   - Tracks all 5 players' `STAGE / SCRIM / EMERGENCY` pools, What-If Fearless Tree branches, 1-click **Shareable Bo5 Series Links (`#state=...`)**, printable Coach Binder (`/api/export/brief`), OKLCH **Archival Paper / Stage Dark** toggle, and **`⌘K` / `Ctrl+K`** Command Palette.

---

## Quick Start (CLI or JetBrains PyCharm Pro)

```bash
# 1. Run deterministic unit, GRID JSON, Side Advisor, Ban Predictor & HTTP E2E tests (11/11 tests)
python -m unittest discover -s tests -v

# 2. Launch the local server and open FEARLESS DESK
python -m fearless_draft.server --host 127.0.0.1 --port 8787 --open
```

### JetBrains Tooling Integration

Open this folder directly in **JetBrains PyCharm Pro / IntelliJ IDEA Ultimate**:
- `.idea/runConfigurations/Run_FearlessDraft_Studio.xml` — 1-click run & debug server configuration
- `.idea/runConfigurations/Run_Unit_Tests.xml` — 1-click unittest runner
- `.idea/httpRequests/fearless-desk-api.http` — 1-click native JetBrains HTTP Client workflow (Bootstrap, GRID Bo5 Hydration, Step AI, Coach Binder)
- `.junie/guidelines.md` — structured project rules and verification commands for JetBrains AI / Junie workflows
- See [docs/AI_WORKFLOW_STORY.md](docs/AI_WORKFLOW_STORY.md) for the AI-assisted engineering workflow log.

---

## Verification

Verified locally on Python 3.12 (`python -m unittest discover -s tests -v`):
- **`11/11` tests passing (0 warnings)**: 61-champion damage normalization, triple-flex bipartite matching, Hard Fearless lockout + Fearless Tree branching, 40-champion Game-5 Bo5 simulation, Wilson 90% filtering, GRID Series State JSON ingestion & Game-3 20-lock vault hydration, calibrated WP Swing timeline & active edges, Side Selection Advisor + Phase-2 Ban Predictor + shareable snapshot restore, Oracle's Elixir CSV, Scrim CSV + AD skew warning, and live HTTP API E2E.
- **Browser QA**: Verified at `1440×900` and `1280×900` across Archival Paper & Stage Dark modes, GRID Vault Hydration, SVG hover scrubbing, `⌘K` Command Palette, and all 3 tabs with `0` console errors and `0` horizontal overflow.

## License

MIT License — see [LICENSE](LICENSE).
