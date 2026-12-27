"""HTTP & JSON API server for Fearless Desk."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict
from urllib.parse import urlparse

from .data import CHAMPIONS, DATASET_META, REAL_BO5_GRID_SAMPLE, TEAM_PROFILES
from .engine import (
    DRAFT_SEQUENCE,
    GameRecord,
    SeriesState,
    fetch_live_grid_series,
    generate_coach_brief_markdown,
    import_grid_series_json,
    import_scrim_csv,
    recommend_actions,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"

SAMPLE_ORACLES_ELIXIR_CSV = """gameid,participantid,side,position,playername,teamname,champion,ban1,ban2,ban3,ban4,ban5,result,gamelength,firstdragon,firstherald,firsttower,void_grubs,opp_void_grubs,golddiffat15
LCS2026_PO_G1,1,Red,top,Thanatos,Cloud9,Sion,,,,,,1,1820,1,0,1,4,2,920
LCS2026_PO_G1,2,Red,jng,Blaber,Cloud9,Lee Sin,,,,,,1,1820,1,0,1,4,2,680
LCS2026_PO_G1,3,Red,mid,APA,Cloud9,Cassiopeia,,,,,,1,1820,1,0,1,4,2,510
LCS2026_PO_G1,4,Red,bot,Zven,Cloud9,Corki,,,,,,1,1820,1,0,1,4,2,490
LCS2026_PO_G1,5,Red,sup,Vulcan,Cloud9,Nami,,,,,,1,1820,1,0,1,4,2,150
LCS2026_PO_G1,200,Red,team,,Cloud9,,Varus,Ambessa,Karma,Shen,Nocturne,1,1820,1,0,1,4,2,2750
LCS2026_PO_G2,1,Blue,top,Thanatos,Cloud9,Yorick,,,,,,1,1960,0,1,1,5,1,440
LCS2026_PO_G2,2,Blue,jng,Blaber,Cloud9,Naafiri,,,,,,1,1960,0,1,1,5,1,720
LCS2026_PO_G2,3,Blue,mid,APA,Cloud9,Annie,,,,,,1,1960,0,1,1,5,1,390
LCS2026_PO_G2,4,Blue,bot,Zven,Cloud9,Ashe,,,,,,1,1960,0,1,1,5,1,210
LCS2026_PO_G2,5,Blue,sup,Vulcan,Cloud9,Seraphine,,,,,,1,1960,0,1,1,5,1,80
LCS2026_PO_G2,100,Blue,team,,Cloud9,,Orianna,Karma,Ambessa,Twisted Fate,Hwei,1,1960,0,1,1,5,1,1840
LCS2026_PO_G3,1,Blue,top,Thanatos,Cloud9,Gnar,,,,,,0,2190,1,0,0,2,4,-420
LCS2026_PO_G3,2,Blue,jng,Blaber,Cloud9,Jarvan IV,,,,,,0,2190,1,0,0,2,4,-310
LCS2026_PO_G3,3,Blue,mid,APA,Cloud9,Orianna,,,,,,0,2190,1,0,0,2,4,150
LCS2026_PO_G3,4,Blue,bot,Zven,Cloud9,Ezreal,,,,,,0,2190,1,0,0,2,4,-260
LCS2026_PO_G3,5,Blue,sup,Vulcan,Cloud9,Bard,,,,,,0,2190,1,0,0,2,4,-90
LCS2026_PO_G3,100,Blue,team,,Cloud9,,Orianna,Varus,Vi,Nautilus,Akali,0,2190,1,0,0,2,4,-930
"""

SAMPLE_SCRIM_CSV = """side,result,first_grubs,first_dragon,herald,first_tower,duration_min,gd15,top,jgl,mid,bot,sup,bans
BLUE,W,1,1,1,1,28.5,2400,rumble,jarvaniv,orianna,ezreal,bard,varus|ambessa|karma
RED,W,1,0,1,1,30.2,1450,ksante,xinzhao,ryze,corki,nautilus,orianna|nocturne|vi
BLUE,L,0,1,0,0,35.8,-1100,gnar,sejuani,taliyah,varus,alistar,cassiopeia|aurora|karma
RED,W,1,1,1,1,29.4,1900,ambessa,vi,cassiopeia,yunara,seraphine,rumble|orianna|pantheon
BLUE,W,1,0,1,1,31.0,1650,renekton,wukong,sylas,kalista,rakan,varus|ambessa|bard
RED,L,0,0,0,1,33.7,-650,sion,pantheon,azir,ashe,lulu,vi|rumble|orianna
"""

SAMPLE_GRID_SERIES_JSON = json.dumps(REAL_BO5_GRID_SAMPLE, indent=2)


class DraftAppStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.state = SeriesState()

    def bootstrap_payload(self) -> Dict:
        with self._lock:
            teams = dict(TEAM_PROFILES)
            teams.update(self.state.custom_teams)
            return {
                "dataset_meta": DATASET_META,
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

    def configure(
        self,
        mode: str | None = None,
        blue_team_id: str | None = None,
        red_team_id: str | None = None,
    ) -> Dict:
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
            profile = import_scrim_csv(slug, team_name.strip() or "Cloud9", csv_text)
            actual_id = profile["id"]
            self.state.custom_teams[actual_id] = profile
            if assign_side == "BLUE":
                self.state.blue_team_id = actual_id
            elif assign_side == "RED":
                self.state.red_team_id = actual_id
            teams = dict(TEAM_PROFILES)
            teams.update(self.state.custom_teams)
            return {"profile": profile, "teams": teams, "state": self.state.to_dict()}

    def import_grid(self, json_text: str, team_name: str = "Cloud9", hydrate_vault: bool = True) -> Dict:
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

    def fetch_and_import_grid_live(
        self,
        series_id: str,
        api_key: str,
        team_name: str = "Cloud9",
        hydrate_vault: bool = True,
    ) -> Dict:
        raw_json = fetch_live_grid_series(series_id=series_id, api_key=api_key)
        res = self.import_grid(raw_json, team_name=team_name, hydrate_vault=hydrate_vault)
        res["raw_json"] = raw_json
        return res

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
            valid_ids = {ch.id for ch in CHAMPIONS}
            self.state.blue_bans = [c for c in (payload.get("blue_bans") or []) if c in valid_ids][:5]
            self.state.red_bans = [c for c in (payload.get("red_bans") or []) if c in valid_ids][:5]
            self.state.blue_picks = [c for c in (payload.get("blue_picks") or []) if c in valid_ids][:5]
            self.state.red_picks = [c for c in (payload.get("red_picks") or []) if c in valid_ids][:5]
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
            if path == "/api/health":
                self._send_json({"status": "ok", "dataset_meta": DATASET_META})
                return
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
                            team_name=body.get("team_name", "Cloud9"),
                            csv_text=body.get("csv_text", ""),
                            assign_side=body.get("assign_side", "BLUE"),
                        )
                    )
                elif path == "/api/import_grid":
                    self._send_json(
                        store.import_grid(
                            json_text=body.get("json_text", ""),
                            team_name=body.get("team_name", "Cloud9"),
                            hydrate_vault=bool(body.get("hydrate_vault", True)),
                        )
                    )
                elif path == "/api/grid_live":
                    self._send_json(
                        store.fetch_and_import_grid_live(
                            series_id=body.get("series_id", ""),
                            api_key=body.get("api_key", "") or os.environ.get("GRID_API_KEY", ""),
                            team_name=body.get("team_name", "Cloud9"),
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
    print(f"Fearless Desk running at {url} (Ctrl+C to stop)", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    default_host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    default_port = int(os.environ.get("PORT", "8787"))
    parser = argparse.ArgumentParser(description="Fearless Desk — Pro LoL Bo5 Draft & Macro Scouting Engine")
    parser.add_argument("--host", default=default_host)
    parser.add_argument("--port", type=int, default=default_port)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, open_browser=args.open)


if __name__ == "__main__":
    main()
