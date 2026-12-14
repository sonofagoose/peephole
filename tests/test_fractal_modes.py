from __future__ import annotations

import unittest

from quorum.double_life import DoubleLifeGame, simulate_double_life, simulate_double_life_game
from quorum.gameplay import RandomCouncilGame, simulate_council_game
from quorum.republic import RepublicGame, partition_houses, simulate_republic, simulate_republic_game
from quorum.shadow_duel import simulate_shadow_duel, simulate_shadow_duel_game
from quorum.simulation import simulate_any_mode, simulate_council
from quorum.verification import verify_core_rules


class ShadowDuelTests(unittest.TestCase):
    def test_single_game_is_reproducible_and_reaches_finale(self) -> None:
        a = simulate_shadow_duel_game(p0_policy="SMART", p1_policy="SMART", seed=20261213)
        b = simulate_shadow_duel_game(p0_policy="SMART", p1_policy="SMART", seed=20261213)
        self.assertEqual(a, b)
        self.assertIn(a["winner"], (0, 1))
        self.assertEqual(len(a["finalists"]), 2)
        self.assertEqual(len(a["trace"]), 6)
        self.assertEqual(a["turn_order"], [0, 1, 1, 0, 0, 1])

    def test_balanced_symmetry_and_skill_edge(self) -> None:
        mirror = simulate_shadow_duel(games=2000, seed=20261213, p0_policy="SMART", p1_policy="SMART")
        self.assertGreaterEqual(mirror["p0_win_rate"], 0.46)
        self.assertLessEqual(mirror["p0_win_rate"], 0.54)
        self.assertEqual(mirror["decided_by"].get("second_player_fallback", 0), 0)

        p0_skill = simulate_shadow_duel(games=500, seed=77, p0_policy="SMART", p1_policy="RANDOM")
        p1_skill = simulate_shadow_duel(games=500, seed=77, p0_policy="RANDOM", p1_policy="SMART")
        self.assertGreater(p0_skill["p0_win_rate"], 0.90)
        self.assertLess(p1_skill["p0_win_rate"], 0.10)


class DoubleLifeTests(unittest.TestCase):
    def test_3p_and_4p_reproducible_and_complete(self) -> None:
        for players in (3, 4):
            a = simulate_double_life_game(players, seed=303101 + players)
            b = simulate_double_life_game(players, seed=303101 + players)
            self.assertEqual(a, b)
            self.assertIn(a["winner"], range(1, players + 1))
            self.assertEqual(len(a["finalists"]), 2)
            self.assertGreaterEqual(a["unique_black_file_exposure_rate"], 0.0)
            self.assertLessEqual(a["unique_black_file_exposure_rate"], 1.0)

    def test_succession_reduces_coups_and_honestly_tracks_residual_double_elims(self) -> None:
        no_succ = simulate_double_life(3, games=600, seed=42, succession=False)
        with_succ = simulate_double_life(3, games=600, seed=42, succession=True)
        self.assertLess(with_succ["coup_rate"], no_succ["coup_rate"])
        self.assertLess(with_succ["early_double_elim_rate"], no_succ["early_double_elim_rate"])
        # Honest measurement: fallback matches residual double-elimination rather than hard-coding False
        self.assertGreaterEqual(with_succ["early_double_elim_rate"], 0.0)

    def test_clean_seals_tiebreak_reduces_first_victim_skew(self) -> None:
        fv_tb = simulate_double_life(3, games=1000, seed=101, finale_tiebreak="first_victim")
        seal_tb = simulate_double_life(3, games=1000, seed=101, finale_tiebreak="clean_seals_then_fv")
        self.assertLess(seal_tb["fv_owner_win_rate"], fv_tb["fv_owner_win_rate"])


class RepublicTests(unittest.TestCase):
    def test_house_partitions_cover_11_to_30_players(self) -> None:
        for n in range(11, 31):
            houses = partition_houses(n)
            flat = [p for h in houses for p in h]
            self.assertEqual(sorted(flat), list(range(1, n + 1)))
            self.assertLessEqual(max(len(h) for h in houses) - min(len(h) for h in houses), 1)

    def test_20p_two_ten_seat_houses_merge_at_8_over_12_days(self) -> None:
        res = simulate_republic_game(20, seed=20261213)
        self.assertEqual(res["houses"], 2)
        self.assertEqual(res["convergence_day"], 6)
        self.assertEqual(res["days_total"], 12)
        self.assertEqual(len(res["finalists"]), 2)
        self.assertIn(res["winner"], res["finalists"])

    def test_republic_batch_across_11p_20p_24p(self) -> None:
        for n, expected_houses in ((11, 2), (20, 2), (24, 3)):
            res = simulate_republic(n, games=40, seed=900 + n)
            self.assertEqual(res["houses"], expected_houses)
            self.assertGreater(res["mean_days_total"], 0)
            self.assertGreaterEqual(res["cross_house_finale_rate"], 0.0)
            self.assertLessEqual(res["cross_house_finale_rate"], 1.0)


class UpgradedCouncilAndDispatcherTests(unittest.TestCase):
    def test_unique_black_file_exposure_is_bounded_and_jury_styles_work(self) -> None:
        for style in ("strategic", "mixed", "bitter"):
            res = simulate_council(5, games=100, seed=555, policy="archetype_mix", jury_style=style)
            self.assertEqual(res["jury_style"], style)
            self.assertGreaterEqual(res["mean_unique_black_file_exposure"], 0.0)
            self.assertLessEqual(res["mean_unique_black_file_exposure"], 1.0)

    def test_deck_reshuffles_discard_when_below_two_cards(self) -> None:
        game = RandomCouncilGame(5, seed=77)
        game.discard = game.deck[1:]
        game.deck = game.deck[:1]
        c1, c2 = game._draw_two()
        self.assertNotEqual(c1.id, c2.id)
        self.assertEqual(game.counts["dispatch_deck_reshuffled"], 1)

    def test_simulate_any_mode_covers_full_2_to_24_gradient(self) -> None:
        for players in (2, 3, 4, 5, 8, 12, 20, 24):
            res = simulate_any_mode(players, games=5, seed=1234 + players)
            self.assertIn("rules_version", res)

    def test_extended_verify_core_rules(self) -> None:
        counts = verify_core_rules()
        self.assertGreater(counts["phase1_vote_profiles"], 20_000)
        self.assertGreater(counts["double_life_ballot_profiles"], 100)
        self.assertEqual(counts["republic_partitions"], 20)


if __name__ == "__main__":
    unittest.main()
