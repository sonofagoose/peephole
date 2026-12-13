"""Pure, deterministic rule primitives.

Each function implements one rule from ``design/rules/quorum-v3.md``, takes plain data,
and returns a result with a human-readable ``trace`` so playtest disputes and sim bugs
can be audited. No randomness and no I/O: callers (sims, a future app) own state and RNG.
"""

from quorum.rules.ballot import BallotResult, IllegalVote, Vote, resolve_phase1_ballot, resolve_phase2_ballot
from quorum.rules.cut import CutOptions, NoLegalCut, legal_cut_targets
from quorum.rules.finale import FinaleResult, score_finale
from quorum.rules.flip import should_flip

__all__ = [
    "BallotResult", "IllegalVote", "Vote", "resolve_phase1_ballot", "resolve_phase2_ballot",
    "CutOptions", "NoLegalCut", "legal_cut_targets",
    "FinaleResult", "score_finale",
    "should_flip",
]
