"""Printable between-game stage binder generator for coaching staff."""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List

from .data import CHAMPION_BY_ID, DATASET_META

if TYPE_CHECKING:
    from .engine import SeriesState


def generate_coach_brief_markdown(state: "SeriesState") -> str:
    snap = state.to_dict()
    a = snap["analysis"]
    bp = a["blue_profile"]
    rp = a["red_profile"]
    matches_n = DATASET_META.get("total_matches", 0)
    champs_n = DATASET_META.get("champion_count", 0)

    lines = [
        f"# FEARLESS DESK — Bo5 Coach Stage Binder (Game {state.current_game})",
        "",
        f"- **Dataset Baseline**: `2026 Pro Corpus` (`{matches_n:,}` matches · `{champs_n}` champions)",
        f"- **Format**: `{state.mode}` · **Stage Callout**: {a['stage_callout']['headline']}",
        f"- **Blue Side**: **{bp['name']}** (`Blue WR {int(bp['stats']['blue_winrate'] * 100)}%` · `GD@15 {bp['stats'].get('gd15_avg', 0):+d}g` · `Grubs {int(bp['stats']['first_grubs_rate'] * 100)}%`)",
        f"- **Red Side**: **{rp['name']}** (`Red WR {int(rp['stats']['red_winrate'] * 100)}%` · `GD@15 {rp['stats'].get('gd15_avg', 0):+d}g` · `Drake {int(rp['stats']['first_dragon_rate'] * 100)}%`)",
        f"- **Live Win Probability**: Blue **`{a['blue_win_prob'] * 100:.1f}%`** vs Red **`{a['red_win_prob'] * 100:.1f}%`** (`Matchup EV {a['matchup_ev']:+.3f}`)",
        "",
        "## 1. Current Game Board",
        f"- **Blue Bans**: {', '.join(CHAMPION_BY_ID[c].name for c in state.blue_bans) or 'None'}",
        f"- **Red Bans**: {', '.join(CHAMPION_BY_ID[c].name for c in state.red_bans) or 'None'}",
        f"- **Blue Picks**: {', '.join(CHAMPION_BY_ID[c].name for c in state.blue_picks) or 'None'}",
        f"- **Red Picks**: {', '.join(CHAMPION_BY_ID[c].name for c in state.red_picks) or 'None'}",
        "",
        "## 2. Bo5 Fearless Lockout Vault",
        f"- **Globally Locked Champions**: `{len(snap['fearless_locked']['BLUE'])}`",
    ]
    if snap["fearless_locked"]["BLUE"]:
        by_game: Dict[int, List[str]] = {}
        for cid, gn in snap["fearless_locked"]["BLUE"].items():
            by_game.setdefault(gn, []).append(CHAMPION_BY_ID[cid].name)
        for gn in sorted(by_game):
            lines.append(f"  - **Game {gn}**: {', '.join(by_game[gn])}")

    lines.extend(["", "## 3. Top-5 Expectimax Recommendations"])
    if a["recommendations"]:
        for idx, rec in enumerate(a["recommendations"], 1):
            lines.append(
                f"{idx}. **{rec['name']}** (`{rec['score']:+.3f}`, `{'/'.join(rec['roles'])}`) — {rec['reason']}"
            )
    else:
        lines.append("- Game draft complete (20/20).")

    lines.extend(["", "## 4. Open-Role Fearless Pinch Watch & Side Selection"])
    sa = a.get("side_advisor", {})
    if sa:
        lines.append(
            f"- **Game {sa.get('target_game')} Side Selection**: Recommend **{sa.get('recommended_side')} SIDE** "
            f"(`{sa.get('confidence_pct')}%` confidence) — {sa.get('rationale')}"
        )
    for side in ("BLUE", "RED"):
        risky = [p for p in a["pinch_alerts"][side] if p["severity"] in ("CRITICAL", "WARNING")]
        if risky:
            lines.append(
                f"- **{side}**: "
                + ", ".join(
                    f"{p['role']} ({p['player']}: {p['severity']}, {p['remaining_stage_count']} Stage left)"
                    for p in risky
                )
            )
        else:
            lines.append(f"- **{side}**: Healthy Stage-proven pool depth across all open roles.")

    return "\n".join(lines) + "\n"
