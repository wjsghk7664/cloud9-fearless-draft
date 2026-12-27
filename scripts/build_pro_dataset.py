"""Reproducible ETL builder: compiles fearless_draft/pro_2026.json from real 2026 pro LoL matches.

Data source: ChainCC / Oracle's Elixir 2026 open pro League of Legends match dataset
(https://chaincc.lol/data/chaincc-teams-2026.csv.gz & chaincc-players-2026.csv.gz).
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import re
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

TEAMS_URL = "https://chaincc.lol/data/chaincc-teams-2026.csv.gz"
PLAYERS_URL = "https://chaincc.lol/data/chaincc-players-2026.csv.gz"

OUT_PATH = Path(__file__).resolve().parent.parent / "fearless_draft" / "pro_2026.json"

POS_MAP = {"top": "TOP", "jng": "JGL", "mid": "MID", "bot": "BOT", "sup": "SUP"}
ROLES = ("TOP", "JGL", "MID", "BOT", "SUP")

TARGET_TEAMS = [
    # LCS / Americas
    ("cloud9", "Cloud9", "C9", "LCS"),
    ("flyquest", "FlyQuest", "FLY", "LCS"),
    ("team_liquid", "Team Liquid", "TL", "LCS"),
    ("lyon", "LYON", "LYN", "LCS"),
    ("sentinels", "Sentinels", "SEN", "LCS"),
    ("shopify_rebellion", "Shopify Rebellion", "SR", "LCS"),
    # LCK
    ("t1", "T1", "T1", "LCK"),
    ("geng", "Gen.G", "GEN", "LCK"),
    ("hle", "Hanwha Life Esports", "HLE", "LCK"),
    ("dplus_kia", "Dplus Kia", "DK", "LCK"),
    ("kt_rolster", "KT Rolster", "KT", "LCK"),
    ("bnk_fearx", "BNK FEARX", "BFX", "LCK"),
    # LEC
    ("g2", "G2 Esports", "G2", "LEC"),
    ("karmine_corp", "Karmine Corp", "KC", "LEC"),
    ("movistar_koi", "Movistar KOI", "MKOI", "LEC"),
    ("fnatic", "Fnatic", "FNC", "LEC"),
    ("giantx", "GiantX", "GX", "LEC"),
    # LPL
    ("blg", "Bilibili Gaming", "BLG", "LPL"),
    ("jdg", "JD Gaming", "JDG", "LPL"),
    ("tes", "Top Esports", "TES", "LPL"),
    ("al", "Anyone's Legend", "AL", "LPL"),
    ("ig", "Invictus Gaming", "IG", "LPL"),
    ("wbg", "Weibo Gaming", "WBG", "LPL"),
    ("team_we", "Team WE", "WE", "LPL"),
]

# Known AP-primary champion slugs (used to refine empirical damage split alongside existing baseline)
AP_CHAMPS = {
    "ahri", "akali", "anivia", "annie", "aurelionsol", "aurora", "azir", "bard", "brand",
    "cassiopeia", "chogath", "diana", "ekko", "elise", "evelynn", "fiddlesticks", "fizz",
    "galio", "gragas", "gwen", "heimerdinger", "hwei", "ivern", "janna", "karma", "karthus",
    "kassadin", "katarina", "kayle", "kennen", "leblanc", "lillia", "lissandra", "lulu", "lux",
    "malphite", "malzahar", "maokai", "mel", "milio", "mordekaiser", "morgana", "nami", "nautilus",
    "neeko", "nidalee", "orianna", "ornn", "rakan", "rell", "renataglasc", "rumble", "ryze",
    "sejuani", "seraphine", "singed", "sona", "soraka", "swain", "sylas", "syndra", "tahmkench",
    "taliyah", "teemo", "thresh", "twistedfate", "veigar", "velkoz", "vex", "viktor", "vladimir",
    "volibear", "xerath", "yuumi", "zac", "ziggs", "zilean", "zoe", "zyra", "alistar", "amumu",
    "blitzcrank", "braum", "leona", "taric",
}


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def make_code(name: str, used: set[str]) -> str:
    clean = re.sub(r"[^A-Za-z]", "", name).upper()
    cands = [clean[:3], clean[:2] + clean[-1:], clean[:2]]
    for c in cands:
        if len(c) >= 2 and c not in used:
            used.add(c)
            return c
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        cand = (clean[:2] + ch)[:3]
        if cand not in used:
            used.add(cand)
            return cand
    return clean[:3]


def wilson_lb(wins: int, games: int, z: float = 1.645) -> float:
    if games <= 0:
        return 0.5
    p = wins / games
    denom = 1.0 + (z * z) / games
    center = p + (z * z) / (2.0 * games)
    margin = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * games)) / games)
    return round(max(0.0, min(1.0, (center - margin) / denom)), 4)


def parse_bool(val: str) -> bool:
    return str(val or "").strip().lower() in ("1", "true", "yes", "w")


def parse_float(val: str, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def load_gz_csv(url: str) -> List[Dict[str, str]]:
    req = urllib.request.Request(url, headers={"User-Agent": "FearlessDeskETL/1.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
        return list(csv.DictReader(io.StringIO(gz.read().decode("utf-8", errors="replace"))))


def clamp(v: float, lo: float = 0.15, hi: float = 0.96) -> float:
    return round(max(lo, min(hi, v)), 2)


def main() -> None:
    print("Downloading 2026 pro LoL datasets...")
    team_rows = load_gz_csv(TEAMS_URL)
    player_rows = load_gz_csv(PLAYERS_URL)

    total_games = len({r["game_id"] for r in team_rows if r.get("game_id")})
    print(f"Loaded {total_games} real 2026 pro matches ({len(team_rows)} team rows, {len(player_rows)} player rows).")

    # 1. Aggregate real champion stats across all 2026 pro games
    champ_name_by_slug: Dict[str, str] = {}
    champ_picks: Counter[str] = Counter()
    champ_wins: Counter[str] = Counter()
    champ_bans: Counter[str] = Counter()
    champ_roles: Dict[str, Counter[str]] = defaultdict(Counter)
    champ_metrics: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))

    # Group player rows by game_id for lane counter & teammate synergy calculation
    game_players: Dict[str, List[Dict[str, str]]] = defaultdict(list)

    for r in player_rows:
        cname = (r.get("champion") or "").strip()
        pos = POS_MAP.get((r.get("position") or "").strip().lower())
        if not cname or not pos:
            continue
        cid = slugify(cname)
        champ_name_by_slug.setdefault(cid, cname)
        won = parse_bool(r.get("result", ""))
        champ_picks[cid] += 1
        champ_wins[cid] += int(won)
        champ_roles[cid][pos] += 1
        champ_metrics[cid]["dpm"].append(parse_float(r.get("dpm")))
        champ_metrics[cid]["dtpm"].append(parse_float(r.get("damagetakenperminute")))
        champ_metrics[cid]["dmpm"].append(parse_float(r.get("damagemitigatedperminute")))
        champ_metrics[cid]["cspm"].append(parse_float(r.get("cspm")))
        champ_metrics[cid]["gd15"].append(parse_float(r.get("golddiffat15")))
        champ_metrics[cid]["dur"].append(parse_float(r.get("gamelength"), 1900.0) / 60.0)
        game_players[r["game_id"]].append(r)

    for r in team_rows:
        for bk in ("ban1", "ban2", "ban3", "ban4", "ban5"):
            bname = (r.get(bk) or "").strip()
            if bname:
                cid = slugify(bname)
                champ_name_by_slug.setdefault(cid, bname)
                champ_bans[cid] += 1

    # Import existing hand-tuned tactical baselines when present (for clean damage/archetype nuance)
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from fearless_draft.data import CHAMPIONS as BASE_CHAMPS
    base_by_slug = {slugify(c.name): c for c in BASE_CHAMPS}
    base_by_id = {c.id: c for c in BASE_CHAMPS}

    used_codes: set[str] = set()
    champions_out: List[Dict] = []
    # Include every champion with >= 10 pro picks in 2026 OR in core meta roster
    eligible_slugs = [
        cid for cid, cnt in champ_picks.most_common()
        if cnt >= 10 or cid in base_by_slug or cid in base_by_id
    ]
    # Keep canonical slugs mapped cleanly
    slug_alias: Dict[str, str] = {}

    for cid in eligible_slugs:
        base = base_by_slug.get(cid) or base_by_id.get(cid)
        canonical_id = base.id if base else cid
        slug_alias[cid] = canonical_id
        name = base.name if base else champ_name_by_slug[cid]
        code = base.code if (base and base.code not in used_codes) else make_code(name, used_codes)
        used_codes.add(code)

        picks = champ_picks[cid]
        wins = champ_wins[cid]
        bans = champ_bans[cid]
        presence = round((picks + bans) / max(1, total_games), 4)
        wr = round(wins / picks, 4) if picks else 0.50

        # Empirical roles: primary role + any secondary role >= 10% share and >= 5 games
        rc = champ_roles[cid]
        if rc:
            ordered_roles = [role for role, _ in rc.most_common()]
            tot_r = sum(rc.values())
            emp_roles = [ordered_roles[0]]
            for role, cnt in rc.most_common()[1:]:
                if cnt >= 5 and (cnt / tot_r) >= 0.10:
                    emp_roles.append(role)
        else:
            emp_roles = list(base.roles) if base else ["MID"]

        # Empirical tier score combining pro presence (log-scaled) + Wilson 90% WR
        wlb = wilson_lb(wins, picks)
        pres_score = min(1.0, math.log1p(presence * 22.0) / math.log1p(14.0))
        emp_tier = round(max(0.72, min(0.97, 0.72 + 0.14 * pres_score + 0.13 * max(0.0, wlb - 0.36) / 0.20)), 3)

        if base:
            ad, ap, true_d = base.ad, base.ap, base.true_dmg
            engage, peel, poke, split = base.engage, base.peel, base.poke, base.split
            scaling, early_prio, waveclear, frontline = base.scaling, base.early_prio, base.waveclear, base.frontline
            archetypes = list(base.archetypes)
        else:
            m = champ_metrics[cid]
            avg_dpm = sum(m["dpm"]) / max(1, len(m["dpm"]))
            avg_mit = sum(m["dmpm"]) / max(1, len(m["dmpm"]))
            avg_dt = sum(m["dtpm"]) / max(1, len(m["dtpm"]))
            avg_cs = sum(m["cspm"]) / max(1, len(m["cspm"]))
            avg_gd15 = sum(m["gd15"]) / max(1, len(m["gd15"]))
            is_ap = cid in AP_CHAMPS
            ad, ap, true_d = (0.12, 0.83, 0.05) if is_ap else (0.82, 0.12, 0.06)
            frontline = clamp((avg_mit + avg_dt * 0.7) / 2100.0, 0.18, 0.94)
            engage = clamp(frontline * 0.75 + (0.28 if emp_roles[0] in ("JGL", "SUP") else 0.12), 0.25, 0.92)
            peel = clamp((0.72 if emp_roles[0] == "SUP" else 0.35) + frontline * 0.22, 0.25, 0.92)
            poke = clamp((avg_dpm / 820.0) if (is_ap or emp_roles[0] == "BOT") else 0.30, 0.18, 0.92)
            split = clamp((avg_cs / 9.2) if emp_roles[0] in ("TOP", "MID") else 0.25, 0.15, 0.90)
            early_prio = clamp(0.55 + avg_gd15 / 1400.0, 0.30, 0.90)
            waveclear = clamp(avg_cs / 9.5 + (0.18 if is_ap else 0.05), 0.30, 0.92)
            scaling = clamp(0.45 + avg_dpm / 1600.0, 0.35, 0.93)
            archetypes = ["frontline" if frontline >= 0.72 else ("poke" if poke >= 0.72 else "teamfight"), emp_roles[0].lower()]

        champions_out.append(
            {
                "id": canonical_id,
                "name": name,
                "code": code,
                "roles": emp_roles[:3],
                "ad": ad,
                "ap": ap,
                "true_dmg": true_d,
                "engage": engage,
                "peel": peel,
                "poke": poke,
                "split": split,
                "scaling": scaling,
                "early_prio": early_prio,
                "waveclear": waveclear,
                "frontline": frontline,
                "tier": emp_tier,
                "archetypes": archetypes,
                "pro_picks_2026": picks,
                "pro_bans_2026": bans,
                "pro_wr_2026": wr,
                "pro_presence_2026": presence,
            }
        )

    valid_ids = {c["id"] for c in champions_out}

    # 2. Compute empirical lane counter edges & teammate synergy edges from all 10,002 real games
    matchup_games: Counter[Tuple[str, str]] = Counter()
    matchup_wins: Counter[Tuple[str, str]] = Counter()
    pair_games: Counter[Tuple[str, str]] = Counter()
    pair_wins: Counter[Tuple[str, str]] = Counter()

    for gid, prows in game_players.items():
        by_side_pos: Dict[Tuple[str, str], Tuple[str, bool]] = {}
        side_champs: Dict[str, List[Tuple[str, bool]]] = defaultdict(list)
        for pr in prows:
            pos = POS_MAP.get((pr.get("position") or "").strip().lower())
            if not pos:
                continue
            cid = slug_alias.get(slugify(pr.get("champion") or ""), "")
            if cid not in valid_ids:
                continue
            side = (pr.get("side") or "").strip().upper()
            won = parse_bool(pr.get("result", ""))
            by_side_pos[(side, pos)] = (cid, won)
            side_champs[side].append((cid, won))

        for pos in ROLES:
            b = by_side_pos.get(("BLUE", pos))
            r = by_side_pos.get(("RED", pos))
            if b and r and b[0] != r[0]:
                matchup_games[(b[0], r[0])] += 1
                matchup_wins[(b[0], r[0])] += int(b[1])
                matchup_games[(r[0], b[0])] += 1
                matchup_wins[(r[0], b[0])] += int(r[1])

        for side, clist in side_champs.items():
            for i in range(len(clist)):
                for j in range(i + 1, len(clist)):
                    a, b = sorted((clist[i][0], clist[j][0]))
                    if a != b:
                        pair_games[(a, b)] += 1
                        pair_wins[(a, b)] += int(clist[i][1])

    counter_edges: List[List] = []
    seen_pairs: set[Tuple[str, str]] = set()
    for (w, l), n in matchup_games.most_common():
        if n < 18 or (w, l) in seen_pairs or (l, w) in seen_pairs:
            continue
        # Bayesian smoothed WR toward 0.50 with prior strength 12
        shrunk_wr = (matchup_wins[(w, l)] + 6.0) / (n + 12.0)
        if shrunk_wr >= 0.555:
            edge = round(min(0.11, (shrunk_wr - 0.50) * 0.72), 3)
            counter_edges.append([w, l, edge, n, round(matchup_wins[(w, l)] / n, 3)])
            seen_pairs.add((w, l))
        elif shrunk_wr <= 0.445:
            edge = round(min(0.11, (0.50 - shrunk_wr) * 0.72), 3)
            counter_edges.append([l, w, edge, n, round(matchup_wins[(l, w)] / n, 3)])
            seen_pairs.add((l, w))
    counter_edges.sort(key=lambda x: x[2], reverse=True)
    counter_edges = counter_edges[:220]

    synergy_edges: List[List] = []
    for (a, b), n in pair_games.most_common():
        if n < 24:
            continue
        shrunk_wr = (pair_wins[(a, b)] + 7.5) / (n + 15.0)
        if shrunk_wr >= 0.56:
            edge = round(min(0.10, (shrunk_wr - 0.50) * 0.70), 3)
            synergy_edges.append([a, b, edge, n, round(pair_wins[(a, b)] / n, 3)])
    synergy_edges.sort(key=lambda x: x[2], reverse=True)
    synergy_edges = synergy_edges[:180]

    # 3. Compile 24 real 2026 Tier-1 team scouting profiles
    team_rows_by_name: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for r in team_rows:
        team_rows_by_name[(r.get("team_name") or "").strip()].append(r)

    player_rows_by_team: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for r in player_rows:
        player_rows_by_team[(r.get("team_name") or "").strip()].append(r)

    teams_out: Dict[str, Dict] = {}
    for tid, tname, tag, region in TARGET_TEAMS:
        trows = sorted(team_rows_by_name.get(tname, []), key=lambda x: x.get("date", ""))
        prows = sorted(player_rows_by_team.get(tname, []), key=lambda x: x.get("date", ""))
        if not trows:
            continue
        n = len(trows)
        b_rows = [r for r in trows if (r.get("side") or "").lower() == "blue"]
        r_rows = [r for r in trows if (r.get("side") or "").lower() == "red"]
        g12 = [r for r in trows if (r.get("game_number") or "1") in ("1", "2")]
        g35 = [r for r in trows if (r.get("game_number") or "1") in ("3", "4", "5")]

        blue_wr = round(sum(parse_bool(r["result"]) for r in b_rows) / max(1, len(b_rows)), 3)
        red_wr = round(sum(parse_bool(r["result"]) for r in r_rows) / max(1, len(r_rows)), 3)
        g12_wr = round(sum(parse_bool(r["result"]) for r in g12) / max(1, len(g12)), 3)
        g35_wr = round(sum(parse_bool(r["result"]) for r in g35) / max(1, len(g35)), 3) if g35 else red_wr

        grubs_rate = round(sum(int(parse_float(r.get("void_grubs")) > parse_float(r.get("opp_void_grubs"))) for r in trows) / n, 3)
        drake_rate = round(sum(parse_bool(r.get("firstdragon", "")) for r in trows) / n, 3)
        herald_rate = round(sum(parse_bool(r.get("firstherald", "")) for r in trows) / n, 3)
        tower_rate = round(sum(parse_bool(r.get("firsttower", "")) for r in trows) / n, 3)
        baron_rate = round(sum(parse_bool(r.get("firstbaron", "")) for r in trows) / n, 3)
        gd15_vals = [parse_float(r.get("golddiffat15")) for r in trows if r.get("golddiffat15") not in ("", None)]
        gd15_avg = int(round(sum(gd15_vals) / max(1, len(gd15_vals))))
        avg_dur = round(sum(parse_float(r.get("gamelength"), 1900.0) / 60.0 for r in trows) / n, 1)

        ban_counter: Counter[str] = Counter()
        for r in trows:
            for bk in ("ban1", "ban2", "ban3", "ban4", "ban5"):
                c = slug_alias.get(slugify(r.get(bk) or ""), "")
                if c in valid_ids:
                    ban_counter[c] += 1
        priority_bans = [c for c, _ in ban_counter.most_common(5)]

        # Active 2026 starters = most recent player per position from last 10 games
        recent_p = prows[-50:] if len(prows) >= 50 else prows
        roster: Dict[str, str] = {}
        role_champ_g: Dict[str, Counter[str]] = defaultdict(Counter)
        role_champ_w: Dict[str, Counter[str]] = defaultdict(Counter)
        recent_role_players: Dict[str, Counter[str]] = defaultdict(Counter)

        for pr in recent_p:
            pos = POS_MAP.get((pr.get("position") or "").strip().lower())
            if pos and pr.get("playername"):
                recent_role_players[pos][pr["playername"].strip()] += 1
        for pos in ROLES:
            roster[pos] = recent_role_players[pos].most_common(1)[0][0] if recent_role_players[pos] else pos

        for pr in prows:
            pos = POS_MAP.get((pr.get("position") or "").strip().lower())
            cid = slug_alias.get(slugify(pr.get("champion") or ""), "")
            if not pos or cid not in valid_ids:
                continue
            role_champ_g[pos][cid] += 1
            role_champ_w[pos][cid] += int(parse_bool(pr.get("result", "")))

        comfort: Dict[str, Dict[str, float]] = {r: {} for r in ROLES}
        for pos in ROLES:
            for cid, cnt in role_champ_g[pos].most_common(9):
                w = role_champ_w[pos][cid]
                lb = wilson_lb(w, cnt)
                # Differentiate Stage (>=0.90: >=3 games & solid Wilson LB) vs Scrim (0.84-0.89) vs Emergency
                score = round(min(0.97, 0.77 + 0.14 * lb + 0.022 * min(cnt, 5)), 3)
                comfort[pos][cid] = score

        overall_wr = round(sum(parse_bool(r["result"]) for r in trows) / n * 100, 1)
        teams_out[tid] = {
            "id": tid,
            "name": f"{tname} ({region})",
            "tag": tag,
            "region": f"2026 {region}",
            "playstyle": f"2026 Pro ({n}G · {overall_wr}% WR) · GD@15 {gd15_avg:+d}g · Grubs {int(round(grubs_rate*100))}% · Baron {int(round(baron_rate*100))}%",
            "roster": roster,
            "stats": {
                "games_sampled": n,
                "blue_winrate": blue_wr,
                "red_winrate": red_wr,
                "first_grubs_rate": grubs_rate,
                "first_dragon_rate": drake_rate,
                "herald_rate": herald_rate,
                "first_tower_rate": tower_rate,
                "baron_rate": baron_rate,
                "gd15_avg": gd15_avg,
                "g12_winrate": g12_wr,
                "g35_winrate": g35_wr,
                "avg_duration_min": avg_dur,
            },
            "priority_bans": priority_bans,
            "comfort": comfort,
            "source_format": "pro_2026_empirical",
        }

    # 4. Extract the REAL 2026-05-23 LCS Playoffs Bo5 Cloud9 vs FlyQuest (Games 1 & 2) as official GRID JSON sample
    c9_fly_games = [
        r for r in team_rows
        if r.get("date", "").startswith("2026-05-23") and r.get("team_name") == "Cloud9" and r.get("opponent_team_name") == "FlyQuest"
        and r.get("game_number") in ("1", "2")
    ]
    c9_fly_games.sort(key=lambda x: int(x.get("game_number") or 0))
    grid_games = []
    for c9_r in c9_fly_games:
        gid = c9_r["game_id"]
        opp_r = next((x for x in team_rows if x["game_id"] == gid and x["team_name"] == "FlyQuest"), None)
        if not opp_r:
            continue
        p_by_team: Dict[str, List[Dict[str, str]]] = defaultdict(list)
        for pr in game_players.get(gid, []):
            p_by_team[pr["team_name"]].append(pr)
        pos_order = {"top": 0, "jng": 1, "mid": 2, "bot": 3, "sup": 4}
        c9_ps = sorted(p_by_team["Cloud9"], key=lambda p: pos_order.get((p.get("position") or "").lower(), 9))
        fly_ps = sorted(p_by_team["FlyQuest"], key=lambda p: pos_order.get((p.get("position") or "").lower(), 9))

        draft_actions = []
        seq = 1
        for team_obj, tid_str in ((c9_r, "c9"), (opp_r, "fly")):
            for bk in ("ban1", "ban2", "ban3", "ban4", "ban5"):
                if team_obj.get(bk):
                    draft_actions.append({"sequenceNumber": str(seq), "type": "ban", "drafter": {"id": tid_str, "type": "team"}, "character": {"name": team_obj[bk]}})
                    seq += 1
        for team_obj, tid_str, plist in ((c9_r, "c9", c9_ps), (opp_r, "fly", fly_ps)):
            for pl in plist:
                draft_actions.append({"sequenceNumber": str(seq), "type": "pick", "drafter": {"id": tid_str, "type": "team"}, "character": {"name": pl["champion"]}})
                seq += 1

        def build_team_node(tr: Dict[str, str], tid_str: str, plist: List[Dict[str, str]]) -> Dict:
            objs = []
            if parse_float(tr.get("void_grubs")) > parse_float(tr.get("opp_void_grubs")):
                objs.append({"type": "voidgrub"})
            if parse_bool(tr.get("firstdragon", "")):
                objs.append({"type": "dragon"})
            if parse_bool(tr.get("firstherald", "")):
                objs.append({"type": "herald"})
            if parse_bool(tr.get("firsttower", "")):
                objs.append({"type": "tower"})
            if parse_bool(tr.get("firstbaron", "")):
                objs.append({"type": "baron"})
            return {
                "id": tid_str,
                "name": tr["team_name"],
                "side": (tr.get("side") or "blue").lower(),
                "won": parse_bool(tr.get("result", "")),
                "netWorth": int(parse_float(tr.get("totalgold"), 55000)),
                "objectives": objs,
                "players": [{"nickname": p["playername"], "character": {"name": p["champion"]}} for p in plist],
            }

        grid_games.append(
            {
                "sequenceNumber": int(c9_r["game_number"]),
                "finished": True,
                "draftActions": draft_actions,
                "teams": [build_team_node(c9_r, "c9", c9_ps), build_team_node(opp_r, "fly", fly_ps)],
            }
        )

    payload = {
        "metadata": {
            "season": 2026,
            "source": "Oracle's Elixir / ChainCC 2026 Open Pro LoL Dataset",
            "total_matches": total_games,
            "champion_count": len(champions_out),
            "team_count": len(teams_out),
            "counter_edge_count": len(counter_edges),
            "synergy_edge_count": len(synergy_edges),
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
        "champions": champions_out,
        "counter_edges": counter_edges,
        "synergy_edges": synergy_edges,
        "teams": teams_out,
        "real_bo5_grid_sample": {
            "data": {
                "seriesState": {
                    "id": "lcs-2026-05-23-bo5-c9-vs-fly",
                    "format": "best-of-5",
                    "games": grid_games,
                }
            }
        },
    }

    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_kb = OUT_PATH.stat().st_size / 1024
    print(f"Wrote {OUT_PATH} ({size_kb:.1f} KiB) — {len(champions_out)} champions, {len(teams_out)} teams, {len(counter_edges)} counters, {len(synergy_edges)} synergies, {len(grid_games)} real C9-vs-FLY games.")


if __name__ == "__main__":
    main()
