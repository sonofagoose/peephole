"""Markdown renderers for facilitator materials generated from canonical data."""

from __future__ import annotations

from typing import Any

from quorum.data import Ruleset


def _cell(value: str) -> str:
    return value.replace("|", r"\|").replace("\r\n", "<br>").replace("\n", "<br>")


def render_cards(ruleset: Ruleset, players: int) -> str:
    """Render the available Ministers and Dispatches for a player count."""
    mode = ruleset.mode_for(players)
    if mode.id == "double_life":
        chair_count = players * 2
    elif mode.id == "shadow_duel":
        chair_count = int(mode.raw["chairs"])
    elif mode.id == "republic":
        chair_count = 10
    else:
        chair_count = players

    ministers = [m for m in ruleset.ministers if m.chair <= chair_count]
    dispatches = ruleset.deck_for(players)

    lines = [
        f"# QUORUM v{ruleset.version} — {players}-Player Cards",
        "",
        f"> Generated from data/v{ruleset.version.split('.')[0]}/. "
        f"Mode: {mode.name} ({mode.status}).",
        "> Rebuild with make cards PLAYERS=" + str(players) + ".",
        "",
        "## Ministers",
        "",
        "| Chair | Minister | Status | Frequency | Power |",
        "|---:|---|---|---|---|",
    ]
    for minister in ministers:
        lines.append(
            f"| {minister.chair} | {_cell(minister.name)} | {minister.status} | "
            f"{minister.frequency.replace('_', ' ')} | {_cell(minister.power)} |"
        )

    lines.extend([
        "",
        "## Dispatches",
        "",
        "| ID | Dispatch | Status | GOLD | RED |",
        "|---:|---|---|---|---|",
    ])
    for card in dispatches:
        gold = f"{card.gold.kind.title()}: {card.gold.text}"
        red = f"{card.red.kind.title()}: {card.red.text}"
        status = card.status
        if "TBD" in card.gold.text.upper() or "TBD" in card.red.text.upper():
            status += " — unresolved text"
        lines.append(
            f"| {card.id:02d} | {_cell(card.name)} | {status} | "
            f"{_cell(gold)} | {_cell(red)} |"
        )

    lines.extend([
        "",
        "## Use notes & Table Quick Reminders",
        "",
        f"- Mode status: **{mode.status}**.",
        f"- Dispatches in this deal: **{len(dispatches)}**.",
        "- **Unified Black File:** All Phase-1 burns stay sealed face-down until **The Quorum Flip** (when Parliament opens them together, except burns Redacted by `#3 Censor`). Phase-2 burns stay sealed until post-Finale unless cracked. Keep this 16-card sheet visible to all players.",
        "- **Trade-Only Powers:** Always target a **consenting OTHER Living human player** (never yourself, never an unrevealed Shadow Chair, never an unwilling target).",
        "- **Pact Seals:** Living players only; max **1** Seal-backed pact per Investigator per Court. Honored Seals return clean; all Gold Phase-1 Seals expire and return clean at **The Quorum Flip**.",
        "- **Empty Suit:** Only holding **The Knife** clears `Empty Suit` (`-1` Finale vote if you never held the Knife). `#2 Shield` grants Cut protection only.",
        "- **Phase-1 Ties:** Round 1 uses a 30s runoff then earliest First-Call declarer. Round 2+ uses the Parliament Tiebreak Cup, then First Victim's starred slip (or live pick if eliminated).",
        "- Provisional cards are marked in the table; review linked open questions before printing for a human session.",
        "- This is a data-derived reference sheet, not a substitute for the rulebook.",
        "",
    ])
    return "\n".join(lines)


def render_deal_text(deal: dict[str, Any]) -> str:
    """Format a deal packet and make its private sections conspicuous."""
    public = deal["public"]
    lines = [
        f"QUORUM setup — {deal['mode']} ({deal['mode_status']})",
        f"Players: {deal['players']} | Rules: v{deal['rules_version']} | Seed: {deal['seed']}",
        f"First-Call / active player: {public['first_call_player']}",
        f"Dispatches: {public['dispatch_count']}",
        "",
        "PUBLIC SEATING",
    ]
    for row in public["player_seating"]:
        if row.get("public_chair") is None:
            lines.append(f"  {row['label']}")
        elif row.get("house"):
            lines.append(
                f"  Player {row['player']} [{row['house']}]: Chair {row['public_chair']} — {row['minister']}"
            )
        else:
            lines.append(
                f"  Player {row['player']}: Chair {row['public_chair']} — {row['minister']}"
            )

    lines.extend(["", "FACILITATOR ONLY — SEPARATE PRIVATE HANDOUTS BEFORE SHARING"])
    private = deal["facilitator_only"]
    for player, data in private["player_secrets"].items():
        lines.append(f"  Player {player}: {data}")
    if "vault_backing_chairs" in private:
        lines.append(f"  Vault backing: {private['vault_backing_chairs']}")
    lines.append(f"  Dispatch deck order: {private['dispatch_deck_order']}")

    if deal["warnings"]:
        lines.extend(["", "NOTES"])
        lines.extend(f"  - {warning}" for warning in deal["warnings"])
    lines.append("")
    return "\n".join(lines)


def player_handout(deal: dict[str, Any], player: int) -> dict[str, Any]:
    """Return only one player's assignment, never the full facilitator packet."""
    row = next(
        (entry for entry in deal["public"]["player_seating"] if entry["player"] == player),
        None,
    )
    if row is None:
        raise ValueError(f"Player must be between 1 and {deal['players']}")
    return {
        "rules_version": deal["rules_version"],
        "mode": deal["mode"],
        "seed": deal["seed"],
        "player": player,
        "public_assignment": row,
        "private_assignment": deal["facilitator_only"]["player_secrets"].get(str(player), {}),
    }


def render_player_handout(handout: dict[str, Any]) -> str:
    """Render a single player's public role and private information."""
    assignment = handout["public_assignment"]
    lines = [
        f"QUORUM player handout — Player {handout['player']}",
        f"Mode: {handout['mode']} | Rules: v{handout['rules_version']} | Seed: {handout['seed']}",
    ]
    if assignment.get("house"):
        lines.append(f"House: {assignment['house']}")
    if assignment.get("public_chair") is not None:
        lines.append(
            f"Public Chair: {assignment['public_chair']} — {assignment.get('minister', 'Minister')}"
        )
    elif assignment.get("label"):
        lines.append(f"Player label: {assignment['label']}")

    secret = handout["private_assignment"]
    if "secret_protege" in secret:
        lines.append(
            f"Secret Protege: Chair {secret['secret_protege']} — {secret.get('minister', 'Minister')}"
        )
    if "backing_chairs" in secret:
        backing = [
            f"{chair} — {minister}"
            for chair, minister in zip(
                secret["backing_chairs"], secret.get("backing_ministers", [])
            )
        ]
        lines.append("Your backing: " + ", ".join(backing))
    if "vault_peek_chair" in secret:
        lines.append(
            f"Opening Vault Peek (P1 komi): Chair {secret['vault_peek_chair']} — {secret['vault_peek_minister']} is in The Vault"
        )
    if not secret:
        lines.append("No private assignment.")
    lines.append("")
    lines.append("QUICK REMINDERS")
    lines.append("  - Unified Black File: Phase-1 burns stay sealed until The Quorum Flip (except Censor Redactions); Phase-2 burns stay sealed until post-Finale unless cracked.")
    lines.append("  - Trade-Only Powers: target a consenting OTHER Living human player (never yourself, never an unrevealed Shadow Chair, never unwilling).")
    lines.append("  - Pact Seals: Living players only; max 1 per Investigator per Court; Gold Phase-1 Seals expire and return clean at The Quorum Flip.")
    lines.append("  - Empty Suit: ONLY holding The Knife clears Empty Suit (-1 Finale vote if never held).")
    lines.append("  - Phase-1 ties: R1 = 30s runoff -> earliest declarer; R2+ = Tiebreak Cup -> First Victim starred slip (or live pick).")
    if handout["mode"] == "double_life":
        lines.append("  - Double Life Phase 1: NEVER vote for ANY Chair you own (Public or Secret Protege) or nominated — including Tiebreak Cup. Unified No Back-to-Back Knife. Shadow powers are FREE once/round (Trade-Only).")
        lines.append("  - Double Life Succession & Finale: before The Flip, 1-dead players cannot lose their 2nd Chair (Succession outranks #2 Shield). Finale is 1 vote per human (including Finalists); ties break by Active Offices, then First Victim.")
    lines.append("Keep any secret information on this handout private.")
    lines.append("")
    return "\n".join(lines)
