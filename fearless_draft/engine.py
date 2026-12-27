"""Practitioner Bo5 Fearless Draft Engine: Oracle's Elixir ingestion, Wilson confidence,
exact 5! bipartite role solver, stage callouts, Fearless Tree branching & 2-ply Expectimax.
"""

from __future__ import annotations

import copy
import csv
import io
import itertools
import json
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .data import (
    CHAMPION_BY_ID,
    CHAMPIONS,
    COUNTER_EDGES,
    ROLES,
    SYNERGY_EDGES,
    TEAM_PROFILES,
    normalize_champion_id,
)

# Official 20-step competitive LoL tournament draft sequence with stage slot labels
# Tuple: (side, action, phase, slot_code)
DRAFT_SEQUENCE: Tuple[Tuple[str, str, int, str], ...] = (
    ("BLUE", "BAN", 1, "BB1"),
    ("RED", "BAN", 1, "RB1"),
    ("BLUE", "BAN", 1, "BB2"),
    ("RED", "BAN", 1, "RB2"),
    ("BLUE", "BAN", 1, "BB3"),
    ("RED", "BAN", 1, "RB3"),
    ("BLUE", "PICK", 1, "B1"),
    ("RED", "PICK", 1, "R1"),
    ("RED", "PICK", 1, "R2"),
    ("BLUE", "PICK", 1, "B2"),
    ("BLUE", "PICK", 1, "B3"),
    ("RED", "PICK", 1, "R3"),
    ("RED", "BAN", 2, "RB4"),
    ("BLUE", "BAN", 2, "BB4"),
    ("RED", "BAN", 2, "RB5"),
    ("BLUE", "BAN", 2, "BB5"),
    ("RED", "PICK", 2, "R4"),
    ("BLUE", "PICK", 2, "B4"),
    ("BLUE", "PICK", 2, "B5"),
    ("RED", "PICK", 2, "R5"),
)

_COUNTER_MAP: Dict[Tuple[str, str], float] = {(w, l): v for w, l, v in COUNTER_EDGES}
_SYNERGY_MAP: Dict[Tuple[str, str], float] = {}
for _a, _b, _v in SYNERGY_EDGES:
    _SYNERGY_MAP[(_a, _b)] = _v
    _SYNERGY_MAP[(_b, _a)] = _v

_OE_ROLE_MAP = {"top": "TOP", "jng": "JGL", "jgl": "JGL", "jungle": "JGL", "mid": "MID", "bot": "BOT", "adc": "BOT", "sup": "SUP", "support": "SUP"}


def wilson_lower_bound(wins: int, games: int, z: float = 1.645) -> float:
    """90% one-sided Wilson score lower bound so a 1-0 fluke never outranks a 12-3 staple."""
    if games <= 0:
        return 0.50
    p = wins / games
    denom = 1.0 + (z * z) / games
    center = p + (z * z) / (2.0 * games)
    margin = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * games)) / games)
    return round(max(0.0, min(1.0, (center - margin) / denom)), 4)


@dataclass
class GameRecord:
    game_number: int
    blue_bans: List[str] = field(default_factory=list)
    red_bans: List[str] = field(default_factory=list)
    blue_picks: List[str] = field(default_factory=list)
    red_picks: List[str] = field(default_factory=list)
    winner: Optional[str] = None

    def to_dict(self) -> Dict:
        return {
            "game_number": self.game_number,
            "blue_bans": list(self.blue_bans),
            "red_bans": list(self.red_bans),
            "blue_picks": list(self.blue_picks),
            "red_picks": list(self.red_picks),
            "winner": self.winner,
        }


@dataclass
class SavedBranch:
    id: str
    name: str
    note: str
    current_game: int
    step_index: int
    blue_bans: List[str]
    red_bans: List[str]
    blue_picks: List[str]
    red_picks: List[str]
    completed_games: List[Dict]

    def to_summary(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "note": self.note,
            "current_game": self.current_game,
            "step_index": self.step_index,
            "blue_picks": list(self.blue_picks),
            "red_picks": list(self.red_picks),
            "locked_games": len(self.completed_games),
        }


@dataclass
class SeriesState:
    mode: str = "hard_fearless"  # hard_fearless | soft_fearless | standard
    blue_team_id: str = "cloud9"
    red_team_id: str = "lta_rival"
    current_game: int = 1
    completed_games: List[GameRecord] = field(default_factory=list)
    blue_bans: List[str] = field(default_factory=list)
    red_bans: List[str] = field(default_factory=list)
    blue_picks: List[str] = field(default_factory=list)
    red_picks: List[str] = field(default_factory=list)
    custom_teams: Dict[str, Dict] = field(default_factory=dict)
    branches: Dict[str, SavedBranch] = field(default_factory=dict)

    @property
    def step_index(self) -> int:
        return len(self.blue_bans) + len(self.red_bans) + len(self.blue_picks) + len(self.red_picks)

    @property
    def is_game_draft_complete(self) -> bool:
        return self.step_index >= len(DRAFT_SEQUENCE)

    @property
    def current_turn(self) -> Optional[Tuple[str, str, int, str]]:
        if self.is_game_draft_complete:
            return None
        return DRAFT_SEQUENCE[self.step_index]

    def get_team_profile(self, side: str) -> Dict:
        tid = self.blue_team_id if side == "BLUE" else self.red_team_id
        if tid in self.custom_teams:
            return self.custom_teams[tid]
        return TEAM_PROFILES.get(tid, TEAM_PROFILES["cloud9"])

    def fearless_locked_for_side(self, side: str) -> Dict[str, int]:
        locked: Dict[str, int] = {}
        if self.mode == "standard":
            return locked
        for g in self.completed_games:
            if self.mode == "hard_fearless":
                for cid in g.blue_picks + g.red_picks:
                    locked.setdefault(cid, g.game_number)
            elif self.mode == "soft_fearless":
                picks = g.blue_picks if side == "BLUE" else g.red_picks
                for cid in picks:
                    locked.setdefault(cid, g.game_number)
        return locked

    def unavailable_for_current_game(self, side: str) -> Set[str]:
        used = set(self.blue_bans + self.red_bans + self.blue_picks + self.red_picks)
        used.update(self.fearless_locked_for_side(side).keys())
        return used

    def apply_action(self, champion_id: str) -> Dict:
        turn = self.current_turn
        if turn is None:
            raise ValueError("Current game draft is already complete (20/20 steps).")
        if champion_id not in CHAMPION_BY_ID:
            raise ValueError(f"Unknown champion_id: {champion_id}")
        side, action, _, _ = turn
        if champion_id in self.unavailable_for_current_game(side):
            raise ValueError(f"Champion '{champion_id}' is unavailable (already picked, banned, or Fearless-locked).")
        if side == "BLUE" and action == "BAN":
            self.blue_bans.append(champion_id)
        elif side == "RED" and action == "BAN":
            self.red_bans.append(champion_id)
        elif side == "BLUE" and action == "PICK":
            self.blue_picks.append(champion_id)
        else:
            self.red_picks.append(champion_id)
        return self.to_dict()

    def undo_action(self) -> Dict:
        if self.step_index == 0:
            return self.to_dict()
        side, action, _, _ = DRAFT_SEQUENCE[self.step_index - 1]
        if side == "BLUE" and action == "BAN":
            self.blue_bans.pop()
        elif side == "RED" and action == "BAN":
            self.red_bans.pop()
        elif side == "BLUE" and action == "PICK":
            self.blue_picks.pop()
        else:
            self.red_picks.pop()
        return self.to_dict()

    def swap_sides(self) -> Dict:
        self.blue_team_id, self.red_team_id = self.red_team_id, self.blue_team_id
        return self.to_dict()

    def lock_game_and_advance(self, winner: str = "BLUE") -> Dict:
        if not self.is_game_draft_complete:
            raise ValueError("Complete all 20 draft turns before locking the game into the Bo5 Fearless vault.")
        if winner not in ("BLUE", "RED"):
            raise ValueError("winner must be 'BLUE' or 'RED'")
        self.completed_games.append(
            GameRecord(
                game_number=self.current_game,
                blue_bans=list(self.blue_bans),
                red_bans=list(self.red_bans),
                blue_picks=list(self.blue_picks),
                red_picks=list(self.red_picks),
                winner=winner,
            )
        )
        if self.current_game < 5:
            self.current_game += 1
            self.blue_bans.clear()
            self.red_bans.clear()
            self.blue_picks.clear()
            self.red_picks.clear()
        return self.to_dict()

    def save_branch(self, name: str, note: str = "") -> Dict:
        bid = f"br_{len(self.branches) + 1}_{self.current_game}_{self.step_index}"
        self.branches[bid] = SavedBranch(
            id=bid,
            name=(name or f"G{self.current_game} Step {self.step_index}").strip(),
            note=note.strip(),
            current_game=self.current_game,
            step_index=self.step_index,
            blue_bans=list(self.blue_bans),
            red_bans=list(self.red_bans),
            blue_picks=list(self.blue_picks),
            red_picks=list(self.red_picks),
            completed_games=[copy.deepcopy(g.to_dict()) for g in self.completed_games],
        )
        return self.to_dict()

    def load_branch(self, branch_id: str) -> Dict:
        if branch_id not in self.branches:
            raise ValueError(f"Unknown branch_id: {branch_id}")
        br = self.branches[branch_id]
        self.current_game = br.current_game
        self.blue_bans = list(br.blue_bans)
        self.red_bans = list(br.red_bans)
        self.blue_picks = list(br.blue_picks)
        self.red_picks = list(br.red_picks)
        self.completed_games = [GameRecord(**copy.deepcopy(g)) for g in br.completed_games]
        return self.to_dict()

    def to_dict(self) -> Dict:
        turn = self.current_turn
        blue_locked = self.fearless_locked_for_side("BLUE")
        red_locked = self.fearless_locked_for_side("RED")
        analysis = analyze_draft(self)
        return {
            "mode": self.mode,
            "blue_team_id": self.blue_team_id,
            "red_team_id": self.red_team_id,
            "current_game": self.current_game,
            "step_index": self.step_index,
            "total_steps": len(DRAFT_SEQUENCE),
            "is_game_draft_complete": self.is_game_draft_complete,
            "current_turn": (
                {"side": turn[0], "action": turn[1], "phase": turn[2], "slot": turn[3]} if turn else None
            ),
            "blue_bans": list(self.blue_bans),
            "red_bans": list(self.red_bans),
            "blue_picks": list(self.blue_picks),
            "red_picks": list(self.red_picks),
            "completed_games": [g.to_dict() for g in self.completed_games],
            "fearless_locked": {"BLUE": blue_locked, "RED": red_locked},
            "branches": [b.to_summary() for b in self.branches.values()],
            "analysis": analysis,
        }


def solve_role_assignment(pick_ids: Sequence[str], team_profile: Optional[Dict] = None) -> Tuple[Dict[str, str], float]:
    n = len(pick_ids)
    if n == 0:
        return {}, 0.0
    champs = [CHAMPION_BY_ID[cid] for cid in pick_ids]
    comfort_map = (team_profile or {}).get("comfort", {})

    best_score = -1e9
    best_assign: Dict[str, str] = {}

    for role_perm in itertools.permutations(ROLES, n):
        score = 0.0
        for ch, role in zip(champs, role_perm):
            if role == ch.roles[0]:
                score += 1.00
            elif role in ch.roles:
                score += 0.88
            else:
                score -= 2.50
            score += 0.25 * comfort_map.get(role, {}).get(ch.id, 0.72)
        if score > best_score:
            best_score = score
            best_assign = {r: ch.id for ch, r in zip(champs, role_perm)}
    return best_assign, round(best_score, 4)


def compute_comp_metrics(pick_ids: Sequence[str], team_profile: Optional[Dict] = None) -> Dict:
    if not pick_ids:
        return {
            "role_assignment": {},
            "damage_split": {"ad": 0.0, "ap": 0.0, "true": 0.0},
            "radar": {k: 0.0 for k in ("engage", "peel", "poke", "split", "scaling", "early_prio", "waveclear", "frontline")},
            "comp_score": 0.0,
            "warnings": [],
            "dominant_archetype": "pending",
        }

    assign, role_fit = solve_role_assignment(pick_ids, team_profile)
    champs = [CHAMPION_BY_ID[cid] for cid in pick_ids]
    n = len(champs)

    ad_share = sum(c.ad for c in champs) / n
    ap_share = sum(c.ap for c in champs) / n
    true_share = sum(c.true_dmg for c in champs) / n

    radar = {
        "engage": round(max(c.engage for c in champs) * 0.55 + (sum(c.engage for c in champs) / n) * 0.45, 3),
        "peel": round(max(c.peel for c in champs) * 0.55 + (sum(c.peel for c in champs) / n) * 0.45, 3),
        "poke": round(sum(c.poke for c in champs) / n, 3),
        "split": round(max(c.split for c in champs) * 0.65 + (sum(c.split for c in champs) / n) * 0.35, 3),
        "scaling": round(sum(c.scaling for c in champs) / n, 3),
        "early_prio": round(sum(c.early_prio for c in champs) / n, 3),
        "waveclear": round(max(c.waveclear for c in champs) * 0.55 + (sum(c.waveclear for c in champs) / n) * 0.45, 3),
        "frontline": round(max(c.frontline for c in champs) * 0.60 + (sum(c.frontline for c in champs) / n) * 0.40, 3),
    }

    warnings: List[str] = []
    balance_bonus = 0.0

    if n >= 3:
        if ad_share > 0.78:
            balance_bonus -= 0.14
            warnings.append("Heavy AD skew (>78%) — armor stacking punishes mid-game")
        elif ap_share > 0.76:
            balance_bonus -= 0.12
            warnings.append("Heavy AP skew (>76%) — MR itemization narrows win window")
        else:
            balance_bonus += 0.08

    if n >= 4:
        if radar["frontline"] < 0.48:
            balance_bonus -= 0.10
            warnings.append("Fragile frontline (<48%) — vulnerable on Baron/Drake vision checks")
        if radar["engage"] < 0.56:
            balance_bonus -= 0.08
            warnings.append("No reliable primary engage (<56%) — hard to force objectives")
        if radar["waveclear"] < 0.64:
            balance_bonus -= 0.06
            warnings.append("Low waveclear (<64%) — mid-tower siege defense risk")

    synergy_sum = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            synergy_sum += _SYNERGY_MAP.get((pick_ids[i], pick_ids[j]), 0.0)

    arch_counts: Dict[str, int] = {}
    for c in champs:
        for a in c.archetypes:
            arch_counts[a] = arch_counts.get(a, 0) + 1
    dominant_arch = max(arch_counts.items(), key=lambda kv: kv[1])[0]
    coherence_bonus = 0.03 * max(0, arch_counts[dominant_arch] - 1)

    comfort_map = (team_profile or {}).get("comfort", {})
    tier_sum = sum(c.tier for c in champs) / n
    comfort_avg = sum(comfort_map.get(r, {}).get(cid, 0.74) for r, cid in assign.items()) / max(1, len(assign))

    off_role_penalty = 0.0
    for r, cid in assign.items():
        if r not in CHAMPION_BY_ID[cid].roles:
            off_role_penalty -= 0.55
            warnings.append(f"Off-role assignment: {CHAMPION_BY_ID[cid].name} -> {r}")

    comp_score = (
        tier_sum * 0.40
        + comfort_avg * 0.25
        + (radar["engage"] + radar["frontline"] + radar["waveclear"] + radar["scaling"] + radar["early_prio"]) * 0.07
        + synergy_sum
        + coherence_bonus
        + balance_bonus
        + off_role_penalty
    )

    return {
        "role_assignment": assign,
        "role_fit_raw": role_fit,
        "damage_split": {"ad": round(ad_share, 3), "ap": round(ap_share, 3), "true": round(true_share, 3)},
        "radar": radar,
        "synergy_bonus": round(synergy_sum, 3),
        "dominant_archetype": dominant_arch,
        "comp_score": round(comp_score, 4),
        "warnings": warnings,
    }


def compute_matchup_ev(blue_picks: Sequence[str], red_picks: Sequence[str]) -> float:
    delta = 0.0
    for bp in blue_picks:
        for rp in red_picks:
            delta += _COUNTER_MAP.get((bp, rp), 0.0)
            delta -= _COUNTER_MAP.get((rp, bp), 0.0)
    return round(delta, 4)


def _readiness_tier(score: float) -> str:
    if score >= 0.90:
        return "STAGE"
    if score >= 0.84:
        return "SCRIM"
    return "EMERGENCY"


def compute_pinch_alerts(state: SeriesState) -> Dict[str, List[Dict]]:
    """Quantify Fearless Draft role pool depletion with Stage/Scrim/Emergency tier breakdown."""
    alerts: Dict[str, List[Dict]] = {"BLUE": [], "RED": []}

    for side in ("BLUE", "RED"):
        profile = state.get_team_profile(side)
        roster = profile.get("roster", {r: r for r in ROLES})
        picks = state.blue_picks if side == "BLUE" else state.red_picks
        assigned, _ = solve_role_assignment(picks, profile)
        filled_roles = set(assigned.keys())
        locked_map = state.fearless_locked_for_side(side)
        current_used = set(state.blue_bans + state.red_bans + state.blue_picks + state.red_picks)
        unavailable = current_used | set(locked_map.keys())

        for role in ROLES:
            role_champs = [c for c in CHAMPIONS if role in c.roles]
            remaining_meta = [c for c in role_champs if c.id not in unavailable and c.tier >= 0.86]
            comfort_pool = profile.get("comfort", {}).get(role, {})
            pool_entries = []
            stage_left = 0
            scrim_left = 0
            for cid, score in sorted(comfort_pool.items(), key=lambda kv: kv[1], reverse=True):
                if cid not in CHAMPION_BY_ID:
                    continue
                tier = _readiness_tier(score)
                status = "AVAILABLE"
                lock_game = locked_map.get(cid)
                if lock_game:
                    status = f"G{lock_game}_LOCK"
                elif cid in current_used:
                    status = "USED_NOW"
                else:
                    if tier == "STAGE":
                        stage_left += 1
                    elif tier == "SCRIM":
                        scrim_left += 1
                pool_entries.append(
                    {
                        "id": cid,
                        "name": CHAMPION_BY_ID[cid].name,
                        "code": CHAMPION_BY_ID[cid].code,
                        "score": score,
                        "tier": tier,
                        "status": status,
                    }
                )

            remaining_comfort_ids = [e["id"] for e in pool_entries if e["status"] == "AVAILABLE" and e["tier"] in ("STAGE", "SCRIM")]
            severity = "OK"
            if role not in filled_roles:
                if stage_left == 0 or len(remaining_comfort_ids) <= 1:
                    severity = "CRITICAL"
                elif stage_left <= 1 or len(remaining_comfort_ids) <= 2:
                    severity = "WARNING"

            alerts[side].append(
                {
                    "role": role,
                    "player": roster.get(role, role),
                    "filled": role in filled_roles,
                    "filled_by": assigned.get(role),
                    "remaining_meta_count": len(remaining_meta),
                    "remaining_stage_count": stage_left,
                    "remaining_comfort_count": len(remaining_comfort_ids),
                    "remaining_comfort_ids": remaining_comfort_ids,
                    "pool": pool_entries,
                    "severity": severity,
                }
            )
    return alerts


def evaluate_board_blue_winprob(state: SeriesState, blue_picks: Sequence[str], red_picks: Sequence[str]) -> Tuple[float, Dict, Dict, float]:
    blue_profile = state.get_team_profile("BLUE")
    red_profile = state.get_team_profile("RED")
    b_comp = compute_comp_metrics(blue_picks, blue_profile)
    r_comp = compute_comp_metrics(red_picks, red_profile)
    matchup = compute_matchup_ev(blue_picks, red_picks)

    b_side_wr = blue_profile.get("stats", {}).get("blue_winrate", 0.52)
    r_side_wr = red_profile.get("stats", {}).get("red_winrate", 0.48)
    side_prior = (b_side_wr - r_side_wr) * 0.28

    # Pad partial draft turns against neutral pro-meta comp score (0.72) so staggered
    # B1 / R1-R2 / B2-B3 pick order never creates artificial +35% pick-first swings.
    neutral_comp = 0.72
    b_dev = (b_comp["comp_score"] - neutral_comp) * (len(blue_picks) / 5.0) if blue_picks else 0.0
    r_dev = (r_comp["comp_score"] - neutral_comp) * (len(red_picks) / 5.0) if red_picks else 0.0

    raw_logit = (b_dev - r_dev) * 3.4 + matchup * 4.2 + side_prior
    prob = 1.0 / (1.0 + math.exp(-raw_logit))
    return round(prob, 4), b_comp, r_comp, matchup


def _candidate_immediate_score(
    state: SeriesState,
    side: str,
    action: str,
    phase: int,
    cid: str,
    pinch_alerts: Dict[str, List[Dict]],
) -> Tuple[float, Dict[str, float], str]:
    champ = CHAMPION_BY_ID[cid]
    opp_side = "RED" if side == "BLUE" else "BLUE"
    my_profile = state.get_team_profile(side)
    opp_profile = state.get_team_profile(opp_side)
    my_picks = list(state.blue_picks if side == "BLUE" else state.red_picks)
    opp_picks = list(state.red_picks if side == "BLUE" else state.blue_picks)
    series_pressure = 1.0 + 0.18 * (state.current_game - 1)

    if action == "PICK":
        new_picks = my_picks + [cid]
        assign_after, _ = solve_role_assignment(new_picks, my_profile)
        assigned_role = next((r for r, c in assign_after.items() if c == cid), champ.roles[0])
        if assigned_role not in champ.roles:
            return -9.0, {"winprob_delta": -9.0}, "Off-role conflict"

        before_wp, _, _, _ = evaluate_board_blue_winprob(
            state,
            my_picks if side == "BLUE" else opp_picks,
            opp_picks if side == "BLUE" else my_picks,
        )
        after_wp, _, _, _ = evaluate_board_blue_winprob(
            state,
            new_picks if side == "BLUE" else opp_picks,
            opp_picks if side == "BLUE" else new_picks,
        )
        wp_delta = (after_wp - before_wp) if side == "BLUE" else (before_wp - after_wp)
        matchup_delta = sum(_COUNTER_MAP.get((cid, op), 0.0) - _COUNTER_MAP.get((op, cid), 0.0) for op in opp_picks)
        synergy_delta = sum(_SYNERGY_MAP.get((cid, mp), 0.0) for mp in my_picks)
        comfort = my_profile.get("comfort", {}).get(assigned_role, {}).get(cid, 0.72)
        flex_bonus = (0.045 * (len(champ.roles) - 1)) if phase == 1 else (0.015 * (len(champ.roles) - 1))

        pinch_bonus = 0.0
        pinch_roles = []
        for entry in pinch_alerts[opp_side]:
            if not entry["filled"] and cid in entry["remaining_comfort_ids"]:
                weight = 0.08 if entry["severity"] == "CRITICAL" else (0.045 if entry["severity"] == "WARNING" else 0.02)
                pinch_bonus += weight * series_pressure
                pinch_roles.append(entry["role"])

        total = wp_delta * 1.8 + champ.tier * 0.20 + comfort * 0.18 + flex_bonus + pinch_bonus + synergy_delta * 0.35
        reasons = []
        if comfort >= 0.90:
            reasons.append(f"Stage-proven {assigned_role} ({int(comfort * 100)}%)")
        if matchup_delta > 0.03:
            reasons.append(f"Counters enemy core (+{matchup_delta:.2f} EV)")
        if synergy_delta > 0.05:
            reasons.append(f"Comp synergy (+{synergy_delta:.2f})")
        if champ.is_flex and phase == 1:
            reasons.append(f"Masks {'/'.join(champ.roles)} flex")
        if pinch_roles:
            reasons.append(f"G{state.current_game} pinch vs {opp_side} {'/'.join(pinch_roles)}")
        if not reasons:
            reasons.append(f"Meta-stable {assigned_role} ({champ.archetypes[0]})")

        return round(total, 4), {
            "winprob_delta": round(wp_delta, 4),
            "matchup_ev": round(matchup_delta, 4),
            "synergy_ev": round(synergy_delta, 4),
            "flex_value": round(flex_bonus, 4),
            "pinch_value": round(pinch_bonus, 4),
            "comfort": round(comfort, 3),
        }, " · ".join(reasons[:2])

    opp_assigned, _ = solve_role_assignment(opp_picks, opp_profile)
    opp_filled = set(opp_assigned.keys())
    open_roles_for_champ = [r for r in champ.roles if r not in opp_filled]
    if not open_roles_for_champ:
        return -1.0, {"threat_ev": 0.0}, "Opponent already filled champion's roles"

    opp_comfort = max(opp_profile.get("comfort", {}).get(r, {}).get(cid, 0.72) for r in open_roles_for_champ)
    counter_risk = sum(_COUNTER_MAP.get((cid, mp), 0.0) for mp in my_picks)
    opp_synergy_risk = sum(_SYNERGY_MAP.get((cid, op), 0.0) for op in opp_picks)
    prio_ban_bonus = 0.07 if cid in my_profile.get("priority_bans", []) else 0.0

    pinch_value = 0.0
    pinch_roles = []
    for entry in pinch_alerts[opp_side]:
        if not entry["filled"] and cid in entry["remaining_comfort_ids"]:
            weight = 0.14 if entry["severity"] == "CRITICAL" else (0.08 if entry["severity"] == "WARNING" else 0.025)
            pinch_value += weight * series_pressure
            pinch_roles.append(entry["role"])

    flex_threat = 0.04 * (len(open_roles_for_champ) - 1) if phase == 1 else 0.01
    total = champ.tier * 0.30 + opp_comfort * 0.28 + counter_risk * 1.45 + opp_synergy_risk * 0.95 + pinch_value + prio_ban_bonus + flex_threat

    reasons = []
    if counter_risk > 0.04:
        reasons.append(f"Blocks hard counter (-{counter_risk:.2f})")
    if pinch_roles:
        reasons.append(f"Pinches {opp_side} {'/'.join(pinch_roles)} pool")
    if opp_comfort >= 0.92:
        reasons.append(f"Denies signature ({int(opp_comfort * 100)}%)")
    if opp_synergy_risk > 0.06:
        reasons.append("Breaks enemy combo")
    if not reasons:
        reasons.append(f"Removes S-tier {open_roles_for_champ[0]}")

    return round(total, 4), {
        "threat_ev": round(champ.tier * 0.30 + opp_comfort * 0.28, 4),
        "counter_risk": round(counter_risk, 4),
        "synergy_denial": round(opp_synergy_risk, 4),
        "pinch_value": round(pinch_value, 4),
        "priority_ban": round(prio_ban_bonus, 4),
    }, " · ".join(reasons[:2])


def recommend_actions(state: SeriesState, top_k: int = 5) -> List[Dict]:
    turn = state.current_turn
    if turn is None:
        return []
    side, action, phase, _ = turn
    unavailable = state.unavailable_for_current_game(side)
    pinch_alerts = compute_pinch_alerts(state)

    candidates = [c.id for c in CHAMPIONS if c.id not in unavailable]
    scored = []
    for cid in candidates:
        base_score, breakdown, reason = _candidate_immediate_score(state, side, action, phase, cid, pinch_alerts)
        if base_score <= -5.0:
            continue
        scored.append((base_score, cid, breakdown, reason))

    scored.sort(key=lambda item: item[0], reverse=True)

    refined = []
    next_turn = DRAFT_SEQUENCE[state.step_index + 1] if state.step_index + 1 < len(DRAFT_SEQUENCE) else None
    for base_score, cid, breakdown, reason in scored[:10]:
        lookahead_adj = 0.0
        if action == "PICK" and next_turn is not None and next_turn[0] != side and next_turn[1] == "PICK":
            opp_unavail = set(unavailable) | {cid}
            worst_counter = max(
                (_COUNTER_MAP.get((opp_c.id, cid), 0.0) for opp_c in CHAMPIONS if opp_c.id not in opp_unavail),
                default=0.0,
            )
            lookahead_adj = -0.35 * worst_counter

        final_score = round(base_score + lookahead_adj, 4)
        ch = CHAMPION_BY_ID[cid]
        hold_risk = _compute_hold_risk(state, side, action, cid, pinch_alerts)
        refined.append(
            {
                "champion_id": cid,
                "name": ch.name,
                "code": ch.code,
                "roles": list(ch.roles),
                "is_flex": ch.is_flex,
                "score": final_score,
                "lookahead_adj": round(lookahead_adj, 4),
                "hold_risk": hold_risk,
                "breakdown": breakdown,
                "reason": reason,
            }
        )

    refined.sort(key=lambda r: r["score"], reverse=True)
    return refined[:top_k]


def _compute_hold_risk(
    state: SeriesState,
    side: str,
    action: str,
    cid: str,
    pinch_alerts: Dict[str, List[Dict]],
) -> Dict:
    """Bo5 Fearless Economy: quantify opportunity cost of spending a Stage-proven pick before Game 5."""
    if action != "PICK" or state.mode == "standard" or state.current_game >= 5:
        return {"level": "NEUTRAL", "label": "G5 / BAN", "stage_left_after": 0}

    ch = CHAMPION_BY_ID[cid]
    my_alerts = pinch_alerts.get(side, [])
    relevant = [a for a in my_alerts if not a["filled"] and a["role"] in ch.roles]
    if not relevant:
        return {"level": "SAFE", "label": "POOL OK", "stage_left_after": 2}

    target = min(relevant, key=lambda a: a["remaining_stage_count"])
    is_stage = any(p["id"] == cid and p["tier"] == "STAGE" and p["status"] == "AVAILABLE" for p in target["pool"])
    left_after = max(0, target["remaining_stage_count"] - (1 if is_stage else 0))
    games_remaining = 5 - state.current_game

    if left_after == 0 and games_remaining >= 1:
        return {"level": "HIGH", "label": f"BURN · 0S ({target['role']})", "stage_left_after": 0}
    if left_after <= 1 and games_remaining >= 2:
        return {"level": "WATCH", "label": f"WATCH · {left_after}S ({target['role']})", "stage_left_after": left_after}
    return {"level": "SAFE", "label": f"SAFE · {left_after}S ({target['role']})", "stage_left_after": left_after}


def compute_active_edges(blue_picks: Sequence[str], red_picks: Sequence[str]) -> Dict[str, List[Dict]]:
    """Return every active directed Counter & Synergy edge currently live on the draft board."""
    counters: List[Dict] = []
    for bp in blue_picks:
        for rp in red_picks:
            w_b = _COUNTER_MAP.get((bp, rp), 0.0)
            if w_b > 0:
                counters.append(
                    {
                        "side": "BLUE",
                        "winner": CHAMPION_BY_ID[bp].name,
                        "winner_code": CHAMPION_BY_ID[bp].code,
                        "loser": CHAMPION_BY_ID[rp].name,
                        "loser_code": CHAMPION_BY_ID[rp].code,
                        "weight": round(w_b, 3),
                    }
                )
            w_r = _COUNTER_MAP.get((rp, bp), 0.0)
            if w_r > 0:
                counters.append(
                    {
                        "side": "RED",
                        "winner": CHAMPION_BY_ID[rp].name,
                        "winner_code": CHAMPION_BY_ID[rp].code,
                        "loser": CHAMPION_BY_ID[bp].name,
                        "loser_code": CHAMPION_BY_ID[bp].code,
                        "weight": round(w_r, 3),
                    }
                )
    counters.sort(key=lambda x: x["weight"], reverse=True)

    synergies: List[Dict] = []
    for side_label, picks in (("BLUE", blue_picks), ("RED", red_picks)):
        for i in range(len(picks)):
            for j in range(i + 1, len(picks)):
                w = _SYNERGY_MAP.get((picks[i], picks[j]), 0.0)
                if w > 0:
                    synergies.append(
                        {
                            "side": side_label,
                            "a": CHAMPION_BY_ID[picks[i]].name,
                            "b": CHAMPION_BY_ID[picks[j]].name,
                            "weight": round(w, 3),
                        }
                    )
    synergies.sort(key=lambda x: x["weight"], reverse=True)

    # Deep Fearless Games 3-5 often surface novel champion pairs outside top meta pairs:
    # derive deterministic profile-based tactical edges when static pairs are sparse.
    if not counters and blue_picks and red_picks:
        for bp in blue_picks:
            bc = CHAMPION_BY_ID[bp]
            for rp in red_picks:
                rc = CHAMPION_BY_ID[rp]
                if bc.poke >= 0.75 and rc.engage >= 0.78 and rc.frontline >= 0.70:
                    counters.append({"side": "BLUE", "winner": bc.name, "winner_code": bc.code, "loser": rc.name, "loser_code": rc.code, "weight": 0.032})
                elif rc.engage >= 0.80 and bc.frontline <= 0.35 and bc.peel <= 0.45:
                    counters.append({"side": "RED", "winner": rc.name, "winner_code": rc.code, "loser": bc.name, "loser_code": bc.code, "weight": 0.030})
        counters = counters[:3]

    if not synergies:
        for side_label, picks in (("BLUE", blue_picks), ("RED", red_picks)):
            for i in range(len(picks)):
                for j in range(i + 1, len(picks)):
                    ca, cb = CHAMPION_BY_ID[picks[i]], CHAMPION_BY_ID[picks[j]]
                    shared = set(ca.archetypes) & set(cb.archetypes)
                    if shared and (ca.engage + cb.engage >= 1.35 or ca.poke + cb.poke >= 1.25):
                        synergies.append({"side": side_label, "a": ca.name, "b": cb.name, "weight": 0.035})
        synergies = synergies[:4]

    return {"counters": counters[:6], "synergies": synergies[:6]}


def compute_wp_timeline(state: SeriesState) -> Dict:
    """Reconstruct turn-by-turn Blue win probability trajectory and biggest draft inflection pick."""
    b_wp0, _, _, _ = evaluate_board_blue_winprob(state, [], [])
    points: List[Dict] = [
        {"step": 0, "slot": "START", "side": "NONE", "action": "OPEN", "champion_name": "Prior", "blue_wp": b_wp0, "delta_wp": 0.0}
    ]
    bi_ban = ri_ban = bi_pick = ri_pick = 0
    b_picks: List[str] = []
    r_picks: List[str] = []
    prev_wp = b_wp0
    biggest: Optional[Dict] = None

    for step in range(state.step_index):
        side, action, _, slot = DRAFT_SEQUENCE[step]
        if side == "BLUE" and action == "BAN":
            cid = state.blue_bans[bi_ban]
            bi_ban += 1
        elif side == "RED" and action == "BAN":
            cid = state.red_bans[ri_ban]
            ri_ban += 1
        elif side == "BLUE" and action == "PICK":
            cid = state.blue_picks[bi_pick]
            bi_pick += 1
            b_picks.append(cid)
        else:
            cid = state.red_picks[ri_pick]
            ri_pick += 1
            r_picks.append(cid)

        wp, _, _, _ = evaluate_board_blue_winprob(state, b_picks, r_picks)
        delta = round(wp - prev_wp, 4)
        pt = {
            "step": step + 1,
            "slot": slot,
            "side": side,
            "action": action,
            "champion_id": cid,
            "champion_name": CHAMPION_BY_ID[cid].name,
            "blue_wp": wp,
            "delta_wp": delta,
        }
        points.append(pt)
        if action == "PICK" and (biggest is None or abs(delta) > abs(biggest["delta_wp"])):
            biggest = pt
        prev_wp = wp

    return {"points": points, "biggest_swing": biggest}


def compute_side_selection_advisor(state: SeriesState, pinch_alerts: Dict[str, List[Dict]]) -> Dict:
    """Bo5 Game N+1 Side Selection Advisor (BLUE B1 Power vs RED R5 Counter-Pick)."""
    locked_global = set(state.fearless_locked_for_side("BLUE").keys()) | set(state.fearless_locked_for_side("RED").keys())
    open_s_tier = [c for c in CHAMPIONS if c.id not in locked_global and c.tier >= 0.91]
    bp = state.get_team_profile("BLUE")
    rp = state.get_team_profile("RED")

    # Blue thrives when multiple S-tier OP picks remain open; Red R5 counter spikes in Games 3-5
    # once global Fearless lockouts deplete S-tier picks and pinch opponent pools.
    b_wr = bp.get("stats", {}).get("blue_winrate", 0.52)
    r_wr = bp.get("stats", {}).get("red_winrate", 0.48)
    n_g = max(1, int(bp.get("stats", {}).get("games_sampled", 10)))
    # Empirical-Bayes damping toward 52%/48% so a 2-game GRID series never claims a "+100% edge"
    damp = min(1.0, n_g / 10.0)
    blue_side_edge = round(((b_wr - r_wr) * damp + 0.04 * (1.0 - damp)) * 100.0, 1)
    s_tier_score = (len(open_s_tier) - 10) * 1.4
    deep_series_red_bonus = max(0, state.current_game - 2) * 3.8
    opp_shallow_roles = sum(1 for a in pinch_alerts["RED"] if a["remaining_stage_count"] <= 1)
    r5_counter_bonus = opp_shallow_roles * 2.5

    net_blue = round(blue_side_edge + s_tier_score - deep_series_red_bonus - r5_counter_bonus, 1)
    rec_side = "BLUE" if net_blue >= 0 else "RED"
    confidence = min(92, int(56 + abs(net_blue) * 2.2))
    next_g = min(5, state.current_game + (1 if state.is_game_draft_complete else 0))

    if rec_side == "BLUE":
        rationale = (
            f"{len(open_s_tier)} S-tier power picks remain unlocked for Game {next_g} — "
            f"B1 first-pick control outweighs R5 counter-pick (damped Blue side edge {blue_side_edge:+.1f}% over {n_g}G)."
        )
    else:
        rationale = (
            f"Only {len(open_s_tier)} S-tier picks remain in Game {next_g} with {opp_shallow_roles} shallow enemy pools — "
            f"Red R5 last-pick counter-pick + Phase-2 ban control maximizes Bo5 leverage."
        )
    return {
        "target_game": next_g,
        "recommended_side": rec_side,
        "confidence_pct": confidence,
        "open_s_tier_count": len(open_s_tier),
        "locked_total": len(locked_global),
        "rationale": rationale,
    }


def predict_enemy_phase2_bans(state: SeriesState, pinch_alerts: Dict[str, List[Dict]], top_k: int = 3) -> List[Dict]:
    """Predict the opponent's highest-EV Phase-2 target bans against our current open roles."""
    turn = state.current_turn
    my_side = turn[0] if turn else "BLUE"
    opp_side = "RED" if my_side == "BLUE" else "BLUE"
    unavailable = state.unavailable_for_current_game(opp_side)

    my_profile = state.get_team_profile(my_side)
    my_picks = state.blue_picks if my_side == "BLUE" else state.red_picks
    my_assigned, _ = solve_role_assignment(my_picks, my_profile)
    my_open_roles = [r for r in ROLES if r not in my_assigned]
    if not my_open_roles:
        return []

    threats: List[Tuple[float, Dict]] = []
    for entry in pinch_alerts[my_side]:
        if entry["filled"]:
            continue
        role = entry["role"]
        urgency = 1.35 if entry["severity"] == "CRITICAL" else (1.15 if entry["severity"] == "WARNING" else 0.90)
        for p in entry["pool"]:
            if p["status"] != "AVAILABLE" or p["id"] in unavailable:
                continue
            ch = CHAMPION_BY_ID[p["id"]]
            syn = sum(_SYNERGY_MAP.get((ch.id, mp), 0.0) for mp in my_picks)
            score = round((p["score"] * 0.65 + ch.tier * 0.35 + syn * 1.6) * urgency, 3)
            pct = min(96, max(48, int(round(score * 72))))
            threats.append(
                (
                    score,
                    {
                        "champion_id": ch.id,
                        "name": ch.name,
                        "code": ch.code,
                        "target_role": role,
                        "player": entry["player"],
                        "probability_pct": pct,
                        "reason": f"Pinches {my_side} {role} ({entry['remaining_stage_count']}S left)" if entry["severity"] != "OK" else f"Denies {entry['player']} {p['tier']} {role}",
                    },
                )
            )
    threats.sort(key=lambda kv: kv[0], reverse=True)
    seen: Set[str] = set()
    out: List[Dict] = []
    for _, item in threats:
        if item["champion_id"] in seen:
            continue
        seen.add(item["champion_id"])
        out.append(item)
        if len(out) >= top_k:
            break
    return out


def build_stage_callout(state: SeriesState, pinch_alerts: Dict[str, List[Dict]], recs: List[Dict]) -> Dict:
    """Generate the single crisp tactical callout an assistant coach shouts during a 30s timer."""
    turn = state.current_turn
    if turn is None:
        return {
            "severity": "READY",
            "tag": f"G{state.current_game} LOCKED",
            "headline": f"Game {state.current_game} draft complete (20/20). Record winner to burn 10 champions into the Bo5 Fearless vault.",
        }
    side, action, phase, slot = turn
    opp_side = "RED" if side == "BLUE" else "BLUE"
    opp_critical = [p for p in pinch_alerts[opp_side] if not p["filled"] and p["severity"] in ("CRITICAL", "WARNING")]
    top_rec = recs[0] if recs else None

    if action == "BAN" and phase == 2 and opp_critical:
        target = opp_critical[0]
        stage_names = [p["name"] for p in target["pool"] if p["status"] == "AVAILABLE" and p["tier"] == "STAGE"][:3]
        c_names = ", ".join(stage_names) if stage_names else "none"
        st_cnt = target["remaining_stage_count"]
        pick_word = "pick" if st_cnt == 1 else "picks"
        return {
            "severity": "PINCH",
            "tag": f"{slot} PHASE-2 PINCH",
            "headline": f"{opp_side} {target['role']} ({target['player']}) is still open with only {st_cnt} Stage-proven {pick_word} left ({c_names}). Ban {top_rec['name'] if top_rec else ''} now to force off-comfort.",
        }
    if slot == "R5" and top_rec:
        return {
            "severity": "COUNTER",
            "tag": "R5 LAST-PICK COUNTER",
            "headline": f"Red holds final counter-pick: {top_rec['name']} maximizes direct lane/comp EV ({top_rec['reason']}).",
        }
    if slot == "B1" and top_rec:
        return {
            "severity": "OPENING",
            "tag": f"G{state.current_game} B1 POWER",
            "headline": f"Opening B1 priority: {top_rec['name']} ({'/'.join(top_rec['roles'])}) — {top_rec['reason']}.",
        }
    if top_rec:
        return {
            "severity": "TACTICAL",
            "tag": f"{slot} · {side} {action}",
            "headline": f"Recommended {action.lower()}: {top_rec['name']} ({top_rec['score']:+.2f}) — {top_rec['reason']}.",
        }
    return {"severity": "TACTICAL", "tag": slot, "headline": "Select next legal champion."}


def analyze_draft(state: SeriesState) -> Dict:
    blue_wp, b_comp, r_comp, matchup_ev = evaluate_board_blue_winprob(state, state.blue_picks, state.red_picks)
    pinch_alerts = compute_pinch_alerts(state)
    recs = recommend_actions(state, top_k=5)
    callout = build_stage_callout(state, pinch_alerts, recs)
    active_edges = compute_active_edges(state.blue_picks, state.red_picks)
    wp_timeline = compute_wp_timeline(state)
    side_advisor = compute_side_selection_advisor(state, pinch_alerts)
    phase2_threats = predict_enemy_phase2_bans(state, pinch_alerts, top_k=3)
    return {
        "blue_win_prob": blue_wp,
        "red_win_prob": round(1.0 - blue_wp, 4),
        "matchup_ev": matchup_ev,
        "blue_comp": b_comp,
        "red_comp": r_comp,
        "active_edges": active_edges,
        "wp_timeline": wp_timeline,
        "side_advisor": side_advisor,
        "phase2_threats": phase2_threats,
        "pinch_alerts": pinch_alerts,
        "recommendations": recs,
        "stage_callout": callout,
        "blue_profile": state.get_team_profile("BLUE"),
        "red_profile": state.get_team_profile("RED"),
    }


def _parse_oracles_elixir_csv(rows: List[Dict[str, str]], target_team: Optional[str]) -> Dict:
    """Native ingestion for official Oracle's Elixir 2025/2026 match CSV exports."""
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

    for gid, grows in by_game.items():
        # Prefer participantid 100/200 or position=='team' for aggregate game stats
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
    return {
        "id": slug or "oe_imported",
        "name": f"{chosen_team} (Oracle's Elixir)",
        "tag": chosen_team[:3].upper(),
        "region": "Oracle's Elixir CSV",
        "playstyle": f"Ingested {n} Oracle's Elixir games · GD@15 {int(sum(gd15_vals)/len(gd15_vals)) if gd15_vals else 0:+d} · Grubs {int(round(grubs_hits/n*100))}%",
        "roster": roster,
        "stats": {
            "games_sampled": n,
            "blue_winrate": round(blue_w / blue_g, 3) if blue_g else 0.5,
            "red_winrate": round(red_w / red_g, 3) if red_g else 0.5,
            "first_grubs_rate": round(grubs_hits / n, 3),
            "first_dragon_rate": round(dragons / n, 3),
            "herald_rate": round(heralds / n, 3),
            "first_tower_rate": round(towers / n, 3),
            "gd15_avg": int(round(sum(gd15_vals) / len(gd15_vals))) if gd15_vals else 0,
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
    """Auto-detecting CSV importer supporting both Official Oracle's Elixir CSV and Coach Scrim CSV."""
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
    """Native GRID Esports Series State API JSON parser (GraphQL seriesState schema).

    Extracts BOTH team scouting profiles (Blue/Red WR, objectives, Wilson-filtered comfort pools,
    draftActions bans) AND completed Bo5 GameRecords ready to hydrate the Fearless Lockout Vault.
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
            is_blue = drafter_id == str(blue_t.get("id", "")) or str(team_by_id.get(drafter_id, {}).get("side", "")).lower() == "blue"
            if atype == "ban":
                (b_bans if is_blue else r_bans).append(cid)
            elif atype == "pick":
                (b_picks if is_blue else r_picks).append(cid)

        # Fallback to player character list if draftActions omits picks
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
        # Merge live GRID series picks onto the matching team's season baseline pool so
        # hydrating 2 completed Bo5 games reflects realistic remaining Game 3-5 pool depth.
        t_low = tname.lower()
        base_profile = (
            TEAM_PROFILES["cloud9"]
            if "cloud9" in t_low or "c9" in t_low
            else (TEAM_PROFILES["lta_rival"] if "fly" in t_low or "liquid" in t_low else TEAM_PROFILES["lck_macro"])
        )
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
            "playstyle": f"GRID Bo5 Feed ({n}G) · Baron {int(round(bk['barons']/n*100))}% · Grubs {int(round(bk['grubs']/n*100))}% · Est GD@15 {gd_avg:+d}g",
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
    primary_name = target_team.strip() if (target_team and target_team.strip() in profiles) else team_names[0]
    opp_name = next((tn for tn in team_names if tn != primary_name), primary_name)
    return {
        "series_id": str(series.get("id") or "grid-bo5-series"),
        "primary_profile": profiles[primary_name],
        "opponent_profile": profiles[opp_name],
        "profiles": profiles,
        "completed_games": completed_records,
        "locked_champion_count": len({cid for g in completed_records for cid in (g["blue_picks"] + g["red_picks"])}),
    }


def generate_coach_brief_markdown(state: SeriesState) -> str:
    snap = state.to_dict()
    a = snap["analysis"]
    bp = a["blue_profile"]
    rp = a["red_profile"]
    lines = [
        f"# FEARLESS DESK — Bo5 Coach Stage Binder (Game {state.current_game})",
        "",
        f"- **Format**: `{state.mode}` · **Stage Callout**: {a['stage_callout']['headline']}",
        f"- **Blue Side**: **{bp['name']}** (`Blue WR {int(bp['stats']['blue_winrate']*100)}%` · `GD@15 {bp['stats'].get('gd15_avg', 0):+d}` · `Grubs {int(bp['stats']['first_grubs_rate']*100)}%`)",
        f"- **Red Side**: **{rp['name']}** (`Red WR {int(rp['stats']['red_winrate']*100)}%` · `GD@15 {rp['stats'].get('gd15_avg', 0):+d}` · `Drake {int(rp['stats']['first_dragon_rate']*100)}%`)",
        f"- **Live Win Probability**: Blue **`{a['blue_win_prob']*100:.1f}%`** vs Red **`{a['red_win_prob']*100:.1f}%`** (`Matchup EV {a['matchup_ev']:+.3f}`)",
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
            lines.append(f"{idx}. **{rec['name']}** (`{rec['score']:+.3f}`, `{'/'.join(rec['roles'])}`) — {rec['reason']}")
    else:
        lines.append("- Game draft complete (20/20).")

    lines.extend(["", "## 4. Open-Role Fearless Pinch Watch & Side Selection"])
    sa = a.get("side_advisor", {})
    if sa:
        lines.append(f"- **Game {sa.get('target_game')} Side Selection**: Recommend **{sa.get('recommended_side')} SIDE** (`{sa.get('confidence_pct')}%` confidence) — {sa.get('rationale')}")
    for side in ("BLUE", "RED"):
        risky = [p for p in a["pinch_alerts"][side] if p["severity"] in ("CRITICAL", "WARNING")]
        if risky:
            lines.append(
                f"- **{side}**: "
                + ", ".join(f"{p['role']} ({p['player']}: {p['severity']}, {p['remaining_stage_count']} Stage left)" for p in risky)
            )
        else:
            lines.append(f"- **{side}**: Healthy Stage-proven pool depth across all open roles.")

    return "\n".join(lines) + "\n"
