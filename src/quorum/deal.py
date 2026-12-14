"""Seeded setup generation for the full 2–20+ QUORUM Identity Gradient."""

from __future__ import annotations

import random
import secrets
from typing import Any

from quorum.data import Ruleset, load_ruleset
from quorum.republic import partition_houses


def make_deal(
    players: int,
    *,
    seed: int | None = None,
    ruleset: Ruleset | None = None,
) -> dict[str, Any]:
    """Create a reproducible facilitator packet for any supported player count (2–20+).

    Separates public seating from facilitator-only secrets. Supports Shadow Duel (2p),
    Double Life (3–4p), Council (5–7p), Full Council (8–10p), and Multi-House Republic (11–20+).
    """
    rs = ruleset or load_ruleset()
    if players >= 11:
        mode = rs.mode_for(min(players, 20))
    else:
        mode = rs.mode_for(players)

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
        p1 = chairs[backing_per_player : backing_per_player * 2]
        vault = chairs[backing_per_player * 2 :]
        p1_peek = vault[0] if mode.raw.get("p1_vault_peek", True) and vault else None
        public_players = [
            {"player": 1, "label": "P0 (First Active — Snake ABBA-AB)", "public_chair": None},
            {"player": 2, "label": "P1 (Second Active + Vault Peek)", "public_chair": None},
        ]
        p2_secret: dict[str, Any] = {
            "backing_chairs": p1,
            "backing_ministers": [rs.minister(chair).name for chair in p1],
        }
        if p1_peek is not None:
            p2_secret["vault_peek_chair"] = p1_peek
            p2_secret["vault_peek_minister"] = rs.minister(p1_peek).name
        player_secrets = {
            "1": {
                "backing_chairs": p0,
                "backing_ministers": [rs.minister(chair).name for chair in p0],
            },
            "2": p2_secret,
        }
        private: dict[str, Any] = {
            "dispatch_deck_order": deck,
            "player_secrets": player_secrets,
            "vault_backing_chairs": vault,
        }
        first_call_player = 1
        warnings.append(
            "Shadow Duel uses Snake turn order (P0,P1,P1,P0 | P0,P1), P1 Vault Peek komi, and Fortify Locks."
        )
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
    elif mode.id == "republic":
        houses = partition_houses(players)
        house_names = ["North", "South", "East", "West"]
        shuffled_players = list(range(1, players + 1))
        rng.shuffle(shuffled_players)
        house_decks: dict[str, list[int]] = {}
        house_first_calls: dict[str, int] = {}
        cursor = 0
        for h_idx, template in enumerate(houses):
            h_name = house_names[h_idx] if h_idx < len(house_names) else f"House {h_idx + 1}"
            size = len(template)
            members = sorted(shuffled_players[cursor : cursor + size])
            cursor += size
            chairs = list(range(1, size + 1))
            rng.shuffle(chairs)
            for pid, chair in zip(members, chairs):
                public_players.append({
                    "player": pid,
                    "house": h_name,
                    "public_chair": chair,
                    "minister": rs.minister(chair).name,
                })
            h_deck = [card.id for card in rs.deck_for(size)]
            rng.shuffle(h_deck)
            house_decks[h_name] = h_deck
            house_first_calls[h_name] = rng.choice(members)
        public_players.sort(key=lambda row: row["player"])
        private = {
            "dispatch_deck_order": deck,
            "house_dispatch_decks": house_decks,
            "house_first_call_players": house_first_calls,
            "player_secrets": {},
        }
        first_call_player = house_first_calls[next(iter(house_first_calls))]
        warnings.append(
            f"Multi-House Republic ({len(houses)} parallel Houses, 1 round = 1 day, merging at "
            f"{4 * len(houses) if len(houses) == 2 else 3 * len(houses)} survivors)."
        )
        warnings.append(
            "Detailed cross-House Gallery rules remain open (OQ-016); review design/open-questions.md before running."
        )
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
