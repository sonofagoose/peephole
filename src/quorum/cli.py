"""Command-line tools for QUORUM design and playtest setup."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from quorum.data import DATA_ROOT, DEFAULT_VERSION, DataError, load_ruleset
from quorum.deal import make_deal
from quorum.render import (
    player_handout,
    render_cards,
    render_deal_text,
    render_player_handout,
)


def _common_data_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--version", default=DEFAULT_VERSION, help="rules data version (default: v3)")
    parser.add_argument(
        "--data-root",
        type=Path,
        default=DATA_ROOT,
        help="directory containing version subdirectories (default: repository data/)",
    )


def _load(args: argparse.Namespace):
    return load_ruleset(version=args.version, root=args.data_root)


def _validate(args: argparse.Namespace) -> int:
    rules = _load(args)
    canonical_ministers = sum(m.status == "canonical" for m in rules.ministers)
    provisional_ministers = sum(m.status == "provisional" for m in rules.ministers)
    canonical_dispatches = sum(d.status == "canonical" for d in rules.dispatches)
    provisional_dispatches = sum(d.status == "provisional" for d in rules.dispatches)
    print(f"Ruleset v{rules.version}: structurally valid")
    print(
        f"  Ministers: {len(rules.ministers)} total "
        f"({canonical_ministers} canonical, {provisional_ministers} provisional)"
    )
    print(
        f"  Dispatches: {len(rules.dispatches)} total "
        f"({canonical_dispatches} canonical, {provisional_dispatches} provisional)"
    )
    print("  Modes:")
    for mode in rules.modes:
        print(
            f"    {mode.min_players}–{mode.max_players} players: "
            f"{mode.name} [{mode.status}]"
        )

    unresolved = [
        f"Dispatch {card.id} {side_name}"
        for card in rules.dispatches
        for side_name, side in (("GOLD", card.gold), ("RED", card.red))
        if "TBD" in side.text.upper()
    ]
    if unresolved:
        print("  Unresolved card text: " + ", ".join(unresolved))
    return 0


def _cards(args: argparse.Namespace) -> int:
    rules = _load(args)
    content = render_cards(rules, args.players)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(content, end="")
    return 0


def _deal(args: argparse.Namespace) -> int:
    rules = _load(args)
    packet = make_deal(args.players, seed=args.seed, ruleset=rules)
    if args.player is not None:
        handout = player_handout(packet, args.player)
        if args.format == "json":
            print(json.dumps(handout, indent=2, sort_keys=True))
        else:
            print(render_player_handout(handout), end="")
        return 0
    if args.format == "json":
        print(json.dumps(packet, indent=2, sort_keys=True))
    else:
        print(render_deal_text(packet), end="")
    return 0


def _legacy(_: argparse.Namespace) -> int:
    root = DATA_ROOT.parent
    scripts = (
        root / "archive" / "source" / "quorum_sim.py",
        root / "archive" / "source" / "quorum_v3_verify.py",
    )
    for script in scripts:
        print(f"\n===== {script.name} (unchanged archive) =====", flush=True)
        result = subprocess.run([sys.executable, str(script)], check=False)
        if result.returncode:
            return result.returncode
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quorum",
        description="QUORUM design and playtest setup tools",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="load and structurally validate rules data")
    _common_data_args(validate)
    validate.set_defaults(handler=_validate)

    cards = subparsers.add_parser("cards", help="render cards for a player count")
    cards.add_argument("--players", type=int, default=5)
    cards.add_argument("--output", type=Path, help="write the generated sheet to this path")
    _common_data_args(cards)
    cards.set_defaults(handler=_cards)

    deal = subparsers.add_parser("deal", help="generate a facilitator setup packet")
    deal.add_argument("--players", type=int, required=True)
    deal.add_argument("--seed", type=int, help="integer seed for a reproducible deal")
    deal.add_argument("--player", type=int, help="print only this player's handout")
    deal.add_argument("--format", choices=("text", "json"), default="text")
    _common_data_args(deal)
    deal.set_defaults(handler=_deal)

    legacy = subparsers.add_parser("legacy", help="run the archived v2 and v3 simulators unchanged")
    legacy.set_defaults(handler=_legacy)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (DataError, KeyError, ValueError) as exc:
        print(f"quorum: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
