"""Unit and HTTP end-to-end tests for Fearless Desk."""

import json
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from fearless_draft.data import (
    CHAMPION_BY_ID,
    CHAMPIONS,
    COUNTER_EDGES,
    DATASET_META,
    SYNERGY_EDGES,
    TEAM_PROFILES,
)
from fearless_draft.engine import (
    SeriesState,
    compute_active_edges,
    compute_comp_metrics,
    compute_pinch_alerts,
    compute_wp_timeline,
    fetch_live_grid_series,
    import_grid_series_json,
    import_scrim_csv,
    recommend_actions,
    solve_role_assignment,
    wilson_lower_bound,
)
from fearless_draft.server import (
    SAMPLE_GRID_SERIES_JSON,
    SAMPLE_ORACLES_ELIXIR_CSV,
    SAMPLE_SCRIM_CSV,
    DraftAppStore,
    make_handler,
)


class TestFearlessDeskEngine(unittest.TestCase):
    def test_empirical_2026_dataset_integrity(self) -> None:
        self.assertEqual(DATASET_META.get("season"), 2026)
        self.assertGreaterEqual(DATASET_META.get("total_matches", 0), 10000)
        self.assertEqual(len(CHAMPIONS), 160)
        self.assertEqual(len(TEAM_PROFILES), 24)
        for tid in ("cloud9", "flyquest", "team_liquid", "t1", "geng", "g2", "blg"):
            self.assertIn(tid, TEAM_PROFILES)
        self.assertGreaterEqual(len(COUNTER_EDGES), 200)
        self.assertGreaterEqual(len(SYNERGY_EDGES), 150)
        for ch in CHAMPIONS:
            self.assertAlmostEqual(ch.ad + ch.ap + ch.true_dmg, 1.0, places=2)
            self.assertTrue(2 <= len(ch.code) <= 3)

    def test_wilson_confidence_filters_small_sample_flukes(self) -> None:
        fluke_1_0 = wilson_lower_bound(1, 1)
        staple_12_3 = wilson_lower_bound(12, 15)
        self.assertGreater(staple_12_3, fluke_1_0)

    def test_bipartite_role_solver_handles_multi_role_flex(self) -> None:
        picks = ["ambessa", "poppy", "aurora", "varus", "anivia"]
        assign, score = solve_role_assignment(picks, TEAM_PROFILES["cloud9"])
        self.assertEqual(len(assign), 5)
        self.assertEqual(set(assign.values()), set(picks))
        for role, cid in assign.items():
            self.assertIn(role, CHAMPION_BY_ID[cid].roles)
        self.assertGreater(score, 4.0)

    def test_hard_fearless_locks_10_champions_and_saves_branches(self) -> None:
        state = SeriesState(mode="hard_fearless", blue_team_id="cloud9", red_team_id="flyquest")
        state.apply_action("orianna")
        state.save_branch("If C9 Bans Orianna", "Branch A")
        state.apply_action("varus")
        self.assertEqual(state.step_index, 2)

        bid = next(iter(state.branches.keys()))
        state.load_branch(bid)
        self.assertEqual(state.step_index, 1)

        while not state.is_game_draft_complete:
            recs = recommend_actions(state, top_k=3)
            state.apply_action(recs[0]["champion_id"])
        game1_picks = set(state.blue_picks + state.red_picks)
        self.assertEqual(len(game1_picks), 10)

        state.lock_game_and_advance(winner="BLUE")
        self.assertEqual(state.current_game, 2)
        sample_locked = next(iter(game1_picks))
        with self.assertRaises(ValueError):
            state.apply_action(sample_locked)

    def test_full_bo5_simulation_locks_40_champions_by_game_5(self) -> None:
        state = SeriesState(mode="hard_fearless")
        for g in range(1, 5):
            while not state.is_game_draft_complete:
                recs = recommend_actions(state, top_k=1)
                state.apply_action(recs[0]["champion_id"])
            state.lock_game_and_advance(winner="BLUE" if g % 2 else "RED")
        self.assertEqual(state.current_game, 5)
        self.assertEqual(len(state.fearless_locked_for_side("BLUE")), 40)
        pinch = compute_pinch_alerts(state)
        self.assertEqual(len(pinch["BLUE"]), 5)
        self.assertTrue(all("pool" in r for r in pinch["RED"]))

    def test_oracles_elixir_multi_row_csv_ingestion(self) -> None:
        prof = import_scrim_csv("custom_oe", "Cloud9", SAMPLE_ORACLES_ELIXIR_CSV)
        self.assertEqual(prof["source_format"], "oracles_elixir")
        self.assertEqual(prof["stats"]["games_sampled"], 3)
        self.assertEqual(prof["roster"]["JGL"], "Blaber")
        self.assertEqual(prof["roster"]["MID"], "APA")
        self.assertIn("leesin", prof["comfort"]["JGL"])
        self.assertIn("orianna", prof["priority_bans"])
        self.assertGreater(prof["stats"]["gd15_avg"], 1000)

    def test_coach_scrim_csv_and_ad_skew_warning(self) -> None:
        prof = import_scrim_csv("custom_c9", "C9 Scrim Block", SAMPLE_SCRIM_CSV)
        self.assertEqual(prof["source_format"], "coach_scrim_csv")
        self.assertEqual(prof["stats"]["games_sampled"], 6)
        metrics = compute_comp_metrics(["renekton", "vi", "corki", "kalista"], TEAM_PROFILES["cloud9"])
        self.assertTrue(any("AD skew" in w for w in metrics["warnings"]))

    def test_real_2026_c9_vs_fly_grid_series_hydration(self) -> None:
        parsed = import_grid_series_json(SAMPLE_GRID_SERIES_JSON, target_team="Cloud9")
        self.assertEqual(parsed["series_id"], "lcs-2026-05-23-bo5-c9-vs-fly")
        self.assertEqual(parsed["primary_profile"]["source_format"], "grid_series_state_json")
        self.assertEqual(len(parsed["completed_games"]), 2)
        self.assertEqual(parsed["locked_champion_count"], 20)
        self.assertEqual(parsed["primary_profile"]["roster"]["MID"], "APA")
        self.assertEqual(parsed["primary_profile"]["roster"]["BOT"], "Zven")
        self.assertEqual(parsed["opponent_profile"]["roster"]["MID"], "Quad")

    def test_live_grid_graphql_client_validation_and_mock_transport(self) -> None:
        with self.assertRaises(ValueError):
            fetch_live_grid_series(series_id="bad id with spaces!", api_key="test-key")
        with self.assertRaises(ValueError):
            fetch_live_grid_series(series_id="2629390", api_key="")

        captured = {}

        class MockGridHandler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):  # noqa: A002
                return

            def do_POST(self):  # noqa: N802
                captured["api_key"] = self.headers.get("x-api-key")
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
                captured["series_id"] = body["variables"]["seriesId"]
                raw = SAMPLE_GRID_SERIES_JSON.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        srv = ThreadingHTTPServer(("127.0.0.1", 0), MockGridHandler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            raw_json = fetch_live_grid_series(
                series_id="2629390",
                api_key="grid-secret-demo",
                endpoint=f"http://127.0.0.1:{port}/graphql",
            )
            self.assertEqual(captured["api_key"], "grid-secret-demo")
            self.assertEqual(captured["series_id"], "2629390")
            parsed = import_grid_series_json(raw_json, target_team="Cloud9")
            self.assertEqual(parsed["locked_champion_count"], 20)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_http_api_end_to_end(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(DraftAppStore()))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            health = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health").read())
            self.assertEqual(health["status"], "ok")

            boot = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/bootstrap").read())
            self.assertEqual(len(boot["champions"]), 160)
            self.assertEqual(len(boot["teams"]), 24)
            self.assertEqual(boot["dataset_meta"]["total_matches"], 10002)

            imp_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/import_csv",
                data=json.dumps(
                    {"team_name": "Cloud9", "csv_text": SAMPLE_ORACLES_ELIXIR_CSV, "assign_side": "BLUE"}
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            imp = json.loads(urllib.request.urlopen(imp_req).read())
            self.assertEqual(imp["profile"]["source_format"], "oracles_elixir")

            ac_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/auto_complete",
                data=b"{}",
                headers={"Content-Type": "application/json"},
            )
            st = json.loads(urllib.request.urlopen(ac_req).read())
            self.assertEqual(st["step_index"], 20)

            brief = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/export/brief").read().decode("utf-8")
            self.assertIn("FEARLESS DESK", brief)
            self.assertIn("10,002", brief)

            g_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/import_grid",
                data=json.dumps(
                    {"team_name": "Cloud9", "json_text": SAMPLE_GRID_SERIES_JSON, "hydrate_vault": True}
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            gres = json.loads(urllib.request.urlopen(g_req).read())
            self.assertEqual(gres["state"]["current_game"], 3)
            self.assertEqual(len(gres["state"]["fearless_locked"]["BLUE"]), 20)
        finally:
            server.shutdown()
            server.server_close()

    def test_wp_timeline_and_empirical_counter_synergy_edges(self) -> None:
        state = SeriesState()
        for _ in range(12):
            recs = recommend_actions(state, top_k=1)
            state.apply_action(recs[0]["champion_id"])
        tl = compute_wp_timeline(state)
        self.assertEqual(len(tl["points"]), 13)
        self.assertIsNotNone(tl["biggest_swing"])
        b1_pt = next(p for p in tl["points"] if p["slot"] == "B1")
        self.assertLess(abs(b1_pt["delta_wp"]), 0.12)

        # Verify empirical 2026 counter (Lee Sin > Wukong, n=105) & synergy (Nocturne + Orianna, n=181)
        edges = compute_active_edges(["leesin", "nocturne", "orianna"], ["wukong", "jhin", "nautilus"])
        self.assertTrue(any(c["winner"] == "Lee Sin" and c["games"] >= 100 for c in edges["counters"]))
        self.assertTrue(any(s["games"] >= 100 for s in edges["synergies"]))
        self.assertTrue(all("hold_risk" in r for r in recommend_actions(state, top_k=5)))

    def test_side_selection_advisor_and_phase2_enemy_ban_predictor(self) -> None:
        state = SeriesState(mode="hard_fearless")
        snap1 = state.to_dict()
        self.assertIn("side_advisor", snap1["analysis"])
        self.assertIn(snap1["analysis"]["side_advisor"]["recommended_side"], ("BLUE", "RED"))
        self.assertGreaterEqual(len(snap1["analysis"]["phase2_threats"]), 1)

        store = DraftAppStore()
        gres = store.import_grid(SAMPLE_GRID_SERIES_JSON, team_name="Cloud9", hydrate_vault=True)
        sa = gres["state"]["analysis"]["side_advisor"]
        self.assertEqual(sa["locked_total"], 20)
        self.assertGreaterEqual(sa["confidence_pct"], 55)

        restored = store.restore_snapshot(
            {
                "mode": "hard_fearless",
                "current_game": 3,
                "blue_bans": ["orianna"],
                "red_bans": ["varus"],
                "blue_picks": [],
                "red_picks": [],
                "completed_games": gres["state"]["completed_games"],
            }
        )
        self.assertEqual(restored["current_game"], 3)
        self.assertEqual(restored["step_index"], 2)


if __name__ == "__main__":
    unittest.main()
