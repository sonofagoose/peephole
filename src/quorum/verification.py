"""Finite checks for structural invariants across the 2–20+ QUORUM rules kernel.

Exhaustively verifies:
  1. Every legal Phase-1 vote profile for 5–7p Council (no self-voting).
  2. Every modeled Cut protection combination for 3–7 Living Chairs (Knife Always Cuts).
  3. Every 3p Double Life Phase-1 ballot profile under full ownership self-vote ban.
  4. Every 3p & 4p Double Life pre-Flip Succession Cut setup (proving 0% double-elims).
  5. Republic House partition invariants across 11–30 players.
"""

from __future__ import annotations

from itertools import combinations, product

from quorum.republic import partition_houses
from quorum.rules import Vote, legal_cut_targets, resolve_phase1_ballot


def verify_core_rules() -> dict[str, int]:
    """Exhaustively assert core ballot, Cut, Double Life, and Republic partition invariants."""
    ballot_profiles = 0
    ballot_slates = 0
    cut_profiles = 0
    double_life_profiles = 0
    double_life_succession_cuts = 0
    republic_partitions = 0

    for players in range(5, 8):
        chairs = tuple(range(1, players + 1))
        for slate_size in range(1, min(3, players) + 1):
            for candidates in combinations(chairs, slate_size):
                ballot_slates += 1
                if slate_size == 1:
                    result = resolve_phase1_ballot(candidates, [])
                    assert result.decided_by == "unopposed"
                    assert result.knife == candidates[0]
                    assert not result.shields
                    continue

                choices = [tuple(c for c in candidates if c != voter) for voter in chairs]
                if any(not choices_for_voter for choices_for_voter in choices):
                    continue
                for profile in product(*choices):
                    votes = tuple(Vote(voter, choice) for voter, choice in zip(chairs, profile))
                    result = resolve_phase1_ballot(candidates, votes, round1=True)
                    ballot_profiles += 1
                    assert sum(result.tally.values()) == players
                    assert result.knife in candidates
                    assert result.knife not in result.shields
                    assert result.shields <= set(candidates)
                    assert all(result.tally[chair] > 0 for chair in result.shields)

    # 3-player Double Life: full ownership self-vote ban (human h owns {h, h+3}).
    # If a human owns every candidate on a 2-chair Slate, they cleanly abstain.
    humans = (1, 2, 3)
    owned = {h: frozenset({h, h + 3}) for h in humans}
    for slate_size in (2, 3):
        for candidates in combinations(range(1, 7), slate_size):
            choice_lists = [tuple(c for c in candidates if c not in owned[h]) for h in humans]
            active_voters = [(h, ch) for h, ch in zip(humans, choice_lists) if ch]
            assert active_voters
            for profile in product(*(ch for _, ch in active_voters)):
                votes = tuple(Vote(h, c) for (h, _), c in zip(active_voters, profile))
                res = resolve_phase1_ballot(
                    candidates, votes, self_vote_allowed=True, forbidden=owned, round1=True
                )
                double_life_profiles += 1
                assert res.knife in candidates
                assert res.knife not in res.shields

    # Exhaustive Double Life Phase-1 Succession Cut proof (3p & 4p):
    # Across every valid pre-Flip distribution (k players at 1L/1D, remaining at 2L/0D),
    # prove Succession > #2 Shield yields 0 early double-eliminations in 100% of setups!
    # Canonical ownership without loss of generality by chair relabeling:
    #   3p 5L/1D: 1-dead={1}, 0-dead={2,3,4,5}; 4L/2D: 1-dead={1,2}, 0-dead={3,4}
    #   4p 6L/2D: 1-dead={1,2}, 0-dead={3,4,5,6}; 5L/3D: 1-dead={1,2,3}, 0-dead={4,5}
    succession_states = (
        ((1, 2, 3, 4, 5), frozenset({1})),
        ((1, 2, 3, 4), frozenset({1, 2})),
        ((1, 2, 3, 4, 5, 6), frozenset({1, 2})),
        ((1, 2, 3, 4, 5), frozenset({1, 2, 3})),
    )
    for living, one_dead in succession_states:
        for investigator in living:
            others = tuple(c for c in living if c != investigator)
            for shield in (None, *others):
                extra_pool = tuple(c for c in others if c != shield)
                # At most 2 extra tied Iron Shields in a 3-seat Slate
                extra_sets = [frozenset()]
                extra_sets.extend(frozenset({c}) for c in extra_pool)
                extra_sets.extend(frozenset(pair) for pair in combinations(extra_pool, 2))
                for extra in extra_sets:
                    for pardon_mask in range(1 << len(others)):
                        pardoned = {c for bit, c in enumerate(others) if pardon_mask & (1 << bit)}
                        res = legal_cut_targets(
                            living,
                            investigator,
                            shield=shield,
                            extra_shields=extra,
                            pardoned=pardoned,
                            succession_protected=one_dead,
                        )
                        double_life_succession_cuts += 1
                        assert res.targets
                        assert res.targets.isdisjoint(one_dead), (
                            f"Succession broken! living={living}, inv={investigator}, shield={shield}"
                        )
                        assert "phase1_double_life_succession" not in res.yielded

    # Cut protections (Knife Always Cuts) across 3..7 Living Chairs.
    for living_count in range(3, 8):
        living = tuple(range(1, living_count + 1))
        for investigator in living:
            others = tuple(chair for chair in living if chair != investigator)
            shield_options: tuple[int | None, ...] = (None, *others)
            for shield in shield_options:
                extra_pool = tuple(chair for chair in others if chair != shield)
                for extra_mask in range(1 << len(extra_pool)):
                    extra = {chair for bit, chair in enumerate(extra_pool) if extra_mask & (1 << bit)}
                    for pardon_mask in range(1 << len(others)):
                        pardoned = {chair for bit, chair in enumerate(others) if pardon_mask & (1 << bit)}
                        result = legal_cut_targets(
                            living,
                            investigator,
                            shield=shield,
                            extra_shields=extra,
                            pardoned=pardoned,
                        )
                        cut_profiles += 1
                        assert result.targets
                        assert result.targets <= set(others)
                        if shield is not None:
                            assert shield not in result.targets
                        assert result.yielded == tuple(
                            name for name in ("immunity_pardon", "iron_shield_extra_shield")
                            if name in result.yielded
                        )

    # Republic House partition invariants across 11..30 players.
    for n in range(11, 31):
        houses = partition_houses(n)
        republic_partitions += 1
        flat = [pid for h in houses for pid in h]
        assert sorted(flat) == list(range(1, n + 1))
        sizes = [len(h) for h in houses]
        assert max(sizes) - min(sizes) <= 1
        assert min(sizes) >= 5
        assert max(sizes) <= 10

    return {
        "phase1_slates": ballot_slates,
        "phase1_vote_profiles": ballot_profiles,
        "double_life_ballot_profiles": double_life_profiles,
        "double_life_succession_cut_profiles": double_life_succession_cuts,
        "cut_protection_profiles": cut_profiles,
        "republic_partitions": republic_partitions,
    }
