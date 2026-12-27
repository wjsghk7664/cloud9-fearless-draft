# Devpost Submission Kit — FearlessDraft Studio v2 (Fearless Desk)

> **Target Event**: Cloud9 × JetBrains: Sky's The Limit Hackathon  
> **Prize Pool**: `$25,000` cash (`$6,000` × 3 category winners, `$2,000` × 3 runners-up, `$1,000` Best AI-Powered Workflow Story)  
> **Deadline**: `2027-01-13 04:00 KST` (Jan 12, 2027 11:00 AM PT)  
> **Target Categories**: *League of Legends Macro Scouting & Draft Management* + *Bonus Track: Best AI-Powered Workflow Story*

---

## 1. Copy-Paste Devpost Form Fields

### Project Name (Title)
```
FearlessDraft Studio v2 (Fearless Desk)
```

### Tagline (Elevator Pitch — max 200 chars)
```
Zero-dependency Bo5 Hard Fearless Draft solver & Oracle's Elixir scouting desk with exact 5! role matching, Wilson confidence pool burn-down, Fearless Tree branching, and 2-ply Expectimax.
```

### Built With (Tags)
`python`, `javascript`, `html5`, `css3`, `jetbrains-pycharm`, `jetbrains-junie`, `oracles-elixir`, `expectimax`, `bipartite-matching`, `league-of-legends`

---

### Inspiration
Competitive League of Legends shifted into the Bo5 **Hard Fearless Draft** era, where every champion picked by either team in earlier games is locked globally for the rest of the series (up to 40 champions removed by Game 5). Coaching staffs still juggle manual spreadsheets during a 30-second draft timer to track remaining player pools, multi-role flex ambiguity, damage-type balance, and multi-row Oracle's Elixir CSV exports. We built **Fearless Desk** to replace fragile draft sheets with an exact, deterministic solver and printable stage binder that runs locally with zero external dependencies.

---

### What it does
**FearlessDraft Studio v2 (Fearless Desk)** is a three-tab Bo5 draft workbench and macro scouting broadsheet powered by a pure Python 3.12 analytical engine:

- **Official 20-Step Tournament Draft Machine (`BB1`–`R5`)**: Enforces all 20 competitive ban/pick slots across Phase 1 and Phase 2 for **Hard Fearless**, **Soft Fearless**, and **Standard** formats, with live Side Swap, Undo (`Ctrl+Z`), Game Lock-In across Games 1–5, and an interactive 30-second stage clock.
- **Exact `5! = 120` Bipartite Role Solver**: Exhaustively solves `TOP / JGL / MID / BOT / SUP` assignments over all 120 role permutations using primary/flex fit and team comfort weights, automatically resolving triple-flex picks (`Rumble`, `Poppy`, `Aurora`, `Maokai`, `Gragas`, `Smolder`).
- **2-Ply Expectimax / Minimax Recommender & Live Stage Callout**: Ranks the Top-5 legal picks or bans every turn with explicit factor breakdowns (`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`, `lookahead_adj`), paired with a single-line **Stage Callout** highlighting Phase-2 pool pinches, `B1` power priorities, and `R5` counters.
- **Wilson Lower-Bound Scoring (`z = 1.645`) & Readiness Tiers**: Filters small-sample scrim flukes (`1-0` never outranks `12-3`) and categorizes each player's champion pool into `STAGE` (`>= 0.90`), `SCRIM` (`0.84–0.89`), and `EMERGENCY` (`< 0.84`) tiers with live Bo5 lockout burn-down (`G1_LOCK`–`G4_LOCK`) and `WARNING`/`CRITICAL` pinch alerts.
- **Fearless Tree What-If Branching**: Lets coaches snapshot draft scenarios (`save_branch`) and jump between branches (`load_branch`) without losing their active series state.
- **Native Multi-Row Oracle's Elixir CSV & Coach Scrim CSV Auto-Ingestion**: Auto-detects official Oracle's Elixir 2025/2026 multi-row match CSVs (`gameid, participantid, void_grubs, golddiffat15, ban1..ban5`) alongside compact coach scrim CSVs, extracting player rosters, `GD@15`, objective control rates, priority bans, and Wilson-scored pools in one click.
- **Swiss Editorial Light/Obsidian UI & Printable Coach Binder**: Built with OKLCH Archival Cotton Paper (Light) and Evening Broadsheet Obsidian (Stage Dark) themes, keyboard shortcuts (`/`, `1`–`5`, `Ctrl+Z`, `⌘K` Command Palette), and one-click Markdown/PDF Coach Binder export (`/api/export/brief`).

---

### How we built it
We engineered the project contract-first inside **JetBrains PyCharm Pro** using `.junie/guidelines.md` and committed `.idea/runConfigurations/` (`Run_Unit_Tests.xml` and `Run_FearlessDraft_Studio.xml`):

- **Backend (`fearless_draft/data.py`, `engine.py`, `server.py`)**: Pure Python 3.12 standard library (`http.server`, `dataclasses`, `csv`, `itertools`, `math`, `unittest`) with zero pip dependencies and zero external API keys required. Includes `61` curated pro-meta champions with normalized AD/AP/True damage splits, 8-axis tactical vectors, directed counter/synergy edges, and `4` regional macro scouting profiles (`Cloud9 Kia`, `FlyQuest / LTA Contender`, `LCK Macro Benchmark`, `LPL Dive Benchmark`).
- **Frontend (`fearless_draft/static/index.html`, `styles.css`, `app.js`)**: Zero-build HTML/CSS/JS broadsheet interface using pure CSS/SVG role glyphs and tabular monospace metrics, with zero copyrighted third-party game art.
- **Verification (`tests/test_engine.py`)**: `8/8` deterministic unit and live HTTP end-to-end tests (`python -B -m unittest discover -s tests -v`, `2.620s`).

---

### Challenges we ran into
- **Multi-row Oracle's Elixir schema normalization**: Real Oracle's Elixir exports mix 5 player rows and 1 aggregate `position="team"` row per side per game, with champion names containing punctuation and spaces (`K'Sante`, `Kai'Sa`, `Renata Glasc`). We built a schema auto-detector and alias normalizer (`normalize_champion_id`) that handles both official exports and compact coach scrim spreadsheets cleanly.
- **Small-sample comfort distortion**: Raw win rate ranked `1-0` pocket picks above proven `12-3` mainstays in scrim blocks. Switching to a one-sided 90% Wilson score lower bound (`z = 1.645`) stabilized readiness tiers immediately.
- **30-second stage readability**: Early cluttered panels slowed draft decisions. Moving to a Swiss Editorial broadsheet layout with a single top Stage Callout, `1`–`5` numeric recommendation hotkeys, and a `⌘K` command palette cut click depth dramatically.

---

### Accomplishments that we're proud of
- Full 5-game Hard Fearless simulation locking 40 unique champions by Game 5 with live per-player pool burn-down and automatic Phase-2 pinch callouts.
- Sub-millisecond exact `5! = 120` bipartite role resolution across triple-flex drafts.
- Native ingestion of official multi-row Oracle's Elixir CSV exports with zero external libraries.
- `8/8` green deterministic unit and live `ThreadingHTTPServer` E2E tests runnable directly from JetBrains PyCharm Pro.

---

### What we learned
- Putting strict architectural invariants in `.junie/guidelines.md` (zero runtime dependencies, transparent score factor breakdowns, mandatory unittest pass) prevents AI-assisted iteration from drifting into brittle UI-first code.
- Separating `STAGE`, `SCRIM`, and `EMERGENCY` tiers makes Fearless Draft pool exhaustion immediately actionable for coaches rather than showing a flat list of champion counts.

---

### What's next
- Direct Riot Esports / GRID live draft WebSocket adapter for automated real-time board sync.
- Multi-patch champion meta profile versioning (`data_patch_*.json`) and side-by-side Fearless Tree branch diff view.

---

## 2. Faceless Demo Video Plan (`< 2:45` Total, 1080p 60fps Screen Recording)

> No camera/face required. Record desktop screen (`1920×1080`) with crisp voiceover or clean TTS + minimal on-screen step captions.

| Timestamp | Duration | Screen / Action | Narration Script (Read Verbatim) |
| :--- | :---: | :--- | :--- |
| `0:00–0:20` | 20s | **PyCharm Pro IDE**: Show repo tree (`.idea/runConfigurations/`, `.junie/guidelines.md`, `fearless_draft/`). Click `Run Unit Tests` and show `8/8` green test pass (`2.620s`). | *"This is Fearless Desk, built in JetBrains PyCharm Pro with zero external dependencies. Our JetBrains Junie guidelines lock deterministic math invariants, and our PyCharm test runner verifies 8 unit and HTTP end-to-end tests in under three seconds."* |
| `0:20–0:45` | 25s | **Launch `Run FearlessDraft Studio`**: Browser opens `http://127.0.0.1:8787` in Light (`Archival Paper`) mode. Toggle `Stage Dark` briefly and switch back. Point to the top `Stage Callout`, 20-step slot labels (`BB1`–`R5`), and `30s` draft clock. | *"Launching the PyCharm server config opens Fearless Desk, a Swiss editorial draft broadsheet with both archival light and stage-dark modes. Every turn maps to official slots from BB1 to R5, driven by a live Stage Callout and 30-second draft clock."* |
| `0:45–1:15` | 30s | **Tab 1 — Stage Draft Room**: Press keys `1`, `2`, `1` to pick/ban recommendations; pick flex champions (`Rumble`, `Poppy`, `Aurora`) and show the exact `5! = 120` bipartite role solver reassigning lanes and updating AD/AP split and win probability. Click `Fork Branch` to save a scenario. | *"On every turn, our 2-ply Expectimax recommender scores legal picks and bans across matchup EV, synergy, flex masking, and opponent pool pinch. As flex picks enter the board, our exact 5-factorial bipartite solver resolves optimal roles in real time. Coaches can fork What-If branches at any step."* |
| `1:15–1:45` | 30s | **Bo5 Hard Fearless Burn-Down**: Click `Sim Game` → `Blue Won → Advance Game` across Games 1–4 into Game 5 (40 champions locked). Open **Tab 2 (`Pool Burn-Down & Fearless Tree`)** showing `STAGE`/`SCRIM`/`EMERGENCY` strikethrough locks, `CRITICAL` pinch badges, and restoring a saved branch. | *"Advancing through Games 1 to 4 under Hard Fearless locks 40 champions into the global vault. In the Burn-Down tab, coaches immediately see which opponent players have zero Stage-proven picks left, and can restore saved Fearless Tree branches with one click."* |
| `1:45–2:15` | 30s | **Tab 3 — Macro Scouting & Oracle's Elixir CSV**: Click `Load Oracle's Elixir Sample` → `Ingest CSV`. Show auto-detected `oracles_elixir` format, parsed Cloud9 Kia roster (`Thanatos`, `Blaber`, `Loki`, `Zven`, `Vulcan`), `GD@15`, Voidgrubs rate, and Wilson `z=1.645` comfort scores updating the Head-to-Head telemetry bars. | *"In the Scouting tab, coaches paste raw multi-row Oracle's Elixir match CSVs or scrim sheets. Fearless Desk auto-detects the schema, extracts rosters and GD-at-15, and ranks champion pools with a 90 percent Wilson lower bound so one-game flukes never distort stage prep."* |
| `2:15–2:40` | 25s | **Coach Binder & `⌘K` Command Palette**: Press `Ctrl+K` to show the Coach Command Palette, then click `Coach Binder` to open the printable Markdown brief (`/api/export/brief`). End on the clean Stage Draft Room view. | *"Between games, press Control-K for instant commands or open the printable Coach Binder to copy or export the full Bo5 brief in Markdown. Pure Python 3.12, zero dependencies, built for real Bo5 stage workflows."* |

---

## 3. JetBrains PyCharm Pro Screenshot Checklist (For Devpost Gallery & Bonus Track)

Capture and attach these 4 screenshots to Devpost (especially important for the `$1,000 Best AI-Powered Workflow Story` bonus track):
1. **PyCharm Pro IDE + Green Test Runner**: Split view with `.junie/guidelines.md` + `fearless_draft/engine.py` on top and `Run Unit Tests` tool window showing **`8 passed (2.62s)`** at the bottom.
2. **Fearless Desk — Stage Draft Room (Archival Paper Light)**: Mid-draft Game 3 board showing `Stage Callout`, Top-5 Expectimax cards, `5!` role locks, and AD/AP composition bars.
3. **Fearless Desk — Pool Burn-Down & Fearless Tree (Stage Dark)**: Game 4/5 Hard Fearless state showing `STAGE`/`SCRIM`/`EMERGENCY` strikethrough burn-down, `CRITICAL` pinch tags, saved branches, and locked vault games.
4. **Fearless Desk — Oracle's Elixir CSV Ingestion + Printable Coach Binder**: Tab 3 showing successful `oracles_elixir` ingestion status banner + the Coach Binder Markdown preview modal.
