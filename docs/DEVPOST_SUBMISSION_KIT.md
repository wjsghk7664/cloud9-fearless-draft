# Devpost Submission Kit — Fearless Desk

> **Target Event**: Cloud9 × JetBrains: Sky's The Limit Hackathon  
> **Prize Pool**: `$25,000` cash (`$6,000` × 3 category winners, `$2,000` × 3 runners-up, `$1,000` Best AI-Powered Workflow Story)  
> **Deadline**: `2027-01-13 04:00 KST` (Jan 12, 2027 11:00 AM PT)  
> **Target Categories**: *League of Legends Macro Scouting & Draft Management* + *Bonus Track: Best AI-Powered Workflow Story*  
> **Live Demo URL**: https://fearless-desk.onrender.com  
> **Public Repository**: https://github.com/wjsghk7664/cloud9-fearless-draft

---

## 1. Copy-Paste Devpost Form Fields

### Project Name (Title)
```
Fearless Desk
```

### Tagline (Elevator Pitch — max 200 chars)
```
Bo5 Hard Fearless Draft solver & macro scouting desk grounded in 10,002 real 2026 pro LoL matches, live GRID GraphQL, exact 5! flex solving & 2-ply Expectimax.
```

### Built With (Tags)
`python`, `javascript`, `html5`, `css3`, `jetbrains-pycharm`, `jetbrains-junie`, `grid-esports`, `oracles-elixir`, `expectimax`, `league-of-legends`

---

### Inspiration
Competitive League of Legends has shifted into the Bo5 **Hard Fearless Draft** era, where every champion picked by either team in Games 1–4 is locked globally for the rest of the series (up to 40 locked champions entering Game 5). Coaching staffs still juggle ad-hoc spreadsheets under a 30-second draft clock to track remaining Stage-proven player pools, multi-role flex ambiguity, damage-type balance, and live GRID / Oracle's Elixir match feeds. We built **Fearless Desk** to replace fragile draft sheets with a deterministic analytical engine grounded in **10,002 real 2026 competitive matches** and ready for live Bo5 stage prep.

---

### What it does
**Fearless Desk** is a three-tab Bo5 draft workbench and macro scouting broadsheet backed by a zero-dependency Python 3.12 engine:

- **Empirical 2026 Pro Corpus (`10,002` Matches)**: Ships with **`160` real 2026 pro champions** (empirical pick/ban presence, win rates, and role flex distributions), **`24` Tier-1 rosters** across LCS (`Cloud9`, `FlyQuest`, `Team Liquid`, `LYON`, `Sentinels`, `Shopify Rebellion`), LCK (`T1`, `Gen.G`, `HLE`, `DK`, `KT`, `BFX`), LEC (`G2`, `KC`, `MKOI`, `FNC`, `GX`), and LPL (`BLG`, `JDG`, `TES`, `AL`, `IG`, `WBG`, `WE`), plus **`216` empirical lane-matchup counters** (`n >= 18`) and **`180` empirical teammate synergies** (`n >= 24`).
- **Official 20-Step Tournament Draft Machine (`BB1`–`R5`)**: Enforces all 20 competitive ban/pick slots across Phase 1 and Phase 2 for **Hard Fearless**, **Soft Fearless**, and **Standard** formats, with live Side Swap, Undo (`Ctrl+Z`), Game Lock-In across Games 1–5, and a 30-second stage clock.
- **Exact `5! = 120` Bipartite Role Solver**: Exhaustively solves `TOP / JGL / MID / BOT / SUP` assignments over all 120 role permutations using primary/flex fit and team comfort weights.
- **2-Ply Expectimax Recommender, Bo5 Economy & Calibrated Win-Prob Swing**: Ranks Top-5 picks/bans every turn with transparent breakdowns (`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`, `lookahead_adj`), Bo5 Hold-Risk pills (`BURN · 0S` / `WATCH · 1S` / `SAFE`), a live directed Counter & Synergy edge strip with 2026 sample sizes (`n`), an Enemy Phase-2 Target Ban Predictor, and a hoverable Tufte SVG Win-Probability Swing curve normalized against neutral partial-draft baselines.
- **Pool Burn-Down, Side Selection Advisor & Fearless Tree**: Categorizes player comfort pools using a **90% Wilson score lower bound (`z = 1.645`)** into `STAGE` / `SCRIM` / `EMERGENCY` tiers, tracks `G1_LOCK`–`G4_LOCK` burn-down, recommends Game N+1 **Blue vs Red Side Selection** (Empirical-Bayes damped), and supports What-If branching (`save_branch` / `load_branch`) plus 1-click **Shareable Series Links** (`#state=...`).
- **Live GRID Esports GraphQL, Authentic 2026 Bo5 Hydration & Oracle's Elixir CSV**: Queries `https://api-op.grid.gg/live-data-feed/series-state/graphql` (session header-only `x-api-key`), includes the authentic **`2026-05-23` LCS Playoffs Bo5 `Cloud9 vs FlyQuest`** Games 1–2 GRID payload (hydrating directly into Game 3 with 20 global Fearless locks), and auto-parses multi-row Oracle's Elixir 2026 CSVs and Coach Scrim CSVs.
- **Printable Stage Coach Binder**: One-click Markdown & PDF export (`/api/export/brief`) plus `⌘K` Command Palette and Archival Paper / Stage Dark modes.

---

### How we built it
Engineered contract-first inside **JetBrains PyCharm Pro** with `.junie/guidelines.md`, `.idea/runConfigurations/` (`Run_Unit_Tests.xml`, `Run_Fearless_Desk.xml`), and `.idea/httpRequests/fearless-desk-api.http`:

- **Modular Python 3.12 Backend (zero third-party runtime dependencies)**: `fearless_draft/data.py` (+ `pro_2026.json` built via `scripts/build_pro_dataset.py`), `engine.py`, `ingest.py`, `brief.py`, and `server.py`.
- **Zero-Build Frontend (`fearless_draft/static/`)**: Broadsheet HTML/CSS/JS with tabular numerals, inline SVG role glyphs & Tufte win-probability curve, and zero copyrighted game art.
- **Cloud-Ready Packaging**: Ships with `Dockerfile`, `render.yaml`, and `pyproject.toml` with `/api/health` probing and `PORT` env-var binding.
- **Automated Verification (`tests/test_engine.py`)**: `12/12` deterministic unit, real-corpus integrity, mock GRID GraphQL transport, and live HTTP E2E tests.

---

### Challenges we ran into
- **Pick-first win-probability artifacts**: Comparing 1-pick Blue against 0-pick Red created an artificial `+37%` B1 swing on partial boards. Normalizing partial comp strength against a neutral pro-meta baseline (`0.72 * n/5`) calibrated early-turn deltas cleanly (locked by regression test `abs(b1_delta) < 0.12`).
- **Mid-series GRID hydration wiping season pools**: Hydrating a 2-game GRID series initially replaced full-season player pools with just 2 games. Merging GRID series statistics onto each team's 2026 empirical baseline pool resolved the Game 3–5 pinch view.
- **Small-sample fluke distortion**: Raw win rate ranked `1-0` scrim experiments above `12-3` staples; switching to a one-sided 90% Wilson score lower bound stabilized pool readiness rankings.

---

### Accomplishments that we're proud of
- Grounded the entire solver in **`10,002` real 2026 pro LoL matches** (`160` champions, `24` Tier-1 teams, `216` empirical counters, `180` empirical synergies, and real `2026-05-23` C9 vs FLY Bo5 GRID hydration) while keeping **zero runtime pip dependencies**.
- Full 5-game Hard Fearless simulation locking 40 champions by Game 5 with sub-millisecond `5! = 120` flex assignment and real Phase-2 pinch callouts.
- `12/12` passing unit, GraphQL mock-transport, and live HTTP E2E tests runnable directly from JetBrains PyCharm Pro.

---

## 2. Demo Video Shot List (`< 2:45` Total, 1080p 60fps Screen Recording)

| Timestamp | Duration | Screen / Action | Narration Script |
| :--- | :---: | :--- | :--- |
| `0:00–0:20` | 20s | **PyCharm Pro IDE**: Show modular tree (`data.py`, `ingest.py`, `engine.py`, `pro_2026.json`, `.junie/guidelines.md`, `.idea/httpRequests/fearless-desk-api.http`). Run `Run Unit Tests` showing `12/12` green pass. | *"This is Fearless Desk, built in JetBrains PyCharm Pro with zero third-party runtime dependencies. Every champion vector, team roster, counter edge, and synergy pair is compiled from 10,002 real 2026 pro matches, verified by 12 deterministic unit and HTTP tests."* |
| `0:20–0:50` | 30s | **Tab 1 — Stage Draft Room**: Show `2026 PRO CORPUS · 10,002 MATCHES · 160 CHAMPS · 24 TEAMS` provenance, team switcher (`Cloud9`, `FlyQuest`, `T1`, `Gen.G`, `G2`, `BLG`), press `1`–`5` to pick/ban, show exact `5!` role solver, empirical `LIVE EDGES` (`n=...`), and hoverable Win-Prob Swing curve. | *"In the Stage Draft Room, coaches pick across 24 real 2026 Tier-1 teams and 160 champions. Our 2-ply Expectimax recommender displays Bo5 Hold-Risk tags, empirical counter and synergy sample sizes, and a calibrated turn-by-turn win-probability swing curve."* |
| `0:50–1:25` | 35s | **Tab 3 — Live GRID GraphQL & Authentic 2026 C9 vs FLY Hydration**: Click `Load 2026 C9 vs FLY GRID` → `Hydrate GRID Bo5 → Vault`. Show immediate jump to **Game 3** with **20 Fearless-locked champions** from the real `2026-05-23` LCS Playoffs Bo5, plus the live GRID GraphQL query bar and Oracle's Elixir CSV importer. | *"Coaches can pull a live series directly from GRID GraphQL or paste Series State JSON. Hydrating the May 2026 LCS Playoffs Bo5 between Cloud9 and FlyQuest locks all 20 Game 1 and Game 2 champions into the Fearless vault immediately."* |
| `1:25–2:00` | 35s | **Tab 2 — Pool Burn-Down, Side Selection Advisor & Fearless Tree**: Show `STAGE` / `SCRIM` / `EMERGENCY` strikethrough burn-down, Empirical-Bayes Game 3 Blue vs Red Side Advisor, and saving/restoring a What-If branch. | *"In the Burn-Down tab, Wilson-scored comfort pools highlight exactly which open roles are pinched entering Game 3, alongside our Game N+1 Side Selection Advisor and What-If Fearless Tree branches."* |
| `2:00–2:35` | 35s | **Share Link, `⌘K` Palette & Printable Coach Binder**: Click `Share Link`, toggle `Stage Dark`, open `⌘K` palette, and open `Coach Binder` (`/api/export/brief`). | *"Staff sync across laptops with one-click shareable links, navigate by keyboard with Control-K, and print the complete stage brief between games."* |
