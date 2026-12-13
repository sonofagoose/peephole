"""Finale scoring: rulebook §6."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence


@dataclass(frozen=True)
class FinaleResult:
    winner: int
    raw: Mapping[int, int]
    adjusted: Mapping[int, int]
    decided_by: str          # "votes" | "first_victim"
    overturned: bool         # modifiers flipped the raw-vote winner
    trace: tuple[str, ...] = field(default=())


def score_finale(
    finalists: Sequence[int],
    votes: Iterable[int],
    *,
    empty_suit: Iterable[int] = (),
    broken_receipts: Mapping[int, int] | None = None,
    first_victim_pick: int | None = None,
    empty_suit_penalty: int = 1,
    broken_receipt_penalty: int = 1,
    broken_receipt_penalty_stacks: bool = False,
) -> FinaleResult:
    if len(finalists) != 2 or finalists[0] == finalists[1]:
        raise ValueError("Finale needs exactly 2 distinct finalists")
    a, b = finalists
    broken_receipts = broken_receipts or {}
    empty = set(empty_suit)
    finalist_set = {a, b}
    if not empty <= finalist_set:
        raise ValueError("Empty Suit flags may only name a Finalist")
    if not set(broken_receipts) <= finalist_set:
        raise ValueError("Broken Receipt counts may only name a Finalist")
    if any(not isinstance(n, int) or n < 0 for n in broken_receipts.values()):
        raise ValueError("Broken Receipt counts must be non-negative integers")
    if empty_suit_penalty < 0 or broken_receipt_penalty < 0:
        raise ValueError("Finale penalties cannot be negative")
    raw = Counter({a: 0, b: 0})
    for v in votes:
        if v not in raw:
            raise ValueError(f"Finale vote for non-finalist {v}")
        raw[v] += 1
    trace = [f"Raw votes: {a}={raw[a]}, {b}={raw[b]}"]

    adj = dict(raw)
    for f in (a, b):
        n = broken_receipts.get(f, 0)
        if n > 0:
            pen = broken_receipt_penalty * (n if broken_receipt_penalty_stacks else 1)
            adj[f] -= pen
            trace.append(f"{f}: {n} unburned Broken Receipt(s) -> -{pen}")
        if f in empty:
            adj[f] -= empty_suit_penalty
            trace.append(f"{f}: Empty Suit -> -{empty_suit_penalty}")
    trace.append(f"Adjusted: {a}={adj[a]}, {b}={adj[b]}")

    raw_leader = a if raw[a] > raw[b] else b if raw[b] > raw[a] else None
    if adj[a] != adj[b]:
        winner = a if adj[a] > adj[b] else b
        decided_by = "votes"
    else:
        if first_victim_pick not in (a, b):
            raise ValueError("Tied Finale needs first_victim_pick")
        winner, decided_by = first_victim_pick, "first_victim"
        trace.append(f"Tie: First Victim picks {winner}")
    overturned = raw_leader is not None and winner != raw_leader
    return FinaleResult(winner, dict(raw), adj, decided_by, overturned, tuple(trace))
