"""QUORUM: data-driven rules engine and tooling.

Card text and rule constants are NOT defined in code. They load from ``data/<version>/*.toml``.
"""

from quorum.data import Ruleset, load_ruleset

__all__ = ["Ruleset", "load_ruleset"]
