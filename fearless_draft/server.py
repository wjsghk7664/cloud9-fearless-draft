"""Zero-dependency HTTP & JSON API server for FearlessDraft Studio v2 (Fearless Desk)."""

from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict
from urllib.parse import urlparse

from .data import CHAMPIONS, TEAM_PROFILES
from .engine import (
    DRAFT_SEQUENCE,
    GameRecord,
    SeriesState,
    generate_coach_brief_markdown,
    import_grid_series_json,
    import_scrim_csv,
    recommend_actions,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"

SAMPLE_ORACLES_ELIXIR_CSV = """gameid,participantid,side,position,playername,teamname,champion,ban1,ban2,ban3,ban4,ban5,result,gamelength,firstdragon,firstherald,firsttower,void_grubs,opp_void_grubs,golddiffat15
LTA2026_W4_G1,1,Blue,top,Thanatos,Cloud9 Kia,Rumble,,,,,,1,1820,1,1,1,5,1,920
LTA2026_W4_G1,2,Blue,jng,Blaber,Cloud9 Kia,Vi,,,,,,1,1820,1,1,1,5,1,680
LTA2026_W4_G1,3,Blue,mid,Loki,Cloud9 Kia,Ahri,,,,,,1,1820,1,1,1,5,1,410
LTA2026_W4_G1,4,Blue,bot,Zven,Cloud9 Kia,Kai'Sa,,,,,,1,1820,1,1,1,5,1,530
LTA2026_W4_G1,5,Blue,sup,Vulcan,Cloud9 Kia,Rell,,,,,,1,1820,1,1,1,5,1,210
LTA2026_W4_G1,100,Blue,team,,Cloud9 Kia,,Skarner,Aurora,Kalista,Poppy,Renata Glasc,1,1820,1,1,1,5,1,2750
LTA2026_W4_G2,6,Red,top,Thanatos,Cloud9 Kia,K'Sante,,,,,,1,1960,0,1,1,4,2,340
LTA2026_W4_G2,7,Red,jng,Blaber,Cloud9 Kia,Xin Zhao,,,,,,1,1960,0,1,1,4,2,720
LTA2026_W4_G2,8,Red,mid,Loki,Cloud9 Kia,Yone,,,,,,1,1960,0,1,1,4,2,490
LTA2026_W4_G2,9,Red,bot,Zven,Cloud9 Kia,Ezreal,,,,,,1,1960,0,1,1,4,2,180
LTA2026_W4_G2,10,Red,sup,Vulcan,Cloud9 Kia,Rakan,,,,,,1,1960,0,1,1,4,2,110
LTA2026_W4_G2,200,Red,team,,Cloud9 Kia,,Skarner,Aurora,Varus,Vi,Maokai,1,1960,0,1,1,4,2,1840
LTA2026_W4_G3,1,Blue,top,Thanatos,Cloud9 Kia,Ambessa,,,,,,0,2190,1,0,0,2,4,-420
LTA2026_W4_G3,2,Blue,jng,Blaber,Cloud9 Kia,Viego,,,,,,0,2190,1,0,0,2,4,-310
LTA2026_W4_G3,3,Blue,mid,Loki,Cloud9 Kia,Orianna,,,,,,0,2190,1,0,0,2,4,150
LTA2026_W4_G3,4,Blue,bot,Zven,Cloud9 Kia,Varus,,,,,,0,2190,1,0,0,2,4,-260
LTA2026_W4_G3,5,Blue,sup,Vulcan,Cloud9 Kia,Alistar,,,,,,0,2190,1,0,0,2,4,-90
LTA2026_W4_G3,100,Blue,team,,Cloud9 Kia,,Aurora,Kalista,Skarner,Azir,Braum,0,2190,1,0,0,2,4,-930
"""

SAMPLE_SCRIM_CSV = """side,result,first_grubs,first_dragon,herald,first_tower,duration_min,gd15,top,jgl,mid,bot,sup,bans
BLUE,W,1,1,1,1,28.5,2400,rumble,vi,ahri,kaisa,rell,skarner|aurora|kalista
RED,W,1,0,1,1,30.2,1450,ksante,xinzhao,yone,ezreal,rakan,vi|aurora|varus
BLUE,L,0,1,0,0,35.8,-1100,gnar,sejuani,orianna,varus,alistar,skarner|yone|kalista
RED,W,1,1,1,1,29.4,1900,ambessa,viego,aurora,kaisa,nautilus,rumble|skarner|renata
BLUE,W,1,0,1,1,31.0,1650,renekton,vi,sylas,kalista,renata,aurora|skarner|poppy
RED,L,0,0,0,1,33.7,-650,jax,skarner,azir,ashe,braum,vi|rumble|kalista
"""

SAMPLE_GRID_SERIES_JSON = json.dumps(
    {
        "data": {
            "seriesState": {
                "id": "grid-lta-2026-bo5-c9-fly",
                "format": "best-of-5",
                "games": [
                    {
                        "sequenceNumber": 1,
                        "finished": True,
                        "draftActions": [
                            {"sequenceNumber": "1", "type": "ban", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Skarner"}},
                            {"sequenceNumber": "2", "type": "ban", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Aurora"}},
                            {"sequenceNumber": "3", "type": "ban", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Kalista"}},
                            {"sequenceNumber": "4", "type": "ban", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Vi"}},
                            {"sequenceNumber": "5", "type": "ban", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Poppy"}},
                            {"sequenceNumber": "6", "type": "ban", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Yone"}},
                            {"sequenceNumber": "7", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Rumble"}},
                            {"sequenceNumber": "8", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "K'Sante"}},
                            {"sequenceNumber": "9", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Sejuani"}},
                            {"sequenceNumber": "10", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Xin Zhao"}},
                            {"sequenceNumber": "11", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Ahri"}},
                            {"sequenceNumber": "12", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Orianna"}},
                            {"sequenceNumber": "17", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Varus"}},
                            {"sequenceNumber": "18", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Kai'Sa"}},
                            {"sequenceNumber": "19", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Rell"}},
                            {"sequenceNumber": "20", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Alistar"}},
                        ],
                        "teams": [
                            {
                                "id": "c9",
                                "name": "Cloud9 Kia",
                                "side": "blue",
                                "won": True,
                                "netWorth": 62400,
                                "objectives": [{"type": "voidgrub"}, {"type": "herald"}, {"type": "tower"}, {"type": "baron"}],
                                "players": [
                                    {"nickname": "Thanatos", "character": {"name": "Rumble"}},
                                    {"nickname": "Blaber", "character": {"name": "Xin Zhao"}},
                                    {"nickname": "Loki", "character": {"name": "Ahri"}},
                                    {"nickname": "Zven", "character": {"name": "Kai'Sa"}},
                                    {"nickname": "Vulcan", "character": {"name": "Rell"}},
                                ],
                            },
                            {
                                "id": "fly",
                                "name": "FlyQuest",
                                "side": "red",
                                "won": False,
                                "netWorth": 55200,
                                "objectives": [{"type": "dragon"}],
                                "players": [
                                    {"nickname": "Bwipo", "character": {"name": "K'Sante"}},
                                    {"nickname": "Inspired", "character": {"name": "Sejuani"}},
                                    {"nickname": "Quad", "character": {"name": "Orianna"}},
                                    {"nickname": "Massu", "character": {"name": "Varus"}},
                                    {"nickname": "Busio", "character": {"name": "Alistar"}},
                                ],
                            },
                        ],
                    },
                    {
                        "sequenceNumber": 2,
                        "finished": True,
                        "draftActions": [
                            {"sequenceNumber": "1", "type": "ban", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Aurora"}},
                            {"sequenceNumber": "2", "type": "ban", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Skarner"}},
                            {"sequenceNumber": "3", "type": "ban", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Vi"}},
                            {"sequenceNumber": "4", "type": "ban", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Kalista"}},
                            {"sequenceNumber": "7", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Renekton"}},
                            {"sequenceNumber": "8", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Ambessa"}},
                            {"sequenceNumber": "9", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Maokai"}},
                            {"sequenceNumber": "10", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Viego"}},
                            {"sequenceNumber": "11", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Azir"}},
                            {"sequenceNumber": "12", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Sylas"}},
                            {"sequenceNumber": "17", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Ezreal"}},
                            {"sequenceNumber": "18", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Ashe"}},
                            {"sequenceNumber": "19", "type": "pick", "drafter": {"id": "fly", "type": "team"}, "character": {"name": "Braum"}},
                            {"sequenceNumber": "20", "type": "pick", "drafter": {"id": "c9", "type": "team"}, "character": {"name": "Rakan"}},
                        ],
                        "teams": [
                            {
                                "id": "fly",
                                "name": "FlyQuest",
                                "side": "blue",
                                "won": True,
                                "netWorth": 64900,
                                "objectives": [{"type": "dragon"}, {"type": "tower"}, {"type": "baron"}],
                                "players": [
                                    {"nickname": "Bwipo", "character": {"name": "Renekton"}},
                                    {"nickname": "Inspired", "character": {"name": "Viego"}},
                                    {"nickname": "Quad", "character": {"name": "Azir"}},
                                    {"nickname": "Massu", "character": {"name": "Ashe"}},
                                    {"nickname": "Busio", "character": {"name": "Braum"}},
                                ],
                            },
                            {
                                "id": "c9",
                                "name": "Cloud9 Kia",
                                "side": "red",
                                "won": False,
                                "netWorth": 59100,
                                "objectives": [{"type": "voidgrub"}, {"type": "herald"}],
                                "players": [
                                    {"nickname": "Thanatos", "character": {"name": "Ambessa"}},
                                    {"nickname": "Blaber", "character": {"name": "Maokai"}},
                                    {"nickname": "Loki", "character": {"name": "Sylas"}},
                                    {"nickname": "Zven", "character": {"name": "Ezreal"}},
                                    {"nickname": "Vulcan", "character": {"name": "Rakan"}},
                                ],
                            },
                        ],
                    },
                ],
            }
        }
    },
    indent=2,
)


class DraftAppStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.state = SeriesState()

    def bootstrap_payload(self) -> Dict:
        with self._lock:
            teams = dict(TEAM_PROFILES)
            teams.update(self.state.custom_teams)
            return {
                "champions": [c.to_dict() for c in CHAMPIONS],
                "teams": teams,
                "draft_sequence": [
                    {"step": idx, "side": s, "action": a, "phase": p, "slot": sl}
                    for idx, (s, a, p, sl) in enumerate(DRAFT_SEQUENCE)
                ],
                "sample_oe_csv": SAMPLE_ORACLES_ELIXIR_CSV.strip(),
                "sample_csv": SAMPLE_SCRIM_CSV.strip(),
                "sample_grid_json": SAMPLE_GRID_SERIES_JSON,
                "state": self.state.to_dict(),
            }

    def snapshot(self) -> Dict:
        with self._lock:
            return self.state.to_dict()

    def act(self, champion_id: str) -> Dict:
        with self._lock:
            return self.state.apply_action(champion_id)

    def auto_step(self) -> Dict:
        with self._lock:
            recs = recommend_actions(self.state, top_k=1)
            if not recs:
                return self.state.to_dict()
            return self.state.apply_action(recs[0]["champion_id"])

    def auto_complete_game(self) -> Dict:
        with self._lock:
            while not self.state.is_game_draft_complete:
                recs = recommend_actions(self.state, top_k=1)
                if not recs:
                    break
                self.state.apply_action(recs[0]["champion_id"])
            return self.state.to_dict()

    def undo(self) -> Dict:
        with self._lock:
            return self.state.undo_action()

    def swap_sides(self) -> Dict:
        with self._lock:
            return self.state.swap_sides()

    def lock_game(self, winner: str) -> Dict:
        with self._lock:
            return self.state.lock_game_and_advance(winner=winner)

    def save_branch(self, name: str, note: str = "") -> Dict:
        with self._lock:
            return self.state.save_branch(name=name, note=note)

    def load_branch(self, branch_id: str) -> Dict:
        with self._lock:
            return self.state.load_branch(branch_id=branch_id)

    def configure(self, mode: str | None = None, blue_team_id: str | None = None, red_team_id: str | None = None) -> Dict:
        with self._lock:
            if mode in ("hard_fearless", "soft_fearless", "standard"):
                self.state.mode = mode
            all_teams = set(TEAM_PROFILES.keys()) | set(self.state.custom_teams.keys())
            if blue_team_id and blue_team_id in all_teams:
                self.state.blue_team_id = blue_team_id
            if red_team_id and red_team_id in all_teams:
                self.state.red_team_id = red_team_id
            return self.state.to_dict()

    def reset(self) -> Dict:
        with self._lock:
            self.state = SeriesState(
                mode=self.state.mode,
                blue_team_id=self.state.blue_team_id,
                red_team_id=self.state.red_team_id,
                custom_teams=dict(self.state.custom_teams),
                branches=dict(self.state.branches),
            )
            return self.state.to_dict()

    def import_csv(self, team_name: str, csv_text: str, assign_side: str = "BLUE") -> Dict:
        with self._lock:
            slug = "custom_" + "".join(ch for ch in team_name.lower() if ch.isalnum())[:20]
            if slug == "custom_":
                slug = f"custom_{len(self.state.custom_teams) + 1}"
            profile = import_scrim_csv(slug, team_name.strip() or "Cloud9 Kia", csv_text)
            actual_id = profile["id"]
            self.state.custom_teams[actual_id] = profile
            if assign_side == "BLUE":
                self.state.blue_team_id = actual_id
            elif assign_side == "RED":
                self.state.red_team_id = actual_id
            teams = dict(TEAM_PROFILES)
            teams.update(self.state.custom_teams)
            return {"profile": profile, "teams": teams, "state": self.state.to_dict()}

    def import_grid(self, json_text: str, team_name: str = "Cloud9 Kia", hydrate_vault: bool = True) -> Dict:
        with self._lock:
            parsed = import_grid_series_json(json_text, target_team=team_name)
            p_prof = parsed["primary_profile"]
            o_prof = parsed["opponent_profile"]
            self.state.custom_teams[p_prof["id"]] = p_prof
            self.state.custom_teams[o_prof["id"]] = o_prof
            self.state.blue_team_id = p_prof["id"]
            self.state.red_team_id = o_prof["id"]
            if hydrate_vault and parsed["completed_games"]:
                self.state.completed_games = [GameRecord(**g) for g in parsed["completed_games"]]
                self.state.current_game = min(5, len(self.state.completed_games) + 1)
                self.state.blue_bans.clear()
                self.state.red_bans.clear()
                self.state.blue_picks.clear()
                self.state.red_picks.clear()
            teams = dict(TEAM_PROFILES)
            teams.update(self.state.custom_teams)
            return {"grid": parsed, "teams": teams, "state": self.state.to_dict()}

    def restore_snapshot(self, payload: Dict) -> Dict:
        """Restore a compact shareable Bo5 draft link payload."""
        with self._lock:
            mode = payload.get("mode", self.state.mode)
            if mode in ("hard_fearless", "soft_fearless", "standard"):
                self.state.mode = mode
            all_teams = set(TEAM_PROFILES.keys()) | set(self.state.custom_teams.keys())
            if payload.get("blue_team_id") in all_teams:
                self.state.blue_team_id = payload["blue_team_id"]
            if payload.get("red_team_id") in all_teams:
                self.state.red_team_id = payload["red_team_id"]
            self.state.current_game = max(1, min(5, int(payload.get("current_game", 1))))
            self.state.blue_bans = [c for c in (payload.get("blue_bans") or []) if c in {ch.id for ch in CHAMPIONS}][:5]
            self.state.red_bans = [c for c in (payload.get("red_bans") or []) if c in {ch.id for ch in CHAMPIONS}][:5]
            self.state.blue_picks = [c for c in (payload.get("blue_picks") or []) if c in {ch.id for ch in CHAMPIONS}][:5]
            self.state.red_picks = [c for c in (payload.get("red_picks") or []) if c in {ch.id for ch in CHAMPIONS}][:5]
            self.state.completed_games = [
                GameRecord(
                    game_number=int(g.get("game_number", idx + 1)),
                    blue_bans=list(g.get("blue_bans") or []),
                    red_bans=list(g.get("red_bans") or []),
                    blue_picks=list(g.get("blue_picks") or []),
                    red_picks=list(g.get("red_picks") or []),
                    winner=g.get("winner"),
                )
                for idx, g in enumerate(payload.get("completed_games") or [])
            ]
            return self.state.to_dict()

    def export_brief(self) -> str:
        with self._lock:
            return generate_coach_brief_markdown(self.state)


def make_handler(store: DraftAppStore):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def _send_json(self, payload: Dict, status: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _send_text(self, text: str, content_type: str = "text/markdown; charset=utf-8") -> None:
            raw = text.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_body_json(self) -> Dict:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(min(length, 5_000_000))
            return json.loads(raw.decode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/api/bootstrap":
                self._send_json(store.bootstrap_payload())
                return
            if path == "/api/state":
                self._send_json(store.snapshot())
                return
            if path == "/api/export/brief":
                self._send_text(store.export_brief())
                return

            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            target = (STATIC_DIR / rel).resolve()
            if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "Not found")
                return
            ctype, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            try:
                body = self._read_body_json()
                if path == "/api/action":
                    self._send_json(store.act(body.get("champion_id", "")))
                elif path == "/api/auto_step":
                    self._send_json(store.auto_step())
                elif path == "/api/auto_complete":
                    self._send_json(store.auto_complete_game())
                elif path == "/api/undo":
                    self._send_json(store.undo())
                elif path == "/api/swap_sides":
                    self._send_json(store.swap_sides())
                elif path == "/api/lock_game":
                    self._send_json(store.lock_game(body.get("winner", "BLUE")))
                elif path == "/api/branch/save":
                    self._send_json(store.save_branch(body.get("name", ""), body.get("note", "")))
                elif path == "/api/branch/load":
                    self._send_json(store.load_branch(body.get("branch_id", "")))
                elif path == "/api/config":
                    self._send_json(
                        store.configure(
                            mode=body.get("mode"),
                            blue_team_id=body.get("blue_team_id"),
                            red_team_id=body.get("red_team_id"),
                        )
                    )
                elif path == "/api/reset":
                    self._send_json(store.reset())
                elif path == "/api/import_csv":
                    self._send_json(
                        store.import_csv(
                            team_name=body.get("team_name", "Cloud9 Kia"),
                            csv_text=body.get("csv_text", ""),
                            assign_side=body.get("assign_side", "BLUE"),
                        )
                    )
                elif path == "/api/import_grid":
                    self._send_json(
                        store.import_grid(
                            json_text=body.get("json_text", ""),
                            team_name=body.get("team_name", "Cloud9 Kia"),
                            hydrate_vault=bool(body.get("hydrate_vault", True)),
                        )
                    )
                elif path == "/api/restore_snapshot":
                    self._send_json(store.restore_snapshot(body))
                else:
                    self._send_json({"error": "Unknown endpoint"}, status=404)
            except (ValueError, json.JSONDecodeError) as exc:
                self._send_json({"error": str(exc)}, status=400)

    return Handler


def run_server(host: str = "127.0.0.1", port: int = 8787, open_browser: bool = False) -> None:
    store = DraftAppStore()
    server = ThreadingHTTPServer((host, port), make_handler(store))
    url = f"http://{host}:{port}"
    print(f"FearlessDraft Studio v2 running at {url} (Ctrl+C to stop)", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="FearlessDraft Studio v2 — Pro LoL Bo5 Fearless Desk")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, open_browser=args.open)


if __name__ == "__main__":
    main()
