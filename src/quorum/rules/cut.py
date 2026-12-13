"""Legal Cut targets and 'The Knife Always Cuts': rulebook §3 Beat 4 and §7.1."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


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
) -> CutOptions:
    """Return who the Investigator may Cut.

    shield         - the regular #2 Shield holder (never yields)
    extra_shields  - additional Shield holders created by Iron Shield (yield 2nd)
    pardoned       - Chairs immune via Immunity Pardon (yield 1st; OQ-002)
    """
    living = set(living)
    if investigator not in living:
        raise ValueError("Investigator must be Living")
    extra = set(extra_shields) - {shield}
    pardon = set(pardoned)
    base = living - {investigator} - ({shield} if shield is not None else set())

    yielded: list[str] = []
    targets = base - extra - pardon
    if not targets and pardon & base:
        yielded.append("immunity_pardon")
        targets = base - extra
    if not targets and extra & base:
        yielded.append("iron_shield_extra_shield")
        targets = base
    if not targets:
        raise NoLegalCut(f"No legal Cut: living={sorted(living)}, investigator={investigator}, shield={shield}")
    return CutOptions(frozenset(targets), tuple(yielded))
