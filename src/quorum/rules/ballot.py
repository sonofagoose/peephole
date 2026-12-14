"""Ballot resolution: rulebook §3 Beat 2 (Phase 1) and §5 (Phase 2)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable, Literal, Mapping, Sequence

VoteSource = Literal["living", "whip", "ghost"]
VALID_VOTE_SOURCES = frozenset({"living", "whip", "ghost"})


class IllegalVote(ValueError):
    """A vote that the rules forbid (self-vote, non-candidate, etc.)."""


@dataclass(frozen=True)
class Vote:
    voter: int          # chair id (or human id in Double Life) of whoever cast it
    choice: int         # candidate chair id
    source: VoteSource = "living"


@dataclass(frozen=True)
class BallotResult:
    knife: int
    shields: frozenset[int]
    tally: Mapping[int, int]
    decided_by: str                     # "majority" | "unopposed" | "tiebreak_cup" | ...
    trace: tuple[str, ...] = field(default=())


def _tally(candidates: Sequence[int], choices: Iterable[int]) -> Counter[int]:
    t: Counter[int] = Counter({c: 0 for c in candidates})
    for c in choices:
        t[c] += 1
    return t


def resolve_phase1_ballot(
    candidates: Sequence[int],
    votes: Sequence[Vote],
    *,
    self_vote_allowed: bool = False,
    forbidden: Mapping[int, Iterable[int]] | None = None,
    tiebreak_cup: Sequence[int] = (),
    first_victim_slip: int | None = None,
    first_victim_live_pick: int | None = None,
    round1: bool = False,
    runoff_winner: int | None = None,
    austerity: bool = False,
    iron_shield: bool = False,
    envoy_favors: int | None = None,
) -> BallotResult:
    """Resolve a Phase-1 Living ballot into Knife + Shield(s).

    ``candidates`` must be in First-Call declaration order (used for the Round-1 tiebreak).
    ``forbidden`` maps voter -> extra chairs they may not vote for (e.g. Double Life
    nominated Shadow Chairs). By default a voter may not vote for the chair equal to their id.
    """
    trace: list[str] = []
    cands = list(candidates)
    if not cands:
        raise ValueError("Ballot needs at least one candidate (use Compulsory Slate)")
    if len(set(cands)) != len(cands):
        raise ValueError(f"Duplicate candidates: {cands}")

    unknown_voters = [v for v in votes if v.source not in VALID_VOTE_SOURCES]
    if unknown_voters:
        raise IllegalVote(f"Unknown vote source: {unknown_voters[0].source!r}")

    if len(cands) == 1:
        if votes:
            raise IllegalVote("An unopposed candidate wins without a ballot")
        trace.append(f"Single candidate {cands[0]} wins the Knife unopposed; no Shield.")
        return BallotResult(cands[0], frozenset(), {cands[0]: 0}, "unopposed", tuple(trace))

    forbidden = forbidden or {}
    for v in votes:
        if v.choice not in cands:
            raise IllegalVote(f"Vote for non-candidate {v.choice}")
        banned = set(forbidden.get(v.voter, ()))
        if not self_vote_allowed:
            banned.add(v.voter)
        if v.choice in banned:
            raise IllegalVote(f"Voter {v.voter} may not vote for {v.choice} (no self-voting)")

    tally = _tally(cands, (v.choice for v in votes))
    trace.append("Tally: " + ", ".join(f"{c}={tally[c]}" for c in cands))

    top = max(tally[c] for c in cands)
    leaders = [c for c in cands if tally[c] == top]
    decided_by = "majority"
    if len(leaders) == 1:
        knife = leaders[0]
    else:
        trace.append(f"Tie for #1 between {leaders}.")
        knife, decided_by = _break_phase1_tie(
            leaders,
            cands,
            tiebreak_cup,
            first_victim_slip,
            first_victim_live_pick,
            round1,
            runoff_winner,
            trace,
        )
    trace.append(f"Knife -> {knife} ({decided_by}).")

    shields: frozenset[int] = frozenset()
    if austerity:
        trace.append("Austerity active: no Shield.")
    else:
        rest = [c for c in cands if c != knife and tally[c] > 0]
        if not rest:
            trace.append("No other candidate received votes: no Shield.")
        else:
            second = max(tally[c] for c in rest)
            tied = [c for c in rest if tally[c] == second]
            if len(tied) == 1:
                shields = frozenset(tied)
                trace.append(f"Shield -> {tied[0]}.")
            elif iron_shield:
                shields = frozenset(tied)
                trace.append(f"Tie for #2 {tied}; Iron Shield: all tied get a Shield.")
            elif envoy_favors in tied:
                shields = frozenset({envoy_favors})
                trace.append(f"Tie for #2 {tied}; Envoy breaks it for {envoy_favors}.")
            else:
                trace.append(f"Tie for #2 {tied}: no Shield.")

    return BallotResult(knife, shields, dict(tally), decided_by, tuple(trace))


def _break_phase1_tie(
    leaders: list[int],
    cands: list[int],
    tiebreak_cup: Sequence[int],
    fv_slip: int | None,
    fv_live_pick: int | None,
    round1: bool,
    runoff_winner: int | None,
    trace: list[str],
) -> tuple[int, str]:
    if round1:
        if runoff_winner is not None:
            if runoff_winner not in leaders:
                raise ValueError(f"Runoff winner {runoff_winner} was not tied for #1")
            return runoff_winner, "round1_runoff"
        first = min(leaders, key=cands.index)
        trace.append("Round 1 runoff still tied (or not played): earliest declarer wins.")
        return first, "first_declarer"

    cup = _tally(leaders, (s for s in tiebreak_cup if s in leaders))
    trace.append("Tiebreak Cup: " + ", ".join(f"{c}={cup[c]}" for c in leaders))
    best = max(cup[c] for c in leaders)
    cup_leaders = [c for c in leaders if cup[c] == best]
    if len(cup_leaders) == 1:
        return cup_leaders[0], "tiebreak_cup"
    if fv_slip in cup_leaders:
        trace.append(f"First Victim's starred slip names {fv_slip}.")
        return fv_slip, "first_victim"
    if fv_live_pick in cup_leaders:
        trace.append(f"First Victim starred slip eliminated; live pick names {fv_live_pick}.")
        return fv_live_pick, "first_victim_live"
    raise ValueError(
        f"Unresolvable Phase-1 tie {cup_leaders}: First Victim slip {fv_slip!r} is not among them"
    )


def resolve_phase2_ballot(
    candidates: Sequence[int],
    votes: Sequence[int],
    *,
    dead_count: int,
    cancelled_votes: int = 0,
    previous_investigator_pick: int | None = None,
    runoff_winner: int | None = None,
    first_victim_pick: int | None = None,
) -> BallotResult:
    """Resolve a Red Parliament ballot (rulebook §5). Phase 2 has no Shields."""
    trace: list[str] = []
    cands = list(candidates)
    if not cands:
        raise ValueError("No eligible Phase-2 candidates")
    if dead_count < 1:
        raise ValueError("Phase 2 needs at least one Dead Chair to vote")
    if len(set(cands)) != len(cands):
        raise ValueError(f"Duplicate candidates: {cands}")
    if cancelled_votes < 0 or cancelled_votes > dead_count:
        raise ValueError("cancelled_votes must be between 0 and dead_count")
    if len(votes) + cancelled_votes != dead_count:
        raise ValueError(
            "Expected one Parliament vote per Dead Chair, counting cancelled ballots "
            f"({dead_count}); got {len(votes)} votes and {cancelled_votes} cancelled"
        )
    for v in votes:
        if v not in cands:
            raise IllegalVote(f"Parliament vote for ineligible chair {v}")
    tally = _tally(cands, votes)
    trace.append("Parliament tally: " + ", ".join(f"{c}={tally[c]}" for c in cands))
    top = max(tally[c] for c in cands)
    leaders = [c for c in cands if tally[c] == top]
    if len(leaders) == 1:
        return BallotResult(leaders[0], frozenset(), dict(tally), "majority", tuple(trace))

    if dead_count == 2 and len(leaders) == 2 and top == 1:
        if previous_investigator_pick not in leaders:
            raise ValueError("2-Dead 1-1 split needs previous_investigator_pick among the tied")
        trace.append(f"2-Dead 1-1 split: excluded previous Investigator picks {previous_investigator_pick}.")
        return BallotResult(previous_investigator_pick, frozenset(), dict(tally),
                            "previous_investigator", tuple(trace))
    if runoff_winner is not None:
        if runoff_winner not in leaders:
            raise ValueError("Runoff winner was not tied")
        return BallotResult(runoff_winner, frozenset(), dict(tally), "runoff", tuple(trace))
    if first_victim_pick in leaders:
        trace.append(f"Runoff still tied: First Victim chooses {first_victim_pick}.")
        return BallotResult(first_victim_pick, frozenset(), dict(tally), "first_victim", tuple(trace))
    raise ValueError(f"Unresolvable Phase-2 tie {leaders}")
