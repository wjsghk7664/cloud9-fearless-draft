"""Empirical 2026 competitive League of Legends dataset loader.

Loads champion vectors, Tier-1 team scouting profiles, directed lane-matchup
counter edges, teammate synergy edges, and an official-schema 2026 LCS Bo5
GRID sample compiled from 10,002 pro matches (pro_2026.json).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple

ROLES: Tuple[str, ...] = ("TOP", "JGL", "MID", "BOT", "SUP")
_DATA_PATH = Path(__file__).resolve().parent / "pro_2026.json"


@dataclass(frozen=True)
class Champion:
    id: str
    name: str
    code: str
    roles: Tuple[str, ...]
    ad: float
    ap: float
    true_dmg: float
    engage: float
    peel: float
    poke: float
    split: float
    scaling: float
    early_prio: float
    waveclear: float
    frontline: float
    tier: float
    archetypes: Tuple[str, ...]
    pro_picks_2026: int = 0
    pro_bans_2026: int = 0
    pro_wr_2026: float = 0.50
    pro_presence_2026: float = 0.0

    @property
    def is_flex(self) -> bool:
        return len(self.roles) >= 2

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "roles": list(self.roles),
            "is_flex": self.is_flex,
            "damage": {"ad": self.ad, "ap": self.ap, "true": self.true_dmg},
            "profile": {
                "engage": self.engage,
                "peel": self.peel,
                "poke": self.poke,
                "split": self.split,
                "scaling": self.scaling,
                "early_prio": self.early_prio,
                "waveclear": self.waveclear,
                "frontline": self.frontline,
            },
            "tier": self.tier,
            "archetypes": list(self.archetypes),
            "pro_2026": {
                "picks": self.pro_picks_2026,
                "bans": self.pro_bans_2026,
                "winrate": self.pro_wr_2026,
                "presence": self.pro_presence_2026,
            },
        }


def _load_bundle() -> Dict:
    with _DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


_BUNDLE = _load_bundle()

DATASET_META: Dict = dict(_BUNDLE.get("metadata", {}))

CHAMPIONS: Tuple[Champion, ...] = tuple(
    Champion(
        id=row["id"],
        name=row["name"],
        code=row["code"],
        roles=tuple(row["roles"]),
        ad=float(row["ad"]),
        ap=float(row["ap"]),
        true_dmg=float(row["true_dmg"]),
        engage=float(row["engage"]),
        peel=float(row["peel"]),
        poke=float(row["poke"]),
        split=float(row["split"]),
        scaling=float(row["scaling"]),
        early_prio=float(row["early_prio"]),
        waveclear=float(row["waveclear"]),
        frontline=float(row["frontline"]),
        tier=float(row["tier"]),
        archetypes=tuple(row["archetypes"]),
        pro_picks_2026=int(row.get("pro_picks_2026", 0)),
        pro_bans_2026=int(row.get("pro_bans_2026", 0)),
        pro_wr_2026=float(row.get("pro_wr_2026", 0.50)),
        pro_presence_2026=float(row.get("pro_presence_2026", 0.0)),
    )
    for row in _BUNDLE["champions"]
)

CHAMPION_BY_ID: Dict[str, Champion] = {c.id: c for c in CHAMPIONS}

CHAMPION_NAME_ALIAS: Dict[str, str] = {}
for _ch in CHAMPIONS:
    _norm = "".join(ch for ch in _ch.name.lower() if ch.isalnum())
    CHAMPION_NAME_ALIAS[_norm] = _ch.id
    CHAMPION_NAME_ALIAS[_ch.id] = _ch.id
CHAMPION_NAME_ALIAS.setdefault("monkeyking", "wukong" if "wukong" in CHAMPION_BY_ID else "xinzhao")
CHAMPION_NAME_ALIAS.setdefault("renataglasc", "renata" if "renata" in CHAMPION_BY_ID else "lulu")


def normalize_champion_id(raw: str) -> Optional[str]:
    if not raw:
        return None
    key = "".join(ch for ch in raw.strip().lower() if ch.isalnum())
    return CHAMPION_NAME_ALIAS.get(key)


# Directed empirical lane counters: (winner_id, loser_id, weight, sample_games, empirical_wr)
COUNTER_EDGES: Tuple[Tuple[str, str, float, int, float], ...] = tuple(
    (str(e[0]), str(e[1]), float(e[2]), int(e[3]), float(e[4]))
    for e in _BUNDLE.get("counter_edges", [])
    if e[0] in CHAMPION_BY_ID and e[1] in CHAMPION_BY_ID
)

# Undirected empirical teammate synergies: (champ_a, champ_b, weight, sample_games, empirical_wr)
SYNERGY_EDGES: Tuple[Tuple[str, str, float, int, float], ...] = tuple(
    (str(e[0]), str(e[1]), float(e[2]), int(e[3]), float(e[4]))
    for e in _BUNDLE.get("synergy_edges", [])
    if e[0] in CHAMPION_BY_ID and e[1] in CHAMPION_BY_ID
)

TEAM_PROFILES: Dict[str, Dict] = dict(_BUNDLE.get("teams", {}))
DEFAULT_BLUE_TEAM_ID: str = "cloud9" if "cloud9" in TEAM_PROFILES else next(iter(TEAM_PROFILES))
DEFAULT_RED_TEAM_ID: str = "flyquest" if "flyquest" in TEAM_PROFILES else next(iter(TEAM_PROFILES))

REAL_BO5_GRID_SAMPLE: Dict = dict(_BUNDLE.get("real_bo5_grid_sample", {}))


def match_team_profile(team_name: str) -> Dict:
    """Resolve an external GRID or CSV team name to its closest 2026 baseline profile."""
    norm = "".join(ch for ch in (team_name or "").lower() if ch.isalnum())
    if not norm:
        return TEAM_PROFILES[DEFAULT_BLUE_TEAM_ID]
    for tid, prof in TEAM_PROFILES.items():
        pid_norm = "".join(ch for ch in tid.lower() if ch.isalnum())
        name_norm = "".join(ch for ch in prof.get("name", "").lower() if ch.isalnum())
        tag_norm = (prof.get("tag") or "").lower()
        if norm in (pid_norm, tag_norm) or pid_norm in norm or norm in name_norm:
            return prof
    return TEAM_PROFILES[DEFAULT_BLUE_TEAM_ID]
