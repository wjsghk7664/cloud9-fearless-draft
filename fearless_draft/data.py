"""Pro-meta LoL champion tactical vectors, matchup/synergy graph, and stage-ready scouting profiles.

All tactical parameters are original analytical models designed for coaching workflows.
Zero copyrighted third-party game art assets are bundled.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

ROLES: Tuple[str, ...] = ("TOP", "JGL", "MID", "BOT", "SUP")


@dataclass(frozen=True)
class Champion:
    id: str
    name: str
    code: str  # 2-3 char editorial monogram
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
    tier: float  # 0.70 - 1.00 pro meta priority
    archetypes: Tuple[str, ...]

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
        }


def _c(
    cid: str,
    name: str,
    code: str,
    roles: Tuple[str, ...],
    dmg: Tuple[float, float, float],
    prof: Tuple[float, float, float, float, float, float, float, float],
    tier: float,
    archetypes: Tuple[str, ...],
) -> Champion:
    return Champion(
        id=cid,
        name=name,
        code=code,
        roles=roles,
        ad=dmg[0],
        ap=dmg[1],
        true_dmg=dmg[2],
        engage=prof[0],
        peel=prof[1],
        poke=prof[2],
        split=prof[3],
        scaling=prof[4],
        early_prio=prof[5],
        waveclear=prof[6],
        frontline=prof[7],
        tier=tier,
        archetypes=archetypes,
    )


# Profile tuple order: (engage, peel, poke, split, scaling, early_prio, waveclear, frontline)
CHAMPIONS: Tuple[Champion, ...] = (
    # --- TOP / FLEX ---
    _c("ksante", "K'Sante", "KSA", ("TOP",), (0.85, 0.0, 0.15), (0.72, 0.78, 0.15, 0.72, 0.84, 0.60, 0.65, 0.95), 0.95, ("teamfight", "protect")),
    _c("rumble", "Rumble", "RMB", ("TOP", "MID"), (0.05, 0.95, 0.0), (0.74, 0.15, 0.65, 0.45, 0.72, 0.92, 0.88, 0.38), 0.96, ("teamfight", "skirmish")),
    _c("ambessa", "Ambessa", "AMB", ("TOP", "MID"), (0.95, 0.05, 0.0), (0.82, 0.20, 0.15, 0.85, 0.86, 0.70, 0.68, 0.65), 0.94, ("dive", "skirmish")),
    _c("gnar", "Gnar", "GNR", ("TOP",), (0.90, 0.10, 0.0), (0.84, 0.40, 0.55, 0.84, 0.78, 0.78, 0.66, 0.72), 0.91, ("teamfight", "split")),
    _c("jax", "Jax", "JAX", ("TOP", "JGL"), (0.72, 0.28, 0.0), (0.68, 0.25, 0.10, 0.96, 0.90, 0.68, 0.62, 0.72), 0.90, ("dive", "split")),
    _c("renekton", "Renekton", "RNK", ("TOP", "MID"), (0.92, 0.08, 0.0), (0.72, 0.30, 0.10, 0.70, 0.48, 0.95, 0.74, 0.78), 0.89, ("skirmish", "dive")),
    _c("jayce", "Jayce", "JYC", ("TOP", "MID"), (0.92, 0.08, 0.0), (0.25, 0.22, 0.96, 0.82, 0.70, 0.92, 0.82, 0.22), 0.92, ("poke_siege", "skirmish")),
    _c("gragas", "Gragas", "GRG", ("TOP", "JGL", "MID"), (0.05, 0.95, 0.0), (0.78, 0.84, 0.52, 0.55, 0.74, 0.72, 0.76, 0.78), 0.88, ("teamfight", "pick")),
    _c("ornn", "Ornn", "ORN", ("TOP",), (0.40, 0.60, 0.0), (0.94, 0.74, 0.20, 0.42, 0.92, 0.58, 0.66, 0.98), 0.87, ("teamfight", "protect")),
    _c("aatrox", "Aatrox", "AAT", ("TOP",), (0.98, 0.02, 0.0), (0.62, 0.25, 0.35, 0.74, 0.74, 0.80, 0.72, 0.78), 0.86, ("skirmish", "teamfight")),
    _c("sion", "Sion", "SIO", ("TOP",), (0.80, 0.20, 0.0), (0.82, 0.60, 0.25, 0.76, 0.82, 0.54, 0.80, 0.98), 0.83, ("teamfight", "split")),
    _c("kennen", "Kennen", "KEN", ("TOP",), (0.15, 0.85, 0.0), (0.90, 0.25, 0.52, 0.68, 0.78, 0.82, 0.70, 0.25), 0.84, ("teamfight", "dive")),
    # --- JUNGLE / FLEX ---
    _c("skarner", "Skarner", "SKR", ("JGL", "TOP"), (0.80, 0.20, 0.0), (0.92, 0.75, 0.30, 0.40, 0.80, 0.76, 0.65, 0.96), 0.96, ("teamfight", "pick")),
    _c("vi", "Vi", "VI", ("JGL",), (0.98, 0.02, 0.0), (0.95, 0.35, 0.10, 0.45, 0.68, 0.82, 0.64, 0.76), 0.95, ("dive", "pick")),
    _c("sejuani", "Sejuani", "SEJ", ("JGL", "TOP"), (0.35, 0.65, 0.0), (0.94, 0.82, 0.15, 0.32, 0.76, 0.72, 0.60, 0.96), 0.92, ("teamfight", "dive")),
    _c("maokai", "Maokai", "MAO", ("JGL", "SUP", "TOP"), (0.08, 0.92, 0.0), (0.92, 0.84, 0.58, 0.30, 0.78, 0.70, 0.68, 0.92), 0.93, ("teamfight", "poke_siege")),
    _c("xinzhao", "Xin Zhao", "XIN", ("JGL",), (0.96, 0.04, 0.0), (0.82, 0.40, 0.15, 0.45, 0.58, 0.94, 0.56, 0.76), 0.91, ("skirmish", "dive")),
    _c("zyra", "Zyra", "ZYR", ("JGL", "SUP"), (0.05, 0.95, 0.0), (0.55, 0.68, 0.84, 0.20, 0.72, 0.86, 0.88, 0.15), 0.88, ("poke_siege", "teamfight")),
    _c("nidalee", "Nidalee", "NID", ("JGL",), (0.12, 0.88, 0.0), (0.25, 0.35, 0.92, 0.45, 0.52, 0.96, 0.62, 0.18), 0.86, ("poke_siege", "skirmish")),
    _c("viego", "Viego", "VGO", ("JGL",), (0.92, 0.08, 0.0), (0.58, 0.20, 0.15, 0.55, 0.82, 0.78, 0.65, 0.48), 0.89, ("skirmish", "dive")),
    _c("leesin", "Lee Sin", "LEE", ("JGL",), (0.92, 0.08, 0.0), (0.76, 0.48, 0.25, 0.48, 0.52, 0.94, 0.55, 0.55), 0.87, ("skirmish", "pick")),
    _c("nocturne", "Nocturne", "NOC", ("JGL",), (0.98, 0.02, 0.0), (0.90, 0.18, 0.15, 0.58, 0.66, 0.78, 0.68, 0.54), 0.88, ("dive", "pick")),
    _c("jarvaniv", "Jarvan IV", "J4", ("JGL",), (0.95, 0.05, 0.0), (0.92, 0.35, 0.15, 0.38, 0.62, 0.86, 0.58, 0.78), 0.86, ("dive", "teamfight")),
    _c("poppy", "Poppy", "POP", ("JGL", "SUP", "TOP"), (0.92, 0.08, 0.0), (0.72, 0.96, 0.15, 0.45, 0.70, 0.84, 0.56, 0.88), 0.93, ("protect", "pick")),
    _c("ivern", "Ivern", "IVN", ("JGL",), (0.10, 0.90, 0.0), (0.48, 0.95, 0.35, 0.20, 0.82, 0.74, 0.55, 0.42), 0.85, ("protect", "skirmish")),
    _c("pantheon", "Pantheon", "PAN", ("JGL", "SUP", "TOP"), (0.95, 0.05, 0.0), (0.86, 0.35, 0.30, 0.55, 0.54, 0.95, 0.60, 0.58), 0.87, ("pick", "dive")),
    # --- MID / FLEX ---
    _c("aurora", "Aurora", "AUR", ("MID", "TOP"), (0.05, 0.95, 0.0), (0.80, 0.25, 0.68, 0.62, 0.82, 0.84, 0.86, 0.25), 0.96, ("teamfight", "skirmish")),
    _c("yone", "Yone", "YON", ("MID", "TOP"), (0.72, 0.28, 0.0), (0.86, 0.22, 0.25, 0.90, 0.90, 0.72, 0.84, 0.45), 0.95, ("dive", "split")),
    _c("azir", "Azir", "AZR", ("MID",), (0.05, 0.95, 0.0), (0.82, 0.62, 0.75, 0.72, 0.96, 0.68, 0.94, 0.22), 0.94, ("teamfight", "protect")),
    _c("orianna", "Orianna", "ORI", ("MID",), (0.02, 0.98, 0.0), (0.84, 0.65, 0.76, 0.42, 0.88, 0.80, 0.94, 0.20), 0.93, ("teamfight", "protect")),
    _c("ahri", "Ahri", "AHR", ("MID",), (0.05, 0.78, 0.17), (0.76, 0.35, 0.64, 0.58, 0.72, 0.82, 0.88, 0.18), 0.92, ("pick", "skirmish")),
    _c("taliyah", "Taliyah", "TAL", ("MID", "JGL"), (0.02, 0.98, 0.0), (0.72, 0.70, 0.74, 0.52, 0.80, 0.82, 0.92, 0.18), 0.91, ("pick", "teamfight")),
    _c("corki", "Corki", "CRK", ("MID", "BOT"), (0.84, 0.12, 0.04), (0.28, 0.18, 0.90, 0.65, 0.86, 0.86, 0.92, 0.20), 0.92, ("poke_siege", "skirmish")),
    _c("smolder", "Smolder", "SMD", ("MID", "BOT", "TOP"), (0.65, 0.20, 0.15), (0.20, 0.25, 0.86, 0.55, 0.98, 0.58, 0.92, 0.15), 0.90, ("poke_siege", "protect")),
    _c("sylas", "Sylas", "SYL", ("MID", "TOP"), (0.05, 0.95, 0.0), (0.80, 0.25, 0.35, 0.72, 0.82, 0.74, 0.72, 0.55), 0.90, ("dive", "skirmish")),
    _c("syndra", "Syndra", "SYN", ("MID",), (0.02, 0.94, 0.04), (0.62, 0.55, 0.78, 0.38, 0.86, 0.82, 0.90, 0.15), 0.89, ("pick", "teamfight")),
    _c("viktor", "Viktor", "VIK", ("MID",), (0.02, 0.98, 0.0), (0.48, 0.55, 0.84, 0.50, 0.94, 0.76, 0.96, 0.18), 0.91, ("teamfight", "poke_siege")),
    _c("tristana", "Tristana", "TRS", ("MID", "BOT"), (0.94, 0.06, 0.0), (0.42, 0.42, 0.48, 0.86, 0.88, 0.86, 0.88, 0.18), 0.87, ("split", "skirmish")),
    _c("leblanc", "LeBlanc", "LBC", ("MID",), (0.05, 0.95, 0.0), (0.68, 0.20, 0.74, 0.68, 0.68, 0.88, 0.72, 0.14), 0.86, ("pick", "skirmish")),
    _c("akali", "Akali", "AKA", ("MID", "TOP"), (0.08, 0.92, 0.0), (0.64, 0.15, 0.38, 0.78, 0.80, 0.72, 0.66, 0.28), 0.86, ("dive", "skirmish")),
    _c("neeko", "Neeko", "NKO", ("MID", "SUP"), (0.08, 0.92, 0.0), (0.92, 0.55, 0.66, 0.35, 0.70, 0.88, 0.86, 0.25), 0.90, ("teamfight", "pick")),
    # --- BOT ---
    _c("varus", "Varus", "VAR", ("BOT",), (0.76, 0.24, 0.0), (0.68, 0.35, 0.94, 0.25, 0.76, 0.94, 0.88, 0.14), 0.95, ("poke_siege", "pick")),
    _c("kalista", "Kalista", "KAL", ("BOT",), (0.96, 0.04, 0.0), (0.78, 0.55, 0.35, 0.35, 0.58, 0.98, 0.76, 0.18), 0.94, ("skirmish", "dive")),
    _c("kaisa", "Kai'Sa", "KAI", ("BOT",), (0.64, 0.36, 0.0), (0.62, 0.22, 0.58, 0.48, 0.90, 0.72, 0.82, 0.18), 0.94, ("dive", "skirmish")),
    _c("ezreal", "Ezreal", "EZR", ("BOT",), (0.78, 0.22, 0.0), (0.20, 0.30, 0.94, 0.45, 0.78, 0.84, 0.76, 0.15), 0.93, ("poke_siege", "skirmish")),
    _c("ashe", "Ashe", "ASH", ("BOT", "SUP"), (0.92, 0.08, 0.0), (0.90, 0.55, 0.74, 0.20, 0.76, 0.90, 0.82, 0.14), 0.93, ("pick", "teamfight")),
    _c("jhin", "Jhin", "JHN", ("BOT",), (0.94, 0.06, 0.0), (0.74, 0.30, 0.80, 0.20, 0.74, 0.84, 0.78, 0.14), 0.90, ("pick", "poke_siege")),
    _c("xayah", "Xayah", "XAY", ("BOT",), (0.96, 0.04, 0.0), (0.35, 0.78, 0.40, 0.35, 0.88, 0.72, 0.86, 0.18), 0.89, ("protect", "teamfight")),
    _c("ziggs", "Ziggs", "ZIG", ("BOT", "MID"), (0.02, 0.98, 0.0), (0.22, 0.38, 0.96, 0.74, 0.80, 0.86, 0.98, 0.12), 0.91, ("poke_siege", "split")),
    _c("missfortune", "Miss Fortune", "MF", ("BOT",), (0.92, 0.08, 0.0), (0.52, 0.20, 0.72, 0.20, 0.78, 0.86, 0.84, 0.14), 0.88, ("teamfight", "poke_siege")),
    _c("jinx", "Jinx", "JNX", ("BOT",), (0.96, 0.04, 0.0), (0.30, 0.25, 0.64, 0.30, 0.96, 0.64, 0.92, 0.12), 0.88, ("protect", "teamfight")),
    # --- SUPPORT ---
    _c("rell", "Rell", "REL", ("SUP",), (0.15, 0.85, 0.0), (0.98, 0.78, 0.10, 0.10, 0.76, 0.76, 0.35, 0.94), 0.96, ("teamfight", "dive")),
    _c("nautilus", "Nautilus", "NAU", ("SUP",), (0.15, 0.85, 0.0), (0.96, 0.78, 0.15, 0.10, 0.68, 0.88, 0.35, 0.90), 0.94, ("pick", "dive")),
    _c("alistar", "Alistar", "ALI", ("SUP",), (0.15, 0.85, 0.0), (0.92, 0.92, 0.05, 0.10, 0.78, 0.74, 0.25, 0.96), 0.93, ("teamfight", "protect")),
    _c("rakan", "Rakan", "RAK", ("SUP",), (0.10, 0.90, 0.0), (0.95, 0.74, 0.20, 0.10, 0.76, 0.78, 0.30, 0.64), 0.93, ("dive", "teamfight")),
    _c("renata", "Renata Glasc", "REN", ("SUP",), (0.15, 0.85, 0.0), (0.58, 0.96, 0.48, 0.10, 0.84, 0.76, 0.45, 0.30), 0.92, ("protect", "teamfight")),
    _c("leona", "Leona", "LEO", ("SUP",), (0.20, 0.80, 0.0), (0.96, 0.74, 0.10, 0.10, 0.72, 0.84, 0.25, 0.94), 0.92, ("dive", "pick")),
    _c("braum", "Braum", "BRM", ("SUP",), (0.20, 0.80, 0.0), (0.64, 0.98, 0.20, 0.10, 0.80, 0.72, 0.25, 0.92), 0.91, ("protect", "teamfight")),
    _c("bard", "Bard", "BRD", ("SUP",), (0.15, 0.85, 0.0), (0.86, 0.65, 0.55, 0.20, 0.76, 0.84, 0.40, 0.48), 0.88, ("pick", "skirmish")),
    _c("lulu", "Lulu", "LUL", ("SUP",), (0.08, 0.92, 0.0), (0.25, 0.98, 0.58, 0.10, 0.88, 0.80, 0.45, 0.18), 0.88, ("protect", "poke_siege")),
    _c("karma", "Karma", "KRM", ("SUP", "MID"), (0.05, 0.95, 0.0), (0.45, 0.80, 0.88, 0.18, 0.66, 0.95, 0.78, 0.24), 0.89, ("poke_siege", "protect")),
)

CHAMPION_BY_ID: Dict[str, Champion] = {c.id: c for c in CHAMPIONS}

# Alias lookup for Oracle's Elixir / Riot Data Dragon champion names
CHAMPION_NAME_ALIAS: Dict[str, str] = {}
for _ch in CHAMPIONS:
    _norm = "".join(ch for ch in _ch.name.lower() if ch.isalnum())
    CHAMPION_NAME_ALIAS[_norm] = _ch.id
    CHAMPION_NAME_ALIAS[_ch.id] = _ch.id
CHAMPION_NAME_ALIAS["monkeyking"] = "xinzhao"  # Safe fallback if needed


def normalize_champion_id(raw: str) -> str | None:
    if not raw:
        return None
    key = "".join(ch for ch in raw.strip().lower() if ch.isalnum())
    return CHAMPION_NAME_ALIAS.get(key)


COUNTER_EDGES: Tuple[Tuple[str, str, float], ...] = (
    ("poppy", "vi", 0.11), ("poppy", "leesin", 0.10), ("poppy", "rakan", 0.09), ("poppy", "ambessa", 0.09), ("poppy", "jax", 0.08),
    ("braum", "nautilus", 0.09), ("braum", "leona", 0.08), ("braum", "varus", 0.07),
    ("renata", "kalista", 0.08), ("renata", "vi", 0.09), ("renata", "nocturne", 0.09),
    ("alistar", "nautilus", 0.07), ("alistar", "leona", 0.07),
    ("xayah", "vi", 0.09), ("xayah", "nocturne", 0.09), ("xayah", "kaisa", 0.07),
    ("gragas", "jax", 0.09), ("gragas", "ambessa", 0.08), ("gragas", "renekton", 0.07),
    ("rumble", "ksante", 0.08), ("rumble", "ornn", 0.08), ("rumble", "sion", 0.09),
    ("gnar", "ksante", 0.07), ("gnar", "sion", 0.08), ("ksante", "aatrox", 0.07),
    ("jax", "gnar", 0.07), ("renekton", "jax", 0.07), ("renekton", "yone", 0.08),
    ("jayce", "rumble", 0.06), ("jayce", "aatrox", 0.07),
    ("taliyah", "aurora", 0.07), ("taliyah", "ahri", 0.07), ("taliyah", "sylas", 0.08), ("taliyah", "vi", 0.08),
    ("syndra", "azir", 0.06), ("orianna", "syndra", 0.05), ("viktor", "azir", 0.06),
    ("sylas", "alistar", 0.09), ("sylas", "maokai", 0.08), ("sylas", "gnar", 0.07), ("sylas", "sejuani", 0.08),
    ("ahri", "orianna", 0.06), ("yone", "smolder", 0.08), ("yone", "corki", 0.07),
    ("varus", "kaisa", 0.07), ("kalista", "ezreal", 0.07), ("ashe", "kalista", 0.07), ("ziggs", "jinx", 0.07),
    ("skarner", "nidalee", 0.08), ("skarner", "zyra", 0.07), ("xinzhao", "nidalee", 0.07),
    ("sejuani", "xinzhao", 0.06), ("maokai", "nidalee", 0.07), ("lulu", "vi", 0.08),
    ("karma", "braum", 0.07), ("karma", "alistar", 0.07),
)

SYNERGY_EDGES: Tuple[Tuple[str, str, float], ...] = (
    ("vi", "ahri", 0.09), ("vi", "orianna", 0.09), ("vi", "aurora", 0.08), ("vi", "kaisa", 0.08),
    ("nocturne", "orianna", 0.10), ("nocturne", "neeko", 0.08), ("nocturne", "kaisa", 0.08),
    ("sejuani", "yone", 0.09), ("sejuani", "jax", 0.09), ("sejuani", "renekton", 0.08), ("sejuani", "sylas", 0.08),
    ("jarvaniv", "rumble", 0.10), ("jarvaniv", "orianna", 0.09), ("jarvaniv", "missfortune", 0.09),
    ("rell", "missfortune", 0.09), ("rell", "rumble", 0.09), ("rell", "aurora", 0.09),
    ("kalista", "renata", 0.10), ("kalista", "neeko", 0.08), ("kalista", "nautilus", 0.08),
    ("xayah", "rakan", 0.10), ("kaisa", "nautilus", 0.09), ("kaisa", "rakan", 0.08), ("kaisa", "rell", 0.08),
    ("ashe", "braum", 0.08), ("ashe", "zyra", 0.08), ("ezreal", "karma", 0.09), ("varus", "karma", 0.08),
    ("varus", "ashe", 0.07), ("jinx", "lulu", 0.10), ("jinx", "braum", 0.08),
    ("ivern", "jinx", 0.09), ("ivern", "smolder", 0.08), ("ivern", "corki", 0.07),
    ("maokai", "jayce", 0.09), ("maokai", "varus", 0.08), ("maokai", "ziggs", 0.08),
    ("nidalee", "renekton", 0.09), ("nidalee", "jayce", 0.08), ("nidalee", "pantheon", 0.08),
    ("skarner", "azir", 0.08), ("skarner", "viktor", 0.08), ("ornn", "jinx", 0.08), ("ornn", "smolder", 0.08),
)


# Each team has player names, macro tempo metrics (including GD@15 & Voidgrubs), and tiered pools:
# comfort >= 0.90 -> Stage-Proven (S), 0.84..0.89 -> Scrim-Tested (A), < 0.84 -> Emergency Game 5 (B)
TEAM_PROFILES: Dict[str, Dict] = {
    "cloud9": {
        "id": "cloud9",
        "name": "Cloud9 Kia",
        "tag": "C9",
        "region": "LTA North",
        "playstyle": "Tempo-driven Jungle-Mid 2v2 skirmish, top-side Voidgrubs stacking & fast herald conversion",
        "roster": {"TOP": "Thanatos", "JGL": "Blaber", "MID": "Loki", "BOT": "Zven", "SUP": "Vulcan"},
        "stats": {
            "games_sampled": 34,
            "blue_winrate": 0.65,
            "red_winrate": 0.56,
            "first_grubs_rate": 0.71,
            "first_dragon_rate": 0.59,
            "herald_rate": 0.64,
            "first_tower_rate": 0.68,
            "gd15_avg": 1140,
            "g12_winrate": 0.64,
            "g35_winrate": 0.57,
            "avg_duration_min": 31.4,
        },
        "priority_bans": ["skarner", "aurora", "kalista", "rumble", "vi"],
        "comfort": {
            "TOP": {"ksante": 0.95, "rumble": 0.93, "ambessa": 0.91, "gnar": 0.88, "renekton": 0.87, "jax": 0.85, "jayce": 0.81},
            "JGL": {"vi": 0.96, "xinzhao": 0.94, "viego": 0.91, "skarner": 0.90, "sejuani": 0.88, "leesin": 0.86, "nocturne": 0.82},
            "MID": {"ahri": 0.94, "yone": 0.93, "aurora": 0.92, "orianna": 0.89, "azir": 0.87, "sylas": 0.86, "corki": 0.82},
            "BOT": {"ezreal": 0.94, "kaisa": 0.93, "varus": 0.91, "kalista": 0.89, "ashe": 0.87, "jhin": 0.85, "ziggs": 0.81},
            "SUP": {"rell": 0.95, "rakan": 0.93, "nautilus": 0.92, "alistar": 0.90, "renata": 0.87, "poppy": 0.85, "braum": 0.82},
        },
    },
    "lta_rival": {
        "id": "lta_rival",
        "name": "FlyQuest / LTA Contender",
        "tag": "FLY",
        "region": "LTA North",
        "playstyle": "Pocket-pick Fearless adaptation, lane-swap tempo traps & strong Red-side R5 counters",
        "roster": {"TOP": "Bwipo", "JGL": "Inspired", "MID": "Quad", "BOT": "Massu", "SUP": "Busio"},
        "stats": {
            "games_sampled": 36,
            "blue_winrate": 0.62,
            "red_winrate": 0.64,
            "first_grubs_rate": 0.66,
            "first_dragon_rate": 0.67,
            "herald_rate": 0.65,
            "first_tower_rate": 0.61,
            "gd15_avg": 890,
            "g12_winrate": 0.60,
            "g35_winrate": 0.68,
            "avg_duration_min": 32.8,
        },
        "priority_bans": ["vi", "ksante", "aurora", "kalista", "rell"],
        "comfort": {
            "TOP": {"gragas": 0.94, "renekton": 0.92, "ornn": 0.91, "rumble": 0.89, "sion": 0.88, "gnar": 0.86, "aatrox": 0.82},
            "JGL": {"ivern": 0.95, "skarner": 0.94, "sejuani": 0.92, "maokai": 0.91, "poppy": 0.90, "zyra": 0.88, "viego": 0.84},
            "MID": {"orianna": 0.95, "azir": 0.93, "viktor": 0.92, "corki": 0.90, "taliyah": 0.88, "smolder": 0.86, "syndra": 0.82},
            "BOT": {"kaisa": 0.94, "varus": 0.93, "ezreal": 0.91, "xayah": 0.90, "kalista": 0.88, "jinx": 0.86, "ziggs": 0.82},
            "SUP": {"bard": 0.95, "rell": 0.93, "rakan": 0.92, "renata": 0.90, "braum": 0.88, "nautilus": 0.86, "karma": 0.83},
        },
    },
    "lck_macro": {
        "id": "lck_macro",
        "name": "LCK Macro Benchmark",
        "tag": "LCK",
        "region": "LCK",
        "playstyle": "Structured wave control, high Drake priority & clinical scaling teamfight setups",
        "roster": {"TOP": "Top-S", "JGL": "Jgl-S", "MID": "Mid-S", "BOT": "Bot-S", "SUP": "Sup-S"},
        "stats": {
            "games_sampled": 42,
            "blue_winrate": 0.69,
            "red_winrate": 0.61,
            "first_grubs_rate": 0.62,
            "first_dragon_rate": 0.72,
            "herald_rate": 0.67,
            "first_tower_rate": 0.64,
            "gd15_avg": 1310,
            "g12_winrate": 0.67,
            "g35_winrate": 0.63,
            "avg_duration_min": 34.2,
        },
        "priority_bans": ["yone", "aurora", "kalista", "skarner", "varus"],
        "comfort": {
            "TOP": {"ksante": 0.96, "gnar": 0.93, "ornn": 0.92, "rumble": 0.90, "jax": 0.89, "jayce": 0.88, "ambessa": 0.83},
            "JGL": {"skarner": 0.96, "sejuani": 0.94, "maokai": 0.93, "poppy": 0.91, "vi": 0.90, "nidalee": 0.86, "xinzhao": 0.82},
            "MID": {"azir": 0.97, "orianna": 0.95, "viktor": 0.93, "taliyah": 0.92, "corki": 0.90, "smolder": 0.89, "ahri": 0.83},
            "BOT": {"varus": 0.95, "ashe": 0.94, "kaisa": 0.92, "ezreal": 0.91, "xayah": 0.90, "ziggs": 0.88, "jhin": 0.83},
            "SUP": {"rell": 0.95, "alistar": 0.94, "renata": 0.93, "braum": 0.91, "nautilus": 0.90, "rakan": 0.89, "leona": 0.83},
        },
    },
    "lpl_skirmish": {
        "id": "lpl_skirmish",
        "name": "LPL Dive Benchmark",
        "tag": "LPL",
        "region": "LPL",
        "playstyle": "Relentless river skirmishing, multi-angle dive comps & top-side tower dives",
        "roster": {"TOP": "Top-D", "JGL": "Jgl-D", "MID": "Mid-D", "BOT": "Bot-D", "SUP": "Sup-D"},
        "stats": {
            "games_sampled": 38,
            "blue_winrate": 0.63,
            "red_winrate": 0.62,
            "first_grubs_rate": 0.76,
            "first_dragon_rate": 0.55,
            "herald_rate": 0.70,
            "first_tower_rate": 0.71,
            "gd15_avg": 1480,
            "g12_winrate": 0.65,
            "g35_winrate": 0.59,
            "avg_duration_min": 29.8,
        },
        "priority_bans": ["poppy", "renata", "braum", "azir", "skarner"],
        "comfort": {
            "TOP": {"ambessa": 0.96, "jax": 0.95, "renekton": 0.94, "rumble": 0.92, "aatrox": 0.90, "kennen": 0.88, "ksante": 0.82},
            "JGL": {"vi": 0.96, "xinzhao": 0.94, "leesin": 0.93, "viego": 0.92, "jarvaniv": 0.90, "nocturne": 0.88, "skarner": 0.82},
            "MID": {"sylas": 0.95, "ahri": 0.94, "yone": 0.94, "aurora": 0.92, "akali": 0.91, "leblanc": 0.90, "orianna": 0.82},
            "BOT": {"kaisa": 0.96, "kalista": 0.95, "ezreal": 0.90, "varus": 0.89, "missfortune": 0.88, "xayah": 0.87, "ashe": 0.82},
            "SUP": {"rakan": 0.96, "leona": 0.94, "nautilus": 0.94, "rell": 0.93, "neeko": 0.89, "alistar": 0.88, "braum": 0.82},
        },
    },
}
