from __future__ import annotations

import unittest

from quorum.rules import (
    IllegalVote,
    Vote,
    legal_cut_targets,
    resolve_phase1_ballot,
    resolve_phase2_ballot,
    score_finale,
    should_flip,
)


class Phase1BallotTests(unittest.TestCase):
    def test_unopposed_candidate_wins_without_ballots(self) -> None:
        result = resolve_phase1_ballot([4], [])
        self.assertEqual((result.knife, result.shields, result.decided_by), (4, frozenset(), "unopposed"))

    def test_unopposed_candidate_rejects_ballots(self) -> None:
        with self.assertRaises(IllegalVote):
            resolve_phase1_ballot([4], [Vote(2, 4)])

    def test_self_vote_is_rejected_for_every_ballot_source(self) -> None:
        for source in ("living", "whip", "ghost"):
            with self.subTest(source=source), self.assertRaises(IllegalVote):
                resolve_phase1_ballot([1, 2], [Vote(1, 1, source)])

    def test_shadow_chair_restriction_is_enforced(self) -> None:
        with self.assertRaises(IllegalVote):
            resolve_phase1_ballot([2, 3], [Vote(1, 2)], forbidden={1: {2}})

    def test_unknown_vote_source_is_rejected(self) -> None:
        with self.assertRaises(IllegalVote):
            resolve_phase1_ballot([1, 2], [Vote(3, 1, "proxy")])  # type: ignore[arg-type]

    def test_round_one_tie_uses_runoff_then_first_declarer(self) -> None:
        votes = [Vote(3, 1), Vote(4, 2)]
        runoff = resolve_phase1_ballot([2, 1], votes, round1=True, runoff_winner=1)
        fallback = resolve_phase1_ballot([2, 1], votes, round1=True)
        self.assertEqual((runoff.knife, runoff.decided_by), (1, "round1_runoff"))
        self.assertEqual((fallback.knife, fallback.decided_by), (2, "first_declarer"))

    def test_later_tie_uses_tiebreak_cup_then_first_victim(self) -> None:
        votes = [Vote(3, 1), Vote(4, 2)]
        cup = resolve_phase1_ballot([1, 2], votes, tiebreak_cup=[2, 2, 1], first_victim_slip=1)
        starred = resolve_phase1_ballot([1, 2], votes, tiebreak_cup=[2, 1], first_victim_slip=1)
        self.assertEqual((cup.knife, cup.decided_by), (2, "tiebreak_cup"))
        self.assertEqual((starred.knife, starred.decided_by), (1, "first_victim"))
        live = resolve_phase1_ballot(
            [1, 2, 3],
            [Vote(4, 1), Vote(5, 2), Vote(6, 3)],
            tiebreak_cup=[1, 2],
            first_victim_slip=3,
            first_victim_live_pick=2,
        )
        self.assertEqual((live.knife, live.decided_by), (2, "first_victim_live"))
        with self.assertRaises(ValueError):
            resolve_phase1_ballot([1, 2], votes)

    def test_shield_tie_variants_and_austerity(self) -> None:
        candidates = [1, 2, 3]
        votes = [Vote(4, 1), Vote(5, 1), Vote(6, 2), Vote(7, 3)]
        tied_no_shield = resolve_phase1_ballot(candidates, votes)
        envoy = resolve_phase1_ballot(candidates, votes, envoy_favors=3)
        iron = resolve_phase1_ballot(candidates, votes, iron_shield=True)
        austerity = resolve_phase1_ballot(candidates, votes, austerity=True, iron_shield=True)
        self.assertEqual(tied_no_shield.shields, frozenset())
        self.assertEqual(envoy.shields, frozenset({3}))
        self.assertEqual(iron.shields, frozenset({2, 3}))
        self.assertEqual(austerity.shields, frozenset())

    def test_unvoted_runner_up_does_not_receive_shield(self) -> None:
        result = resolve_phase1_ballot([1, 2, 3], [Vote(4, 1), Vote(5, 1)])
        self.assertEqual(result.shields, frozenset())


class Phase2BallotTests(unittest.TestCase):
    def test_requires_one_vote_per_dead_chair(self) -> None:
        with self.assertRaises(ValueError):
            resolve_phase2_ballot([1, 2], [1], dead_count=2)
        cancelled = resolve_phase2_ballot([1, 2], [1], dead_count=2, cancelled_votes=1)
        self.assertEqual((cancelled.knife, cancelled.decided_by), (1, "majority"))
        with self.assertRaises(ValueError):
            resolve_phase2_ballot([1, 2], [1, 2], dead_count=0)

    def test_two_dead_split_is_broken_by_previous_investigator(self) -> None:
        result = resolve_phase2_ballot(
            [1, 2], [1, 2], dead_count=2, previous_investigator_pick=2
        )
        self.assertEqual((result.knife, result.decided_by), (2, "previous_investigator"))

    def test_general_tie_uses_runoff_or_first_victim(self) -> None:
        runoff = resolve_phase2_ballot([1, 2, 3], [1, 2, 3], dead_count=3, runoff_winner=2)
        first_victim = resolve_phase2_ballot([1, 2, 3], [1, 2, 3], dead_count=3, first_victim_pick=1)
        self.assertEqual((runoff.knife, runoff.decided_by), (2, "runoff"))
        self.assertEqual((first_victim.knife, first_victim.decided_by), (1, "first_victim"))

    def test_rejects_vote_for_ineligible_chair_and_duplicate_candidates(self) -> None:
        with self.assertRaises(IllegalVote):
            resolve_phase2_ballot([1, 2], [1, 3], dead_count=2)
        with self.assertRaises(ValueError):
            resolve_phase2_ballot([1, 1], [1], dead_count=1)


class CutTests(unittest.TestCase):
    def test_pardon_yields_before_extra_iron_shield(self) -> None:
        options = legal_cut_targets(
            {1, 2, 3}, investigator=1, shield=2,
            extra_shields={3}, pardoned={3},
        )
        self.assertEqual(options.targets, frozenset({3}))
        self.assertEqual(options.yielded, ("immunity_pardon", "iron_shield_extra_shield"))

    def test_ordinary_unprotected_target_is_preserved(self) -> None:
        options = legal_cut_targets(
            {1, 2, 3, 4}, investigator=1, shield=2, pardoned={3}
        )
        self.assertEqual(options.targets, frozenset({4}))
        self.assertEqual(options.yielded, ())

    def test_cut_rejected_at_final_two(self) -> None:
        with self.assertRaises(ValueError):
            legal_cut_targets({1, 2}, investigator=1)

    def test_double_life_succession_strictly_outranks_shield(self) -> None:
        # 4L/2D pre-Flip state: Chairs {1, 2} are 1-dead (Succession-protected);
        # Investigator #3 (0-dead) holds Knife and their Protege #4 holds #2 Shield.
        options = legal_cut_targets(
            {1, 2, 3, 4},
            investigator=3,
            shield=4,
            succession_protected={1, 2},
        )
        self.assertEqual(options.targets, frozenset({4}))
        self.assertEqual(options.yielded, ("phase1_double_life_shield",))

    def test_invalid_protection_references_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            legal_cut_targets({1, 2, 3}, investigator=1, shield=8)
        with self.assertRaises(ValueError):
            legal_cut_targets({1, 2, 3}, investigator=1, extra_shields={1})


class FlipTests(unittest.TestCase):
    def test_both_flip_triggers_and_non_trigger(self) -> None:
        self.assertFalse(should_flip(5, 4))
        self.assertTrue(should_flip(5, 5))
        self.assertTrue(should_flip(3, 0))
        self.assertFalse(should_flip(3, 0, living_at_or_below=2))

    def test_negative_counts_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            should_flip(-1, 0)
        with self.assertRaises(ValueError):
            should_flip(3, -1)


class FinaleTests(unittest.TestCase):
    def test_modifiers_can_overturn_and_ties_go_to_first_victim(self) -> None:
        result = score_finale(
            [1, 2], [1, 1, 1, 2, 2], broken_receipts={1: 1}, first_victim_pick=2
        )
        self.assertEqual(result.winner, 2)
        self.assertTrue(result.overturned)
        tied = score_finale([1, 2], [1, 2], first_victim_pick=2)
        self.assertEqual((tied.winner, tied.decided_by), (2, "first_victim"))

    def test_finale_rejects_invalid_modifier_targets_and_values(self) -> None:
        with self.assertRaises(ValueError):
            score_finale([1, 2], [], empty_suit={3}, first_victim_pick=1)
        with self.assertRaises(ValueError):
            score_finale([1, 2], [], broken_receipts={3: 1}, first_victim_pick=1)
        with self.assertRaises(ValueError):
            score_finale([1, 2], [], broken_receipts={1: -1}, first_victim_pick=1)
        with self.assertRaises(ValueError):
            score_finale([1, 2], [], empty_suit_penalty=-1, first_victim_pick=1)


if __name__ == "__main__":
    unittest.main()
