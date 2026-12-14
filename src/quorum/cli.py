"""Command-line tools for QUORUM design, playtest setup, and 2–20+ simulation."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from quorum.benchmark import render_benchmark_summary, run_benchmark
from quorum.data import DATA_ROOT, DEFAULT_VERSION, DataError, load_ruleset
from quorum.deal import make_deal
from quorum.double_life import simulate_double_life, simulate_double_life_game
from quorum.gameplay import simulate_council_game
from quorum.render import (
    player_handout,
    render_cards,
    render_deal_text,
    render_player_handout,
)
from quorum.republic import simulate_republic, simulate_republic_game
from quorum.shadow_duel import simulate_shadow_duel, simulate_shadow_duel_game
from quorum.simulation import simulate_council
from quorum.verification import verify_core_rules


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


def _verify(_: argparse.Namespace) -> int:
    counts = verify_core_rules()
    print("Core fractal invariant check passed.")
    print(f"  Council Phase-1 slates checked:      {counts['phase1_slates']:,}")
    print(f"  Council Phase-1 vote profiles:       {counts['phase1_vote_profiles']:,}")
    print(f"  Double Life 3p ballot profiles:      {counts['double_life_ballot_profiles']:,}")
    print(f"  Double Life Succession Cut proofs:   {counts['double_life_succession_cut_profiles']:,}")
    print(f"  Cut protection profiles checked:     {counts['cut_protection_profiles']:,}")
    print(f"  Republic 11–30p House partitions:    {counts['republic_partitions']:,}")
    print("  Scope: ballot/cut/partition invariants only; no strategy, balance, or human evidence.")
    return 0


def _benchmark(args: argparse.Namespace) -> int:
    rules = _load(args)
    report = run_benchmark(seed=args.seed, ruleset=rules, quick=args.quick)
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_benchmark_summary(report), end="")
    return 0 if report["all_passed"] else 1


def _simulate(args: argparse.Namespace) -> int:
    rules = _load(args)
    players = args.players
    if args.trace and args.games != 1:
        raise ValueError("--trace requires --games 1")

    if players == 2:
        p0 = (args.p0_policy or args.policy or "SMART").upper()
        p1 = (args.p1_policy or args.policy or "SMART").upper()
        if args.trace:
            result = simulate_shadow_duel_game(p0_policy=p0, p1_policy=p1, seed=args.seed, ruleset=rules)
        else:
            result = simulate_shadow_duel(games=args.games, seed=args.seed, p0_policy=p0, p1_policy=p1, ruleset=rules)
    elif players in (3, 4):
        pol = args.policy or "smart"
        if args.trace:
            result = simulate_double_life_game(
                players, seed=args.seed, ruleset=rules, policy=pol,
                finale_tiebreak=args.finale_tiebreak,
                parliament_vote_mode=args.parliament_vote_mode,
            )
        else:
            result = simulate_double_life(
                players, games=args.games, seed=args.seed, ruleset=rules, policy=pol,
                finale_tiebreak=args.finale_tiebreak,
                parliament_vote_mode=args.parliament_vote_mode,
            )
    elif 5 <= players <= 10:
        pol = args.policy or "random"
        if args.trace:
            result = simulate_council_game(
                players, seed=args.seed, policy=pol, jury_style=args.jury_style, ruleset=rules
            )
        else:
            result = simulate_council(
                players, games=args.games, seed=args.seed, policy=pol,
                jury_style=args.jury_style, ruleset=rules,
            )
    elif players >= 11:
        pol = args.policy or "archetype_mix"
        if args.trace:
            result = simulate_republic_game(
                players, seed=args.seed, ruleset=rules, policy=pol,
                houses=args.houses, bloc_placement=args.bloc_placement,
            )
        else:
            result = simulate_republic(
                players, games=args.games, seed=args.seed, ruleset=rules, policy=pol,
                houses=args.houses, bloc_placement=args.bloc_placement,
            )
    else:
        raise ValueError(f"Unsupported player count: {players}")

    print(json.dumps(result, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quorum",
        description="QUORUM design, playtest setup, and 2–20+ simulation tools",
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

    deal = subparsers.add_parser("deal", help="generate a facilitator setup packet (2–20+ players)")
    deal.add_argument("--players", type=int, required=True)
    deal.add_argument("--seed", type=int, help="integer seed for a reproducible deal")
    deal.add_argument("--player", type=int, help="print only this player's handout")
    deal.add_argument("--format", choices=("text", "json"), default="text")
    _common_data_args(deal)
    deal.set_defaults(handler=_deal)

    legacy = subparsers.add_parser("legacy", help="run the archived v2 and v3 simulators unchanged")
    legacy.set_defaults(handler=_legacy)

    verify = subparsers.add_parser("verify", help="exhaustively check core fractal rule invariants")
    verify.set_defaults(handler=_verify)

    simulate = subparsers.add_parser(
        "simulate", help="simulate any QUORUM mode across 2–20+ players"
    )
    simulate.add_argument("--players", type=int, default=5)
    simulate.add_argument("--games", type=int, default=1_000)
    simulate.add_argument("--seed", type=int, help="integer seed for a reproducible run")
    simulate.add_argument("--policy", default=None, help="mode-appropriate policy (e.g. random, archetype_mix, smart, SMART)")
    simulate.add_argument("--jury-style", choices=("mixed", "strategic", "bitter"), default="mixed")
    simulate.add_argument("--p0-policy", default=None, help="2p Shadow Duel P0 policy")
    simulate.add_argument("--p1-policy", default=None, help="2p Shadow Duel P1 policy")
    simulate.add_argument(
        "--finale-tiebreak",
        choices=("activity_then_fv", "clean_seals_then_fv", "first_victim"),
        default=None,
    )
    simulate.add_argument("--parliament-vote-mode", choices=("per_chair", "per_player"), default="per_chair")
    simulate.add_argument("--houses", type=int, default=None, help="Republic parallel House count")
    simulate.add_argument("--bloc-placement", choices=("same_house", "split_houses"), default="same_house")
    simulate.add_argument("--trace", action="store_true", help="include one game's event trace; requires --games 1")
    _common_data_args(simulate)
    simulate.set_defaults(handler=_simulate)

    bench = subparsers.add_parser(
        "benchmark", help="run the Gate-2 A/B simulation benchmark across 2–20p"
    )
    bench.add_argument("--seed", type=int, default=20261213, help="deterministic benchmark seed")
    bench.add_argument("--quick", action="store_true", help="reduced sample counts for fast CI smoke runs")
    bench.add_argument("--format", choices=("text", "json"), default="text")
    _common_data_args(bench)
    bench.set_defaults(handler=_benchmark)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (DataError, KeyError, RuntimeError, ValueError) as exc:
        print(f"quorum: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
