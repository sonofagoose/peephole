"""Load and validate the canonical game data (``data/<version>/*.toml``)."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = REPO_ROOT / "data"
DEFAULT_VERSION = "v3"

VALID_STATUS = {"canonical", "provisional"}
VALID_KINDS = {"decree", "shock"}
VALID_FREQUENCY = {"once_per_round", "once_per_game"}
VALID_MODE_STATUS = {"flagship", "retest", "experimental", "concept"}


class DataError(ValueError):
    """Raised when game data is malformed or inconsistent."""


@dataclass(frozen=True)
class Minister:
    chair: int
    slug: str
    name: str
    status: str
    frequency: str
    power: str
    min_players: int = 0
    notes: str = ""


@dataclass(frozen=True)
class DispatchSide:
    kind: str
    text: str


@dataclass(frozen=True)
class Dispatch:
    id: int
    slug: str
    name: str
    selfish: bool
    status: str
    gold: DispatchSide
    red: DispatchSide
    min_players: int = 0
    notes: str = ""

    def side(self, phase: int) -> DispatchSide:
        """Phase 1 -> GOLD side, Phase 2 / Finale -> RED side."""
        return self.gold if phase == 1 else self.red


@dataclass(frozen=True)
class Mode:
    id: str
    name: str
    min_players: int
    max_players: int
    status: str
    raw: dict[str, Any] = field(default_factory=dict, compare=False, repr=False)

    def covers(self, players: int) -> bool:
        return self.min_players <= players <= self.max_players


@dataclass(frozen=True)
class Ruleset:
    version: str
    ministers: tuple[Minister, ...]
    dispatches: tuple[Dispatch, ...]
    modes: tuple[Mode, ...]
    params: dict[str, Any]

    # ---- lookups -------------------------------------------------------
    def minister(self, chair: int) -> Minister:
        for m in self.ministers:
            if m.chair == chair:
                return m
        raise KeyError(f"No Minister for chair {chair}")

    def dispatch(self, slug_or_id: str | int) -> Dispatch:
        for d in self.dispatches:
            if d.slug == slug_or_id or d.id == slug_or_id:
                return d
        raise KeyError(f"No Dispatch {slug_or_id!r}")

    def mode_for(self, players: int) -> Mode:
        for m in self.modes:
            if m.covers(players):
                return m
        raise KeyError(f"No mode covers {players} players")

    def deck_for(self, players: int) -> list[Dispatch]:
        """Dispatches that enter the deck at this headcount."""
        return [d for d in self.dispatches if players >= d.min_players]

    def param(self, dotted: str) -> Any:
        """``rs.param("finale.empty_suit_penalty")``"""
        node: Any = self.params
        for part in dotted.split("."):
            node = node[part]
        return node


def _read(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except FileNotFoundError as exc:
        raise DataError(f"Missing data file: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise DataError(f"Invalid TOML in {path}: {exc}") from exc


def load_ruleset(version: str = DEFAULT_VERSION, root: Path = DATA_ROOT) -> Ruleset:
    base = root / version
    m_raw = _read(base / "ministers.toml")
    d_raw = _read(base / "dispatches.toml")
    mode_raw = _read(base / "modes.toml")
    params = _read(base / "rules.toml")

    ministers = tuple(
        Minister(
            chair=m["chair"], slug=m["slug"], name=m["name"], status=m["status"],
            frequency=m["frequency"], power=m["power"],
            min_players=m.get("min_players", 0), notes=m.get("notes", ""),
        )
        for m in m_raw.get("minister", [])
    )
    dispatches = tuple(
        Dispatch(
            id=d["id"], slug=d["slug"], name=d["name"], selfish=d["selfish"], status=d["status"],
            gold=DispatchSide(**d["gold"]), red=DispatchSide(**d["red"]),
            min_players=d.get("min_players", 0), notes=d.get("notes", ""),
        )
        for d in d_raw.get("dispatch", [])
    )
    modes = tuple(
        Mode(id=m["id"], name=m["name"], min_players=m["min_players"],
             max_players=m["max_players"], status=m["status"], raw=m)
        for m in mode_raw.get("mode", [])
    )

    version_values = [m_raw.get("version"), d_raw.get("version"), mode_raw.get("version"), params.get("version")]
    if any(not isinstance(value, str) or not value.strip() for value in version_values):
        raise DataError("Every v3 TOML file must declare a non-empty version string")
    versions = set(version_values)
    if len(versions) != 1:
        raise DataError(f"Data files disagree on version: {sorted(map(str, versions))}")

    rs = Ruleset(version=versions.pop(), ministers=ministers, dispatches=dispatches,
                 modes=modes, params=params)
    validate(rs)
    return rs


def validate(rs: Ruleset) -> None:
    """Structural integrity checks. Raises DataError listing every problem found."""
    errors: list[str] = []

    if not isinstance(rs.version, str) or not rs.version.strip():
        errors.append("ruleset version must be a non-empty string")

    chairs = [m.chair for m in rs.ministers]
    if len(chairs) != len(set(chairs)):
        errors.append("duplicate Minister chair numbers")
    if sorted(chairs) != list(range(1, len(chairs) + 1)):
        errors.append(f"Minister chairs must be 1..N contiguous, got {sorted(chairs)}")
    minister_slugs = [m.slug for m in rs.ministers]
    if len(minister_slugs) != len(set(minister_slugs)):
        errors.append("duplicate Minister slugs")
    for m in rs.ministers:
        if not m.slug.strip() or not m.name.strip():
            errors.append(f"Minister {m.chair}: slug and name must be non-empty")
        if m.status not in VALID_STATUS:
            errors.append(f"Minister {m.chair}: bad status {m.status!r}")
        if m.frequency not in VALID_FREQUENCY:
            errors.append(f"Minister {m.chair}: bad frequency {m.frequency!r}")
        if not m.power.strip():
            errors.append(f"Minister {m.chair}: empty power text")
        if not isinstance(m.min_players, int) or m.min_players < 0:
            errors.append(f"Minister {m.chair}: min_players must be a non-negative integer")

    ids = [d.id for d in rs.dispatches]
    slugs = [d.slug for d in rs.dispatches]
    if len(ids) != len(set(ids)):
        errors.append("duplicate Dispatch ids")
    if len(slugs) != len(set(slugs)):
        errors.append("duplicate Dispatch slugs")
    for d in rs.dispatches:
        if not d.slug.strip() or not d.name.strip():
            errors.append(f"Dispatch {d.id}: slug and name must be non-empty")
        if d.status not in VALID_STATUS:
            errors.append(f"Dispatch {d.id}: bad status {d.status!r}")
        if not isinstance(d.selfish, bool):
            errors.append(f"Dispatch {d.id}: selfish must be a boolean")
        if not isinstance(d.min_players, int) or d.min_players < 0:
            errors.append(f"Dispatch {d.id}: min_players must be a non-negative integer")
        for side_name, side in (("gold", d.gold), ("red", d.red)):
            if side.kind not in VALID_KINDS:
                errors.append(f"Dispatch {d.id} {side_name}: bad kind {side.kind!r}")
            if not side.text.strip():
                errors.append(f"Dispatch {d.id} {side_name}: empty text")

    mode_ids = [m.id for m in rs.modes]
    if len(mode_ids) != len(set(mode_ids)):
        errors.append("duplicate Mode ids")
    valid_mode_ranges: list[range] = []
    for m in rs.modes:
        if not m.id.strip() or not m.name.strip():
            errors.append(f"Mode {m.id}: id and name must be non-empty")
        if m.status not in VALID_MODE_STATUS:
            errors.append(f"Mode {m.id}: bad status {m.status!r}")
        if not isinstance(m.min_players, int) or not isinstance(m.max_players, int):
            errors.append(f"Mode {m.id}: player bounds must be integers")
            continue
        if m.min_players < 2:
            errors.append(f"Mode {m.id}: min_players must be at least 2")
        if m.min_players > m.max_players:
            errors.append(f"Mode {m.id}: min_players > max_players")
        else:
            valid_mode_ranges.append(range(m.min_players, m.max_players + 1))
    covered = sorted(p for player_range in valid_mode_ranges for p in player_range)
    if len(covered) != len(set(covered)):
        errors.append("Modes overlap in player count")

    if errors:
        raise DataError("Game data invalid:\n  - " + "\n  - ".join(errors))
