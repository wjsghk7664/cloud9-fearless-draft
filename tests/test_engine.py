"""Deterministic unit & HTTP E2E tests for FearlessDraft Studio v2 (Fearless Desk)."""

import json
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

from fearless_draft.data import CHAMPION_BY_ID, CHAMPIONS, TEAM_PROFILES
from fearless_draft.engine import (
    DRAFT_SEQUENCE,
    SeriesState,
    compute_active_edges,
    compute_comp_metrics,
    compute_pinch_alerts,
    compute_wp_timeline,
    generate_coach_brief_markdown,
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


class TestFearlessDraftEngineV2(unittest.TestCase):
    def test_champion_roster_and_damage_weights(self) -> None:
        self.assertEqual(len(CHAMPIONS), 61)
        for ch in CHAMPIONS:
            self.assertAlmostEqual(ch.ad + ch.ap + ch.true_dmg, 1.0, places=2)
            self.assertTrue(len(ch.code) in (2, 3))

    def test_wilson_confidence_filters_small_sample_flukes(self) -> None:
        fluke_1_0 = wilson_lower_bound(1, 1)
        staple_12_3 = wilson_lower_bound(12, 15)
        self.assertGreater(staple_12_3, fluke_1_0)

    def test_bipartite_role_solver_handles_triple_flex(self) -> None:
        picks = ["rumble", "poppy", "aurora", "varus", "maokai"]
        assign, score = solve_role_assignment(picks, TEAM_PROFILES["cloud9"])
        self.assertEqual(len(assign), 5)
        self.assertEqual(set(assign.values()), set(picks))
        for role, cid in assign.items():
            self.assertIn(role, CHAMPION_BY_ID[cid].roles)
        self.assertGreater(score, 4.0)

    def test_hard_fearless_locks_10_champions_and_saves_branches(self) -> None:
        state = SeriesState(mode="hard_fearless", blue_team_id="cloud9", red_team_id="lta_rival")
        state.apply_action("skarner")
        state.save_branch("If C9 Bans Skarner", "Branch A")
        state.apply_action("aurora")
        self.assertEqual(state.step_index, 2)

        # Restore branch A -> step index returns cleanly to 1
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
        prof = import_scrim_csv("custom_oe", "Cloud9 Kia", SAMPLE_ORACLES_ELIXIR_CSV)
        self.assertEqual(prof["source_format"], "oracles_elixir")
        self.assertEqual(prof["stats"]["games_sampled"], 3)
        self.assertEqual(prof["roster"]["JGL"], "Blaber")
        self.assertEqual(prof["roster"]["TOP"], "Thanatos")
        self.assertIn("vi", prof["comfort"]["JGL"])
        self.assertIn("skarner", prof["priority_bans"])
        self.assertGreater(prof["stats"]["gd15_avg"], 1000)

    def test_coach_scrim_csv_and_ad_skew_warning(self) -> None:
        prof = import_scrim_csv("custom_c9", "C9 Scrim Block", SAMPLE_SCRIM_CSV)
        self.assertEqual(prof["source_format"], "coach_scrim_csv")
        self.assertEqual(prof["stats"]["games_sampled"], 6)
        metrics = compute_comp_metrics(["renekton", "vi", "corki", "kalista"], TEAM_PROFILES["cloud9"])
        self.assertTrue(any("AD skew" in w for w in metrics["warnings"]))

    def test_http_api_v2_end_to_end(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(DraftAppStore()))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            boot = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/bootstrap").read())
            self.assertEqual(len(boot["champions"]), 61)
            self.assertIn("sample_oe_csv", boot)

            # Import Oracle's Elixir CSV via HTTP
            imp_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/import_csv",
                data=json.dumps({"team_name": "Cloud9 Kia", "csv_text": SAMPLE_ORACLES_ELIXIR_CSV, "assign_side": "BLUE"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            imp = json.loads(urllib.request.urlopen(imp_req).read())
            self.assertEqual(imp["profile"]["source_format"], "oracles_elixir")

            # Auto-complete Game 1 and save branch
            ac_req = urllib.request.Request(f"http://127.0.0.1:{port}/api/auto_complete", data=b"{}", headers={"Content-Type": "application/json"})
            st = json.loads(urllib.request.urlopen(ac_req).read())
            self.assertEqual(st["step_index"], 20)
            self.assertIn("stage_callout", st["analysis"])

            brief = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/export/brief").read().decode("utf-8")
            self.assertIn("FEARLESS DESK", brief)
            html = urllib.request.urlopen(f"http://127.0.0.1:{port}/").read().decode("utf-8")
            self.assertIn("FEARLESS DESK", html)

            # Import GRID Series State JSON via HTTP & verify Game 3 Vault Hydration (20 locks)
            g_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/import_grid",
                data=json.dumps({"team_name": "Cloud9 Kia", "json_text": SAMPLE_GRID_SERIES_JSON, "hydrate_vault": True}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            gres = json.loads(urllib.request.urlopen(g_req).read())
            self.assertEqual(gres["state"]["current_game"], 3)
            self.assertEqual(len(gres["state"]["fearless_locked"]["BLUE"]), 20)
        finally:
            server.shutdown()
            server.server_close()

    def test_grid_series_json_ingests_and_hydrates_bo5_vault(self) -> None:
        parsed = import_grid_series_json(SAMPLE_GRID_SERIES_JSON, target_team="Cloud9 Kia")
        self.assertEqual(parsed["primary_profile"]["source_format"], "grid_series_state_json")
        self.assertEqual(len(parsed["completed_games"]), 2)
        self.assertEqual(parsed["locked_champion_count"], 20)
        self.assertEqual(parsed["primary_profile"]["roster"]["JGL"], "Blaber")
        self.assertIn("skarner", parsed["primary_profile"]["priority_bans"])

    def test_wp_timeline_and_active_counter_synergy_edges(self) -> None:
        state = SeriesState()
        for _ in range(12):
            recs = recommend_actions(state, top_k=1)
            state.apply_action(recs[0]["champion_id"])
        tl = compute_wp_timeline(state)
        self.assertEqual(len(tl["points"]), 13)
        self.assertIsNotNone(tl["biggest_swing"])
        # Single B1 pick must produce a calibrated pro swing (< 12%), never a pick-first +35% artifact
        b1_pt = next(p for p in tl["points"] if p["slot"] == "B1")
        self.assertLess(abs(b1_pt["delta_wp"]), 0.12)
        edges = compute_active_edges(["rumble", "vi", "ahri"], ["ksante", "sejuani", "orianna"])
        self.assertIn("counters", edges)
        self.assertIn("synergies", edges)
        self.assertTrue(all("hold_risk" in r for r in recommend_actions(state, top_k=5)))

    def test_side_selection_advisor_and_phase2_enemy_ban_predictor(self) -> None:
        state = SeriesState(mode="hard_fearless")
        snap1 = state.to_dict()
        self.assertIn("side_advisor", snap1["analysis"])
        self.assertIn(snap1["analysis"]["side_advisor"]["recommended_side"], ("BLUE", "RED"))
        self.assertGreaterEqual(len(snap1["analysis"]["phase2_threats"]), 1)

        # Hydrate 2 completed GRID games -> Game 3 deep series still computes coherent side advice & threats
        store = DraftAppStore()
        gres = store.import_grid(SAMPLE_GRID_SERIES_JSON, team_name="Cloud9 Kia", hydrate_vault=True)
        sa = gres["state"]["analysis"]["side_advisor"]
        self.assertEqual(sa["locked_total"], 20)
        self.assertGreaterEqual(sa["confidence_pct"], 55)

        # Verify shareable snapshot round-trip
        restored = store.restore_snapshot(
            {
                "mode": "hard_fearless",
                "current_game": 3,
                "blue_bans": ["skarner"],
                "red_bans": ["aurora"],
                "blue_picks": [],
                "red_picks": [],
                "completed_games": gres["state"]["completed_games"],
            }
        )
        self.assertEqual(restored["current_game"], 3)
        self.assertEqual(restored["step_index"], 2)


if __name__ == "__main__":
    unittest.main()
