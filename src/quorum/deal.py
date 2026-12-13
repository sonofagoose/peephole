"""Seeded setup generation for the currently documented game modes."""

from __future__ import annotations

import random
import secrets
from typing import Any

from quorum.data import Ruleset, load_ruleset


def make_deal(
    players: int,
    *,
    seed: int | None = None,
    ruleset: Ruleset | None = None,
) -> dict[str, Any]:
    """Create a reproducible facilitator packet for a supported player count.

    The result deliberately separates public seating from facilitator-only secrets.
    The Republic is still a concept ruleset and does not receive a generated deal.
    """
    rs = ruleset or load_ruleset()
    mode = rs.mode_for(players)
    if mode.status == "concept":
        raise ValueError(
            f"{mode.name} is still a concept; its house and seating rules are not "
            "complete enough for a supported deal."
        )

    actual_seed = secrets.randbits(64) if seed is None else seed
    rng = random.Random(actual_seed)

    deck = [card.id for card in rs.deck_for(players)]
    rng.shuffle(deck)

    public_players: list[dict[str, Any]] = []
    player_secrets: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []

    if mode.id == "shadow_duel":
        chairs = list(range(1, mode.raw["chairs"] + 1))
        rng.shuffle(chairs)
        backing_per_player = mode.raw["backing_per_player"]
        p0 = chairs[:backing_per_player]
        p1 = chairs[backing_per_player:backing_per_player * 2]
        vault = chairs[backing_per_player * 2:]
        public_players = [
            {"player": 1, "label": "P0", "public_chair": None},
            {"player": 2, "label": "P1", "public_chair": None},
        ]
        player_secrets = {
            "1": {
                "backing_chairs": p0,
                "backing_ministers": [rs.minister(chair).name for chair in p0],
            },
            "2": {
                "backing_chairs": p1,
                "backing_ministers": [rs.minister(chair).name for chair in p1],
            },
        }
        private = {
            "dispatch_deck_order": deck,
            "player_secrets": player_secrets,
            "vault_backing_chairs": vault,
        }
        first_call_player = 1
        warnings.append("Shadow Duel is experimental; this deal follows its current setup text.")
    elif mode.id == "double_life":
        public_chairs = list(range(1, players + 1))
        shadow_chairs = list(range(players + 1, players * 2 + 1))
        rng.shuffle(public_chairs)
        rng.shuffle(shadow_chairs)
        for player in range(1, players + 1):
            public_chair = public_chairs[player - 1]
            shadow_chair = shadow_chairs[player - 1]
            public_players.append({
                "player": player,
                "public_chair": public_chair,
                "minister": rs.minister(public_chair).name,
            })
            player_secrets[str(player)] = {
                "secret_protege": shadow_chair,
                "minister": rs.minister(shadow_chair).name,
            }
        private = {
            "dispatch_deck_order": deck,
            "player_secrets": player_secrets,
        }
        first_call_player = rng.randint(1, players)
        warnings.append(
            "Double Life uses chairs 1..N as public chairs and N+1..2N as "
            "proteges, matching the current working setup."
        )
        warnings.append("Double Life is marked for human retest.")
        if any(
            rs.minister(chair).status == "provisional"
            for chair in range(1, players * 2 + 1)
        ):
            warnings.append("This deal includes provisional Minister data.")
    else:
        chairs = list(range(1, players + 1))
        rng.shuffle(chairs)
        for player, chair in enumerate(chairs, start=1):
            public_players.append({
                "player": player,
                "public_chair": chair,
                "minister": rs.minister(chair).name,
            })
        private = {"dispatch_deck_order": deck, "player_secrets": {}}
        first_call_player = rng.randint(1, players)
        if mode.status == "retest":
            warnings.append(f"{mode.name} is marked for human retest.")
        if any(rs.minister(chair).status == "provisional" for chair in chairs):
            warnings.append("This deal includes provisional Minister data.")

    return {
        "rules_version": rs.version,
        "mode": mode.id,
        "mode_status": mode.status,
        "players": players,
        "seed": actual_seed,
        "public": {
            "first_call_player": first_call_player,
            "player_seating": public_players,
            "dispatch_count": len(deck),
        },
        "facilitator_only": private,
        "warnings": warnings,
    }
