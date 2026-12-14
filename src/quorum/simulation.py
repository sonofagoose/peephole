"""Multi-game simulation runners covering the full 2–20+ QUORUM Identity Gradient."""

from __future__ import annotations

import random
import secrets
from collections import Counter
from typing import Any

from quorum.data import Ruleset, load_ruleset
from quorum.double_life import simulate_double_life, simulate_double_life_game
from quorum.gameplay import simulate_council_game
from quorum.republic import simulate_republic, simulate_republic_game
from quorum.shadow_duel import simulate_shadow_duel, simulate_shadow_duel_game


def simulate_council(
    players: int,
    *,
    games: int = 1_000,
    seed: int | None = None,
    policy: str = "random",
    jury_style: str = "mixed",
    include_runs: bool = False,
    ruleset: Ruleset | None = None,
) -> dict[str, Any]:
    """Run reproducible v3 Council games (5–10p) and aggregate their event traces."""
    if not 5 <= players <= 10:
        raise ValueError("The stateful Council simulator supports 5–10 players")
    if games < 1:
        raise ValueError("games must be at least 1")
    if policy not in {"random", "archetype_mix"}:
        raise ValueError("policy must be 'random' or 'archetype_mix'")
    actual_seed = secrets.randbits(64) if seed is None else seed
    rng = random.Random(actual_seed)
    ruleset = ruleset or load_ruleset()
    event_counts: Counter[str] = Counter()
    winner_counts: Counter[int] = Counter()
    finalist_counts: Counter[int] = Counter()
    archetype_games: Counter[str] = Counter()
    archetype_wins: Counter[str] = Counter()
    archetype_finalists: Counter[str] = Counter()
    archetype_first_victims: Counter[str] = Counter()
    phase1_rounds = 0
    phase2_rounds = 0
    total_rounds = 0
    unique_exposure_sum = 0.0
    runs: list[dict[str, Any]] = []

    for _ in range(games):
        game_seed = rng.getrandbits(64)
        result = simulate_council_game(
            players, seed=game_seed, ruleset=ruleset, policy=policy, jury_style=jury_style
        )
        winner_counts[result["winner"]] += 1
        finalist_counts.update(result["finalists"])
        for chair, archetype in result["archetypes"].items():
            archetype_games[archetype] += 1
            if chair == result["winner"]:
                archetype_wins[archetype] += 1
            if chair in result["finalists"]:
                archetype_finalists[archetype] += 1
            if chair == result["first_victim"]:
                archetype_first_victims[archetype] += 1
        event_counts.update(result["event_counts"])
        event_counts["final_two_games"] += 1
        phase1_rounds += result["rounds"]["phase1"]
        phase2_rounds += result["rounds"]["phase2"]
        total_rounds += result["rounds"]["total"]
        unique_exposure_sum += result["black_file_unique_exposure_rate"]
        if include_runs:
            runs.append(result)

    result: dict[str, Any] = {
        "model": "policy_v3_council",
        "rules_version": ruleset.version,
        "players": players,
        "games": games,
        "batch_seed": actual_seed,
        "policy": policy,
        "jury_style": jury_style,
        "mean_rounds": {
            "phase1": phase1_rounds / games,
            "phase2": phase2_rounds / games,
            "total": total_rounds / games,
        },
        "mean_unique_black_file_exposure": unique_exposure_sum / games,
        "winner_counts": dict(sorted(winner_counts.items())),
        "finalist_counts": dict(sorted(finalist_counts.items())),
        "archetype_outcomes": {
            archetype: {
                "seats": archetype_games[archetype],
                "wins": archetype_wins[archetype],
                "win_rate": archetype_wins[archetype] / archetype_games[archetype],
                "finalist_appearances": archetype_finalists[archetype],
                "finalist_rate": archetype_finalists[archetype] / archetype_games[archetype],
                "first_victims": archetype_first_victims[archetype],
            }
            for archetype in sorted(archetype_games)
        },
        "event_counts": dict(sorted(event_counts.items())),
        "policy_and_limits": [
            "Each run uses the stateful Council engine and v3 data/ruleset.",
            "random uses legal random actions; archetype_mix uses hand-tuned voter, card, and cut heuristics.",
            "Black File exposure counts unique burned cards exposed (always bounded in [0, 1]).",
            "Neither policy establishes human strategy, balance, fun, or teachability.",
        ],
    }
    if include_runs:
        result["runs"] = runs
    return result


def simulate_any_mode(
    players: int,
    *,
    games: int = 1_000,
    seed: int | None = None,
    policy: str | None = None,
    jury_style: str = "mixed",
    ruleset: Ruleset | None = None,
) -> dict[str, Any]:
    """Dispatch simulation across the full 2–20+ Identity Gradient."""
    if players == 2:
        p0 = (policy or "SMART").upper()
        p1 = p0
        return simulate_shadow_duel(games=games, seed=seed, p0_policy=p0, p1_policy=p1, ruleset=ruleset)
    if players in (3, 4):
        return simulate_double_life(
            players, games=games, seed=seed, policy=policy or "smart", ruleset=ruleset
        )
    if 5 <= players <= 10:
        return simulate_council(
            players, games=games, seed=seed, policy=policy or "random",
            jury_style=jury_style, ruleset=ruleset,
        )
    if players >= 11:
        return simulate_republic(
            players, games=games, seed=seed, policy=policy or "archetype_mix", ruleset=ruleset
        )
    raise ValueError(f"Unsupported player count: {players}")


__all__ = [
    "simulate_any_mode",
    "simulate_council",
    "simulate_council_game",
    "simulate_double_life",
    "simulate_double_life_game",
    "simulate_republic",
    "simulate_republic_game",
    "simulate_shadow_duel",
    "simulate_shadow_duel_game",
]
