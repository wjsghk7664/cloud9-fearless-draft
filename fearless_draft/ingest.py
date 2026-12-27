"""External esports telemetry ingestion: GRID Live GraphQL, GRID JSON, Oracle's Elixir, and Scrim CSV."""

from __future__ import annotations

import csv
import io
import json
import math
import re
import urllib.error
import urllib.request
from typing import Dict, List, Optional

from .data import ROLES, match_team_profile, normalize_champion_id

GRID_LIVE_GRAPHQL_URL = "https://api-op.grid.gg/live-data-feed/series-state/graphql"

GRID_SERIES_STATE_QUERY = """
query SeriesState($seriesId: ID!) {
  seriesState(id: $seriesId) {
    id
    format
    games {
      sequenceNumber
      finished
      draftActions {
        sequenceNumber
        type
        drafter { id type }
        character { name }
      }
      teams {
        id
        name
        side
        won
        netWorth
        objectives { type }
        players {
          nickname
          character { name }
        }
      }
    }
  }
}
""".strip()

_OE_ROLE_MAP = {
    "top": "TOP",
    "jng": "JGL",
    "jgl": "JGL",
    "jungle": "JGL",
    "mid": "MID",
    "bot": "BOT",
    "adc": "BOT",
    "sup": "SUP",
    "support": "SUP",
}

_SERIES_ID_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")


def wilson_lower_bound(wins: int, games: int, z: float = 1.645) -> float:
    """One-sided 90% Wilson score lower bound so small-sample flukes do not outrank staples."""
    if games <= 0:
        return 0.50
    p = wins / games
    denom = 1.0 + (z * z) / games
    center = p + (z * z) / (2.0 * games)
    margin = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * games)) / games)
    return round(max(0.0, min(1.0, (center - margin) / denom)), 4)


def _parse_oracles_elixir_csv(rows: List[Dict[str, str]], target_team: Optional[str]) -> Dict:
    team_names = sorted({(r.get("teamname") or "").strip() for r in rows if (r.get("teamname") or "").strip()})
    if not team_names:
        raise ValueError("Oracle's Elixir CSV has no 'teamname' values.")

    chosen_team = target_team.strip() if target_team and target_team.strip() in team_names else team_names[0]
    team_rows = [r for r in rows if (r.get("teamname") or "").strip() == chosen_team]
    by_game: Dict[str, List[Dict[str, str]]] = {}
    for r in team_rows:
        gid = (r.get("gameid") or f"row_{len(by_game)}").strip()
        by_game.setdefault(gid, []).append(r)

    blue_g = blue_w = red_g = red_w = 0
    grubs_hits = dragons = heralds = towers = 0
    gd15_vals: List[float] = []
    dur_vals: List[float] = []
    role_counts: Dict[str, Dict[str, int]] = {r: {} for r in ROLES}
    role_wins: Dict[str, Dict[str, int]] = {r: {} for r in ROLES}
    roster: Dict[str, str] = {r: r for r in ROLES}
    ban_counts: Dict[str, int] = {}

    for grows in by_game.values():
        agg = next((r for r in grows if (r.get("position") or "").strip().lower() == "team"), grows[0])
        side = (agg.get("side") or "Blue").strip().upper()
        win = (agg.get("result") or "0").strip() in ("1", "W", "w", "true", "True")
        if side.startswith("B"):
            blue_g += 1
            blue_w += int(win)
        else:
            red_g += 1
            red_w += int(win)

        try:
            vg = float(agg.get("void_grubs") or 0)
            ovg = float(agg.get("opp_void_grubs") or 0)
            grubs_hits += int(vg > ovg or (vg >= 3 and ovg == 0))
        except ValueError:
            pass
        dragons += int((agg.get("firstdragon") or "0").strip() in ("1", "true", "True"))
        heralds += int((agg.get("firstherald") or "0").strip() in ("1", "true", "True"))
        towers += int((agg.get("firsttower") or "0").strip() in ("1", "true", "True"))
        if agg.get("golddiffat15"):
            try:
                gd15_vals.append(float(agg["golddiffat15"]))
            except ValueError:
                pass
        if agg.get("gamelength"):
            try:
                gl = float(agg["gamelength"])
                dur_vals.append(gl / 60.0 if gl > 120 else gl)
            except ValueError:
                pass

        for bkey in ("ban1", "ban2", "ban3", "ban4", "ban5"):
            cid = normalize_champion_id(agg.get(bkey) or "")
            if cid:
                ban_counts[cid] = ban_counts.get(cid, 0) + 1

        for pr in grows:
            pos = _OE_ROLE_MAP.get((pr.get("position") or "").strip().lower())
            if not pos:
                continue
            pname = (pr.get("playername") or "").strip()
            if pname:
                roster[pos] = pname
            cid = normalize_champion_id(pr.get("champion") or "")
            if cid:
                role_counts[pos][cid] = role_counts[pos].get(cid, 0) + 1
                role_wins[pos][cid] = role_wins[pos].get(cid, 0) + int(win)

    n = max(1, len(by_game))
    comfort: Dict[str, Dict[str, float]] = {r: {} for r in ROLES}
    for role in ROLES:
        for cid, cnt in role_counts[role].items():
            w = role_wins[role].get(cid, 0)
            lb = wilson_lower_bound(w, cnt)
            comfort[role][cid] = round(min(0.97, 0.78 + 0.16 * lb + 0.025 * min(cnt, 4)), 3)

    top_bans = [cid for cid, _ in sorted(ban_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]]
    slug = "oe_" + "".join(ch for ch in chosen_team.lower() if ch.isalnum())[:20]
    avg_gd15 = int(round(sum(gd15_vals) / len(gd15_vals))) if gd15_vals else 0
    return {
        "id": slug or "oe_imported",
        "name": f"{chosen_team} (Oracle's Elixir)",
        "tag": chosen_team[:3].upper(),
        "region": "Oracle's Elixir CSV",
        "playstyle": f"Ingested {n} Oracle's Elixir games · GD@15 {avg_gd15:+d}g · Grubs {int(round(grubs_hits / n * 100))}%",
        "roster": roster,
        "stats": {
            "games_sampled": n,
            "blue_winrate": round(blue_w / blue_g, 3) if blue_g else 0.5,
            "red_winrate": round(red_w / red_g, 3) if red_g else 0.5,
            "first_grubs_rate": round(grubs_hits / n, 3),
            "first_dragon_rate": round(dragons / n, 3),
            "herald_rate": round(heralds / n, 3),
            "first_tower_rate": round(towers / n, 3),
            "gd15_avg": avg_gd15,
            "g12_winrate": round((blue_w + red_w) / n, 3),
            "g35_winrate": round((blue_w + red_w) / n, 3),
            "avg_duration_min": round(sum(dur_vals) / len(dur_vals), 1) if dur_vals else 32.0,
        },
        "priority_bans": top_bans,
        "comfort": comfort,
        "source_format": "oracles_elixir",
        "available_teams": team_names,
    }


def import_scrim_csv(team_id: str, team_name: str, csv_text: str) -> Dict:
    """Auto-detecting CSV importer supporting both Oracle's Elixir and coaching scrim exports."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    fieldnames = {f.strip().lower() for f in (reader.fieldnames or [])}
    rows = list(reader)
    if not rows:
        raise ValueError("CSV contains no data rows.")

    if {"gameid", "position", "champion", "teamname"}.issubset(fieldnames):
        return _parse_oracles_elixir_csv(rows, target_team=team_name)

    blue_g = blue_w = red_g = red_w = 0
    grubs = dragons = heralds = towers = 0
    dur_total = 0.0
    gd15_total = 0.0
    role_counts: Dict[str, Dict[str, int]] = {r: {} for r in ROLES}
    role_wins: Dict[str, Dict[str, int]] = {r: {} for r in ROLES}
    ban_counts: Dict[str, int] = {}

    for row in rows:
        side = (row.get("side") or "BLUE").strip().upper()
        win = (row.get("result") or "W").strip().upper().startswith("W")
        if side.startswith("B"):
            blue_g += 1
            blue_w += int(win)
        else:
            red_g += 1
            red_w += int(win)
        grubs += int(str(row.get("first_grubs", "0")).strip().lower() in ("1", "true", "yes", "y"))
        dragons += int(str(row.get("first_dragon", "0")).strip().lower() in ("1", "true", "yes", "y"))
        heralds += int(str(row.get("herald", "0")).strip().lower() in ("1", "true", "yes", "y"))
        towers += int(str(row.get("first_tower", "0")).strip().lower() in ("1", "true", "yes", "y"))
        try:
            dur_total += float(row.get("duration_min") or 31.0)
        except ValueError:
            dur_total += 31.0
        try:
            gd15_total += float(row.get("gd15") or (950 if win else -750))
        except ValueError:
            gd15_total += 0.0

        for role in ROLES:
            cid = normalize_champion_id(row.get(role.lower()) or "")
            if cid:
                role_counts[role][cid] = role_counts[role].get(cid, 0) + 1
                role_wins[role][cid] = role_wins[role].get(cid, 0) + int(win)

        for raw_b in (row.get("bans") or "").split("|"):
            cid = normalize_champion_id(raw_b)
            if cid:
                ban_counts[cid] = ban_counts.get(cid, 0) + 1

    n = len(rows)
    comfort: Dict[str, Dict[str, float]] = {r: {} for r in ROLES}
    for role in ROLES:
        for cid, cnt in role_counts[role].items():
            lb = wilson_lower_bound(role_wins[role].get(cid, 0), cnt)
            comfort[role][cid] = round(min(0.97, 0.78 + 0.16 * lb + 0.025 * min(cnt, 4)), 3)

    top_bans = [cid for cid, _ in sorted(ban_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]]

    return {
        "id": team_id,
        "name": team_name,
        "tag": (team_name[:3] or "SCR").upper(),
        "region": "Imported Scrim Block",
        "playstyle": f"Parsed {n} scrims (Wilson 90% LB) · Grubs {int(round(grubs / n * 100))}% · Drake {int(round(dragons / n * 100))}%",
        "roster": {r: r for r in ROLES},
        "stats": {
            "games_sampled": n,
            "blue_winrate": round(blue_w / blue_g, 3) if blue_g else 0.5,
            "red_winrate": round(red_w / red_g, 3) if red_g else 0.5,
            "first_grubs_rate": round(grubs / n, 3),
            "first_dragon_rate": round(dragons / n, 3),
            "herald_rate": round(heralds / n, 3),
            "first_tower_rate": round(towers / n, 3),
            "gd15_avg": int(round(gd15_total / n)),
            "g12_winrate": round((blue_w + red_w) / n, 3),
            "g35_winrate": round((blue_w + red_w) / n, 3),
            "avg_duration_min": round(dur_total / n, 1),
        },
        "priority_bans": top_bans,
        "comfort": comfort,
        "source_format": "coach_scrim_csv",
    }


def import_grid_series_json(json_text: str, target_team: Optional[str] = None) -> Dict:
    """Parse GRID Esports Series State JSON (GraphQL seriesState schema).

    Extracts both team scouting profiles (merged onto 2026 season baselines so
    mid-series hydration retains realistic pool depth) and completed Bo5 game
    records for the Fearless lockout vault.
    """
    payload = json.loads(json_text)
    series = payload.get("data", {}).get("seriesState") or payload.get("seriesState") or payload
    games = series.get("games") or []
    if not games:
        raise ValueError("GRID Series State JSON contains no 'games' array.")

    team_buckets: Dict[str, Dict] = {}
    completed_records: List[Dict] = []

    for g_idx, g in enumerate(games, start=1):
        seq_num = int(g.get("sequenceNumber") or g_idx)
        teams = g.get("teams") or []
        if len(teams) < 2:
            continue
        team_by_id = {str(t.get("id", "")): t for t in teams}
        blue_t = next((t for t in teams if str(t.get("side", "")).lower() == "blue"), teams[0])
        red_t = next((t for t in teams if t is not blue_t), teams[1])

        b_bans: List[str] = []
        r_bans: List[str] = []
        b_picks: List[str] = []
        r_picks: List[str] = []

        for act in g.get("draftActions") or []:
            atype = str(act.get("type", "")).lower()
            ch_obj = act.get("character") or {}
            cid = normalize_champion_id(ch_obj.get("name") or "")
            if not cid:
                continue
            drafter_id = str((act.get("drafter") or {}).get("id", ""))
            is_blue = drafter_id == str(blue_t.get("id", "")) or str(
                team_by_id.get(drafter_id, {}).get("side", "")
            ).lower() == "blue"
            if atype == "ban":
                (b_bans if is_blue else r_bans).append(cid)
            elif atype == "pick":
                (b_picks if is_blue else r_picks).append(cid)

        if len(b_picks) < 5:
            b_picks = [
                cid
                for p in (blue_t.get("players") or [])
                if (cid := normalize_champion_id((p.get("character") or {}).get("name") or ""))
            ][:5]
        if len(r_picks) < 5:
            r_picks = [
                cid
                for p in (red_t.get("players") or [])
                if (cid := normalize_champion_id((p.get("character") or {}).get("name") or ""))
            ][:5]

        winner_side = "BLUE" if blue_t.get("won") else "RED"
        if g.get("finished", True) and b_picks and r_picks:
            completed_records.append(
                {
                    "game_number": seq_num,
                    "blue_bans": b_bans[:5],
                    "red_bans": r_bans[:5],
                    "blue_picks": b_picks[:5],
                    "red_picks": r_picks[:5],
                    "winner": winner_side,
                }
            )

        for t, opp, side_str, my_bans in ((blue_t, red_t, "BLUE", b_bans), (red_t, blue_t, "RED", r_bans)):
            tname = (t.get("name") or "GRID Team").strip()
            bk = team_buckets.setdefault(
                tname,
                {
                    "games": 0,
                    "blue_g": 0,
                    "blue_w": 0,
                    "red_g": 0,
                    "red_w": 0,
                    "grubs": 0,
                    "drakes": 0,
                    "heralds": 0,
                    "towers": 0,
                    "barons": 0,
                    "gd_vals": [],
                    "role_counts": {r: {} for r in ROLES},
                    "role_wins": {r: {} for r in ROLES},
                    "roster": {r: r for r in ROLES},
                    "bans": {},
                },
            )
            won = bool(t.get("won"))
            bk["games"] += 1
            if side_str == "BLUE":
                bk["blue_g"] += 1
                bk["blue_w"] += int(won)
            else:
                bk["red_g"] += 1
                bk["red_w"] += int(won)

            objs = t.get("objectives") or []
            obj_types = {str(o.get("type", "")).lower() for o in objs}
            bk["grubs"] += int("voidgrub" in obj_types or "void_grubs" in obj_types or "voidgrubs" in obj_types)
            bk["drakes"] += int("dragon" in obj_types or "drake" in obj_types)
            bk["heralds"] += int("herald" in obj_types or "riftherald" in obj_types)
            bk["towers"] += int("tower" in obj_types or "turret" in obj_types)
            bk["barons"] += int("baron" in obj_types)
            nw = float(t.get("netWorth") or 0)
            onw = float(opp.get("netWorth") or 0)
            if nw > 0 and onw > 0:
                bk["gd_vals"].append(round((nw - onw) * 0.32))

            for b_cid in my_bans:
                bk["bans"][b_cid] = bk["bans"].get(b_cid, 0) + 1

            for p_idx, pl in enumerate((t.get("players") or [])[:5]):
                role = ROLES[p_idx]
                nick = (pl.get("nickname") or "").strip()
                if nick:
                    bk["roster"][role] = nick
                cid = normalize_champion_id((pl.get("character") or {}).get("name") or "")
                if cid:
                    bk["role_counts"][role][cid] = bk["role_counts"][role].get(cid, 0) + 1
                    bk["role_wins"][role][cid] = bk["role_wins"][role].get(cid, 0) + int(won)

    profiles: Dict[str, Dict] = {}
    for tname, bk in team_buckets.items():
        n = max(1, bk["games"])
        base_profile = match_team_profile(tname)
        comfort: Dict[str, Dict[str, float]] = {
            r: dict(base_profile.get("comfort", {}).get(r, {})) for r in ROLES
        }
        for role in ROLES:
            for cid, cnt in bk["role_counts"][role].items():
                lb = wilson_lower_bound(bk["role_wins"][role].get(cid, 0), cnt)
                series_score = round(min(0.97, 0.80 + 0.14 * lb + 0.025 * min(cnt, 4)), 3)
                comfort[role][cid] = max(comfort[role].get(cid, 0.0), series_score)
        top_bans = [cid for cid, _ in sorted(bk["bans"].items(), key=lambda kv: kv[1], reverse=True)[:5]]
        slug = "grid_" + "".join(ch for ch in tname.lower() if ch.isalnum())[:20]
        gd_avg = int(round(sum(bk["gd_vals"]) / len(bk["gd_vals"]))) if bk["gd_vals"] else 0
        profiles[tname] = {
            "id": slug or "grid_team",
            "name": f"{tname} (GRID Feed)",
            "tag": tname[:3].upper(),
            "region": "GRID Series State API",
            "playstyle": f"GRID Bo5 Feed ({n}G) · Baron {int(round(bk['barons'] / n * 100))}% · Grubs {int(round(bk['grubs'] / n * 100))}% · Est GD@15 {gd_avg:+d}g",
            "roster": bk["roster"],
            "stats": {
                "games_sampled": n,
                "blue_winrate": round(bk["blue_w"] / bk["blue_g"], 3) if bk["blue_g"] else 0.5,
                "red_winrate": round(bk["red_w"] / bk["red_g"], 3) if bk["red_g"] else 0.5,
                "first_grubs_rate": round(bk["grubs"] / n, 3),
                "first_dragon_rate": round(bk["drakes"] / n, 3),
                "herald_rate": round(bk["heralds"] / n, 3),
                "first_tower_rate": round(bk["towers"] / n, 3),
                "baron_rate": round(bk["barons"] / n, 3),
                "gd15_avg": gd_avg,
                "g12_winrate": round((bk["blue_w"] + bk["red_w"]) / n, 3),
                "g35_winrate": round((bk["blue_w"] + bk["red_w"]) / n, 3),
                "avg_duration_min": 31.4,
            },
            "priority_bans": top_bans,
            "comfort": comfort,
            "source_format": "grid_series_state_json",
        }

    team_names = list(profiles.keys())
    primary_name = team_names[0]
    if target_team:
        t_clean = target_team.strip().lower()
        for tn in team_names:
            if tn.lower() == t_clean or t_clean in tn.lower() or tn.lower() in t_clean:
                primary_name = tn
                break
    opp_name = next((tn for tn in team_names if tn != primary_name), primary_name)
    return {
        "series_id": str(series.get("id") or "grid-bo5-series"),
        "primary_profile": profiles[primary_name],
        "opponent_profile": profiles[opp_name],
        "profiles": profiles,
        "completed_games": completed_records,
        "locked_champion_count": len(
            {cid for g in completed_records for cid in (g["blue_picks"] + g["red_picks"])}
        ),
    }


def fetch_live_grid_series(
    series_id: str,
    api_key: str,
    endpoint: str = GRID_LIVE_GRAPHQL_URL,
    timeout_sec: float = 12.0,
) -> str:
    """Query the GRID Esports Live Data Feed GraphQL endpoint for a series state.

    The API key is passed exclusively in the request header and is never persisted
    or written to logs.
    """
    sid = (series_id or "").strip()
    key = (api_key or "").strip()
    if not sid or not _SERIES_ID_RE.match(sid):
        raise ValueError("series_id must be 1-64 alphanumeric, dash, or underscore characters.")
    if not key:
        raise ValueError("GRID API key (x-api-key) is required for live GraphQL fetch.")

    body = json.dumps({"query": GRID_SERIES_STATE_QUERY, "variables": {"seriesId": sid}}).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-api-key": key,
            "User-Agent": "FearlessDesk/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise ValueError(f"GRID GraphQL HTTP {exc.code}: verify x-api-key and series_id '{sid}'.") from exc
    except urllib.error.URLError as exc:
        raise ValueError(f"GRID GraphQL connection failed: {exc.reason}") from exc

    parsed = json.loads(raw)
    if parsed.get("errors"):
        msg = parsed["errors"][0].get("message", "Unknown GraphQL error")
        raise ValueError(f"GRID GraphQL error: {msg}")
    if not (parsed.get("data") or {}).get("seriesState"):
        raise ValueError(f"GRID returned empty seriesState for series_id '{sid}'.")
    return raw
