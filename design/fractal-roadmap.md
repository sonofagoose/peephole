# Fractal Scale Roadmap

This roadmap aligns implementation with the original design target: a political
game system that scales across **3–20+ players**. The 5–7 player Council is the
first implementation slice, not the end product. Human testing is required to
validate experience, but mode topology, state ownership, transition rules, and
automated integrity checks can be built before a human session.

## Intended scale map

| Headcount | Mode | Identity Gradient | Current v3.2 status | Current code |
|---:|---|---|---|---|
| 3–4 | Double Life | One public Chair and one secret Protege per player | Retest; blind rematch caught live `OQ-005` Shield vs Succession collision & `OQ-023` Final-Cut dead text | Deal tools, 3p ballot verifier, and full stateful engine (`double_life.py`) |
| 5–7 | Council | One public Chair per player | Flagship; blind rematch praised core loop & flagged `OQ-023..025` dead text; no human session yet | Deal tools, rule primitives, exhaustive verifier, stateful engine (`gameplay.py`) |
| 8–10 | Full Council | One public Chair per player with provisional roles and Snap Purge | Retest; RED Snap Purge & optional Chairs open (`OQ-006..007`) | Deal tools, card rendering, stateful engine (`gameplay.py`) |
| 11–20 | Fractal Republic | Two parallel Houses, shared Parliament from Day 1, merge at 8 survivors (12 days) | Topology locked (`DL-0009`); cross-House Gallery rules open (`OQ-016`) | Deal tools, partition verifier, stateful parallel-House engine (`republic.py`) |
| 20+ | Multi-box extension | `ceil(N/10)` parallel Houses merging into Supreme House | Product cap open (`OQ-022`); 24p = 3 Houses of 8 verified in sim | Supported in `republic.py` & verified 11–30p partitions |
| 2 | Shadow Duel | Hidden backing + P1 Vault Peek + Fortify Locks | Experimental bonus mode; symmetry solved in sim (`49.95%–51.25%` across 20k games, `DL-0010`); human test pending | Deal tools (w/ P1 Vault Peek) and stateful engine (`shadow_duel.py`) |

The source documents disagree on the Republic's operation. The v1 master design
describes parallel Chambers and a shared Living Gallery; the v3 consolidation
reduces this to two Houses that merge into eight survivors without carrying over
the full Gallery election and federal powers. Preserve that distinction until
OQ-016 is resolved; do not silently merge the two versions.

## Fractal invariants to preserve

1. Each mode is built from the same political loop: Slate, Ballot, Court, Cut.
   Larger modes may run several loops in parallel or elect across a larger
   Parliament, but those orchestration rules must be explicit.
2. A Cut changes a Chair's relationship to the game; it does not remove that
   person from play. Dead Chairs retain access to the Black File and Parliament.
3. Decrees, Seals, Receipts, Black File contents, and chair ownership persist
   through the transitions that the rules specify.
4. Scale changes the Identity Gradient and coordination structure, not the core
   political incentives by replacing absent players with bots or by relying on
   louder table talk.
5. Each time format (fast session, long session, slow burn) uses explicit
   clocks and deadlines around the same state transitions.

These are design constraints, not a claim that current v3 modes already satisfy
them.

## Implementation sequence

### 1. Shared rules kernel and Council loop (implemented)

- The 5–10 player one-Chair Council now runs from setup through Finale around
  the ballot, Cut, Flip, and Finale helpers.
- Represent Chair identity, controlling player, public/secret status, House,
  and Parliament membership separately. A player may control multiple Chairs.
- Represent rule-changing effects and persistent objects as state, not as
  informal text hidden in a mode-specific branch.
- Add replayable event histories and seeded setup so a bug can be reproduced.
- Expand tests to cover state transitions, edge cases, and data-to-engine drift.

### 2. Implement the 3–4 player Identity Gradient (implemented in `double_life.py`)

- Public Chairs and Secret Proteges are modeled as distinct Chairs owned by one
  human (`DLHuman` / `DLChair`).
- Encodes Shock Reveal, Phase-1 Succession bounce, truthful residual early
  double-elimination tracking (`13.9%` at 3p, `7.3%` at 4p — reproduced live in
  blind Match 1), Ghost Ballot ownership, Speaker promotion, per-Chair vs.
  per-Player Parliament votes, Coup evaluation, and Clean-Seal vs. First-Victim
  Finale tiebreak comparison.
- Unresolved `OQ-005` (`Shield vs. Succession` priority + Shadow self-vote loophole)
  and `OQ-012` (Clean Seal hoarding) remain open pending designer review.

### 3. Complete the 5–10 player Council range (implemented in `gameplay.py`; v3.3 card/Chair pass pending)

- 5–7 is canonical with no provisional content; blind Game 3 (`seed 503103`)
  surfaced 5p dead-text RED Dispatches (`OQ-023`), `0/3` Black File lies (`OQ-024`),
  and 5p Chair dead zones (`OQ-025`).
- Explicit 8–10 provisional roles (`OQ-007`) and RED Snap Purge text (`OQ-006`) remain open.

### 4. Build the multi-House Republic (parallel-House kernel implemented in `republic.py`)

- Core 20-player topology is locked (`DL-0009`): Two 10-Seat Houses running in
  parallel (1 round = 1 day), shared Parliament from Day 1, merging into one 8-seat
  Supreme House on Day 6 (12 days total).
- Generalizes across 11–30+ players via `partition_houses` (`ceil(N/10)` Houses),
  running concurrent instances of the shared ballot/Cut rules kernel with explicit
  convergence transitions and multi-First-Victim tiebreak.
- Cross-House Gallery powers (Federal Decree, Subpoena, Reshuffle), 11–13p edge
  tuning, and official 20+ box cap remain tracked in `OQ-016` and `OQ-022`.

### 5. Add time-scale profiles (future companion module)

- Separate game state transitions from clocks and facilitation schedules.
- Define fast, standard, and slow-burn profiles in data.
- Preserve synchronized deadlines across Houses and the shared Parliament.

## Current automated coverage

- `make test` runs 56 standard-library tests covering pure rule helpers, TOML data,
  generated card sheets, 2–20+ seeded deals, and all four stateful mode engines
  (`shadow_duel.py`, `double_life.py`, `gameplay.py`, `republic.py`).
- `make verify` exhaustively checks Council Phase-1 ballot profiles (28,712),
  Double Life 3p ballot profiles (371), Cut-protection combinations (140,768),
  and Republic 11–30p House partitions (20).
- `make simulate` runs reproducible batches across any player count from 2 to 20+.
  Heuristic policies test structural invariants and incentives, never human fun,
  teachability, or social engagement.

## Remaining design questions

- **OQ-005 & OQ-012:** Double Life `Shield vs. Succession` priority, Shadow self-vote loophole, and Clean-Seal hoarding.
- **OQ-023–025:** 5p/3p Final-Cut RED Dispatch dead text, `0/7` Black File lies (`★` Temptation tuning), and 5p Chair dead zones (`#5 Prosecutor`, `#4 Envoy`, `#2 Spymaster`).
- **OQ-006–007:** Full Council RED Snap Purge effects and optional Chairs 8–10.
- **OQ-016 & OQ-022:** Cross-House Gallery powers and official 20+ topology cap.
- **OQ-020:** Human playtests remain necessary for fun, pacing, teachability,
  engagement, and whether groups want to play again.
