"""Finite checks for structural invariants in the base Council rules.

These checks verify helper behavior over every legal Phase-1 vote profile for
5–7 players and every combination of modeled Cut protections for 3–7 Living
chairs. They do not model Dispatches, Ministers, negotiation, player strategy,
or human experience, and they are not balance evidence.
"""

from __future__ import annotations

from itertools import combinations, product

from quorum.rules import Vote, legal_cut_targets, resolve_phase1_ballot


def verify_core_rules() -> dict[str, int]:
    """Exhaustively assert basic ballot and Cut invariants; return case counts."""
    ballot_profiles = 0
    ballot_slates = 0
    cut_profiles = 0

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
                    if result.decided_by in {"round1_runoff", "first_declarer"}:
                        assert result.knife in candidates

    # Model the regular Shield, any tied extra Iron Shields, and Pardon flags.
    # The Pardon-first and extra-Shield-second fallback must always leave at
    # least one non-Investigator target while 3+ chairs are Living.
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

    return {
        "phase1_slates": ballot_slates,
        "phase1_vote_profiles": ballot_profiles,
        "cut_protection_profiles": cut_profiles,
    }
