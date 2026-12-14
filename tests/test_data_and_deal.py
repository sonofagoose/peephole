from __future__ import annotations

import unittest
import inspect
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

from quorum.data import DataError, load_ruleset, validate
from quorum.deal import make_deal
from quorum.render import player_handout, render_cards, render_player_handout
from quorum.gameplay import ActiveDecree, RandomCouncilGame, SIMULATED_DISPATCH_SLUGS, simulate_council_game
from quorum.simulation import simulate_council
from quorum.rules.ballot import resolve_phase1_ballot
from quorum.rules.cut import YIELD_ORDER
from quorum.rules.finale import score_finale
from quorum.rules.flip import should_flip


ROOT = Path(__file__).resolve().parents[1]


class RulesetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rules = load_ruleset()

    def test_card_rosters_and_headcount_filters(self) -> None:
        self.assertEqual(len(self.rules.ministers), 10)
        self.assertEqual(len(self.rules.dispatches), 18)
        self.assertEqual(len(self.rules.deck_for(5)), 16)
        self.assertEqual(len(self.rules.deck_for(8)), 18)
        self.assertEqual([m.chair for m in self.rules.ministers], list(range(1, 11)))

    def test_mode_ranges_cover_documented_player_counts(self) -> None:
        self.assertEqual(
            [self.rules.mode_for(n).id for n in range(2, 21)],
            ["shadow_duel", "double_life", "double_life"]
            + ["council"] * 3 + ["full_council"] * 3 + ["republic"] * 10,
        )

    def test_data_validator_detects_overlapping_modes(self) -> None:
        duplicate = replace(self.rules.modes[0], id="duplicate")
        with self.assertRaises(DataError):
            validate(replace(self.rules, modes=self.rules.modes + (duplicate,)))

    def test_generated_five_player_sheet_is_current(self) -> None:
        rendered = render_cards(self.rules, 5)
        committed = (ROOT / "playtests/kit/cards-v3.md").read_text(encoding="utf-8")
        self.assertEqual(rendered, committed)

    def test_rule_defaults_match_the_numeric_source_of_truth(self) -> None:
        ballot = self.rules.params["ballot"]
        flip = self.rules.params["flip"]
        cut = self.rules.params["cut"]
        finale = self.rules.params["finale"]
        self.assertEqual(
            inspect.signature(resolve_phase1_ballot).parameters["self_vote_allowed"].default,
            ballot["phase1_self_vote_allowed"],
        )
        self.assertEqual(
            inspect.signature(should_flip).parameters["dead_ge_living"].default,
            flip["dead_ge_living"],
        )
        self.assertEqual(
            inspect.signature(should_flip).parameters["living_at_or_below"].default,
            flip["living_at_or_below"],
        )
        self.assertEqual(tuple(cut["knife_always_cuts_yield_order"]), YIELD_ORDER)
        self.assertEqual(
            inspect.signature(score_finale).parameters["empty_suit_penalty"].default,
            finale["empty_suit_penalty"],
        )
        self.assertEqual(
            inspect.signature(score_finale).parameters["broken_receipt_penalty"].default,
            finale["broken_receipt_penalty"],
        )
        self.assertEqual(
            inspect.signature(score_finale).parameters["broken_receipt_penalty_stacks"].default,
            finale["broken_receipt_penalty_stacks"],
        )

    def test_every_dispatch_has_a_simulator_handler(self) -> None:
        self.assertEqual(
            {card.slug for card in self.rules.dispatches},
            SIMULATED_DISPATCH_SLUGS,
        )

    def test_no_unresolved_tbd_or_unguarded_final_cut_dead_text(self) -> None:
        for card in self.rules.dispatches:
            for side_name, side in (("GOLD", card.gold), ("RED", card.red)):
                self.assertNotIn("TBD", side.text.upper(), f"Dispatch {card.id} {side_name} still has TBD")
            red_lower = card.red.text.lower()
            if "next round" in red_lower or "next phase-2" in red_lower or "next red parliament" in red_lower:
                has_final_cut_clause = any(
                    marker in red_lower
                    for marker in ("final cut", "finale", "if any", "3 living")
                )
                self.assertTrue(
                    has_final_cut_clause,
                    f"Dispatch {card.id} ({card.name}) RED references next round without a Final-Cut fallback: {card.red.text}",
                )


class DealTests(unittest.TestCase):
    def test_seed_reproduces_the_complete_packet(self) -> None:
        first = make_deal(5, seed=294787)
        second = make_deal(5, seed=294787)
        self.assertEqual(first, second)
        self.assertEqual(first["seed"], 294787)

    def test_council_deal_has_unique_public_chairs_and_separate_handouts(self) -> None:
        deal = make_deal(7, seed=42)
        chairs = [p["public_chair"] for p in deal["public"]["player_seating"]]
        self.assertEqual(set(chairs), set(range(1, 8)))
        for player in range(1, 8):
            handout = player_handout(deal, player)
            self.assertEqual(handout["player"], player)
            self.assertEqual(handout["public_assignment"]["player"], player)
            self.assertEqual(handout["private_assignment"], {})
        with self.assertRaises(ValueError):
            player_handout(deal, 8)

    def test_double_life_assigns_each_chair_once(self) -> None:
        deal = make_deal(4, seed=99)
        public = [p["public_chair"] for p in deal["public"]["player_seating"]]
        secret = [
            assignment["secret_protege"]
            for assignment in deal["facilitator_only"]["player_secrets"].values()
        ]
        self.assertEqual(set(public), set(range(1, 5)))
        self.assertEqual(set(secret), set(range(5, 9)))
        self.assertFalse(set(public) & set(secret))
        handout = player_handout(deal, 2)
        other_handout = player_handout(deal, 1)
        self.assertEqual(other_handout["private_assignment"], deal["facilitator_only"]["player_secrets"]["1"])
        self.assertNotEqual(other_handout["private_assignment"], handout["private_assignment"])
        self.assertNotIn("dispatch_deck_order", other_handout)
        self.assertIn(f"Secret Protege: Chair {handout['private_assignment']['secret_protege']}", render_player_handout(handout))

    def test_shadow_duel_deal_partitions_all_eight_chairs(self) -> None:
        deal = make_deal(2, seed=7)
        private = deal["facilitator_only"]
        chairs = (
            private["player_secrets"]["1"]["backing_chairs"]
            + private["player_secrets"]["2"]["backing_chairs"]
            + private["vault_backing_chairs"]
        )
        self.assertEqual(sorted(chairs), list(range(1, 9)))
        self.assertEqual([len(private["player_secrets"][str(i)]["backing_chairs"]) for i in (1, 2)], [3, 3])
        self.assertEqual(len(private["vault_backing_chairs"]), 2)
        self.assertIn(private["player_secrets"]["2"]["vault_peek_chair"], private["vault_backing_chairs"])

    def test_republic_deal_partitions_players_into_parallel_houses(self) -> None:
        deal = make_deal(20, seed=11)
        self.assertEqual(deal["mode"], "republic")
        houses = {}
        for row in deal["public"]["player_seating"]:
            houses.setdefault(row["house"], []).append(row["player"])
        self.assertEqual(sorted(houses.keys()), ["North", "South"])
        self.assertEqual([len(v) for v in houses.values()], [10, 10])
        self.assertEqual(sorted(p for v in houses.values() for p in v), list(range(1, 21)))


class SimulationTests(unittest.TestCase):
    def test_dispatch_deck_is_seed_shuffled_and_reproducible(self) -> None:
        first = RandomCouncilGame(8, seed=420)
        second = RandomCouncilGame(8, seed=420)
        self.assertEqual(first.deck, second.deck)
        self.assertNotEqual(first.deck, list(range(1, 19)))

    def test_blackmail_ban_expires_if_it_blocks_every_knife_candidate(self) -> None:
        game = RandomCouncilGame(7, seed=711)
        game.round = 4
        game.living = {2, 3, 4, 6}
        game.players[2].banned_from_slate_round = 4
        for chair in (3, 4, 6):
            game.players[chair].knife_used_phase1 = True
        self.assertEqual(game._eligible_phase1(), {2})
        self.assertIsNone(game.players[2].banned_from_slate_round)
        self.assertEqual(game.counts["blackmail_ban_expired_no_eligible_candidate"], 1)

    def test_receipt_cannot_veto_the_last_phase2_candidate(self) -> None:
        game = RandomCouncilGame(5, seed=512)
        game.phase2_veto_next.add(3)
        candidates = [3]
        game._receipt_veto(candidates)
        self.assertEqual(candidates, [3])
        self.assertEqual(game.counts["phase2_veto_blocked_no_alternative"], 1)

    def test_snap_purge_skips_when_every_living_chair_used_the_knife(self) -> None:
        game = RandomCouncilGame(8, seed=818)
        game.snap_pending = True
        game.living = {2, 4, 5, 8}
        for chair in game.living:
            game.players[chair].knife_used_phase1 = True
        self.assertIsNone(game._forced_snap_purge())
        self.assertEqual(game.counts["snap_purge_skipped_no_knife_candidate"], 1)

    def test_sunshine_decree_records_named_open_ballots(self) -> None:
        game = RandomCouncilGame(5, seed=912)
        sunshine = game.ruleset.dispatch("sunshine_act")
        game.rail.append(ActiveDecree(sunshine.id, side_phase=1))
        result = game.run()
        first_ballot = next(event for event in result["trace"] if event["event"] == "phase1_ballot")
        self.assertTrue(first_ballot["open"])
        self.assertIn("votes", first_ballot)

    def test_full_council_loop_reaches_final_two_at_every_supported_count(self) -> None:
        for players in range(5, 11):
            with self.subTest(players=players):
                result = simulate_council_game(players, seed=20261213 + players)
                self.assertIn(result["winner"], result["finalists"])
                cuts = [event for event in result["trace"] if event["event"] == "cut"]
                self.assertEqual(len(cuts), players - 2)
                self.assertIsNotNone(result["first_victim"])

    def test_full_simulation_is_reproducible_and_reaches_final_two(self) -> None:
        first = simulate_council(5, games=100, seed=20261213)
        second = simulate_council(5, games=100, seed=20261213)
        self.assertEqual(first, second)
        self.assertEqual(first["event_counts"]["final_two_games"], 100)
        self.assertEqual(first["batch_seed"], 20261213)
        self.assertIn("Neither policy establishes human strategy", " ".join(first["policy_and_limits"]))

    def test_archetype_summary_tracks_wins_and_finalist_appearances(self) -> None:
        result = simulate_council(7, games=50, seed=779, policy="archetype_mix")
        self.assertGreater(len(result["archetype_outcomes"]), 1)
        self.assertEqual(sum(outcome["wins"] for outcome in result["archetype_outcomes"].values()), 50)
        self.assertEqual(
            sum(outcome["finalist_appearances"] for outcome in result["archetype_outcomes"].values()),
            100,
        )
        for outcome in result["archetype_outcomes"].values():
            self.assertGreaterEqual(outcome["finalist_rate"], 0)
            self.assertLessEqual(outcome["finalist_rate"], 1)

    def test_simulation_accepts_an_in_memory_ruleset_variant(self) -> None:
        rules = load_ruleset()
        params = deepcopy(rules.params)
        params["finale"]["empty_suit_penalty"] = 4
        variant = replace(rules, params=params)
        result = simulate_council(
            5, games=2, seed=721, policy="archetype_mix", ruleset=variant, include_runs=True
        )
        self.assertEqual(result["rules_version"], rules.version)
        self.assertEqual(len(result["runs"]), 2)
        self.assertTrue(all(run["rules_version"] == rules.version for run in result["runs"]))

    def test_archetype_policy_uses_distinct_voter_profiles(self) -> None:
        result = simulate_council_game(7, seed=321, policy="archetype_mix")
        self.assertEqual(result["policy"], "archetype_mix")
        self.assertGreater(len(set(result["archetypes"].values())), 1)
        self.assertIn(result["winner"], result["finalists"])

    def test_full_council_snap_purge_executes_second_cut(self) -> None:
        result = simulate_council(8, games=100, seed=2026121408)
        self.assertGreater(result["event_counts"].get("snap_purge_cut", 0), 0)

    def test_smoke_simulator_rejects_unsupported_inputs(self) -> None:
        with self.assertRaises(ValueError):
            simulate_council(4)
        with self.assertRaises(ValueError):
            simulate_council(5, games=0)


if __name__ == "__main__":
    unittest.main()
