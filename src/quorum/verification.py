"""Finite checks for structural invariants across the 2–20+ QUORUM rules kernel.

Exhaustively verifies:
  1. Every legal Phase-1 vote profile for 5–7p Council (no self-voting).
  2. Every modeled Cut protection combination for 3–7 Living Chairs (Knife Always Cuts).
  3. Every 3p Double Life Phase-1 ballot profile with Public/Shadow forbidden-vote rules.
  4. Republic House partition invariants across 11–30 players.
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

    # 3-player Double Life: 3 humans voting across any 2- or 3-chair Slate from 6 chairs
    # under universal No Self-Voting (cannot vote for own public seat 1..3).
    humans = (1, 2, 3)
    for slate_size in (2, 3):
        for candidates in combinations(range(1, 7), slate_size):
            choices = [tuple(c for c in candidates if c != h) for h in humans]
            if any(not ch for ch in choices):
                continue
            for profile in product(*choices):
                votes = tuple(Vote(h, c) for h, c in zip(humans, profile))
                res = resolve_phase1_ballot(candidates, votes, round1=True)
                double_life_profiles += 1
                assert res.knife in candidates
                assert res.knife not in res.shields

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
        "cut_protection_profiles": cut_profiles,
        "republic_partitions": republic_partitions,
    }
