"""The Quorum Flip trigger: rulebook §5."""

from __future__ import annotations


def should_flip(living: int, dead: int, *, dead_ge_living: bool = True, living_at_or_below: int = 3) -> bool:
    """True the instant Dead >= Living OR Living <= 3 (defaults from data/v3/rules.toml [flip])."""
    if living < 0 or dead < 0:
        raise ValueError("Living and Dead counts cannot be negative")
    if living_at_or_below < 0:
        raise ValueError("living_at_or_below cannot be negative")
    return (dead_ge_living and dead >= living) or living <= living_at_or_below
