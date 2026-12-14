"""Legal Cut targets and 'The Knife Always Cuts': rulebook §3 Beat 4 and §7.1."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

YIELD_ORDER = ("immunity_pardon", "iron_shield_extra_shield")


class NoLegalCut(RuntimeError):
    """No legal target even after every protection yielded. Should be impossible in Phase 1."""


@dataclass(frozen=True)
class CutOptions:
    targets: frozenset[int]
    yielded: tuple[str, ...] = field(default=())   # protections that had to yield, in order


def legal_cut_targets(
    living: Iterable[int],
    investigator: int,
    *,
    shield: int | None = None,
    extra_shields: Iterable[int] = (),
    pardoned: Iterable[int] = (),
    succession_protected: Iterable[int] = (),
) -> CutOptions:
    """Return who the Investigator may Cut.

    shield               - the regular #2 Shield holder (never yields in Council; yields
                           only to preserve Phase-1 Succession in Double Life)
    extra_shields        - additional Shield holders created by Iron Shield (yield 2nd)
    pardoned             - Chairs immune via Immunity Pardon (yield 1st; OQ-002)
    succession_protected - Double Life Phase-1 chairs belonging to 1-dead players;
                           strictly outranks #2 Shield (DL-0011)
    """
    living = set(living)
    if len(living) < 3:
        raise ValueError("A Cut is only legal while at least 3 chairs are Living")
    if investigator not in living:
        raise ValueError("Investigator must be Living")
    extra = set(extra_shields)
    pardon = set(pardoned)
    succ = set(succession_protected)
    if shield is not None and shield not in living:
        raise ValueError("Shield holder must be Living")
    if shield == investigator:
        raise ValueError("Investigator cannot hold the Shield for this Cut")
    if not extra <= living:
        raise ValueError("Extra Shield holders must be Living")
    if investigator in extra:
        raise ValueError("Investigator cannot hold an extra Shield for this Cut")
    if not pardon <= living:
        raise ValueError("Pardon-protected Chairs must be Living")
    if not succ <= living:
        raise ValueError("Succession-protected Chairs must be Living")
    extra.discard(shield)
    succ.discard(investigator)
    shield_set = {shield} if shield is not None else set()
    others = living - {investigator}
    pool = others - succ
    yielded: list[str] = []

    if succ and not pool:
        # Defensive guard: impossible in valid 3p/4p pre-Flip states, but preserves Knife Always Cuts.
        yielded.append("phase1_double_life_succession")
        pool = others

    base = pool - shield_set
    targets = base - extra - pardon
    if not targets and pardon & base:
        yielded.append("immunity_pardon")
        targets = base - extra
    if not targets and extra & base:
        yielded.append("iron_shield_extra_shield")
        targets = base
    if not targets and succ and (shield_set & pool):
        yielded.append("phase1_double_life_shield")
        targets = pool
    if not targets:
        raise NoLegalCut(f"No legal Cut: living={sorted(living)}, investigator={investigator}, shield={shield}")
    return CutOptions(frozenset(targets), tuple(yielded))
