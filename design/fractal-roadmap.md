# Fractal Scale Roadmap

This roadmap aligns implementation with the original design target: a political
game system that scales across **3–20+ players**. The 5–7 player Council is the
first implementation slice, not the end product. Human testing is required to
validate experience, but mode topology, state ownership, transition rules, and
automated integrity checks can be built before a human session.

## Intended scale map

| Headcount | Mode | Identity Gradient | Current v3 status | Current code |
|---:|---|---|---|---|
| 3–4 | Double Life | One public Chair and one secret Protege per player | Retest; succession edge cases remain open | Seeded deal generation only |
| 5–7 | Council | One public Chair per player | Flagship; no human session yet | Deal tools, rule primitives, seeded stateful game loop |
| 8–10 | Full Council | One public Chair per player with provisional roles and Snap Purge | Retest; some role/card text unresolved | Seeded deal, card rendering, and stateful game loop |
| 11–20 | Fractal Republic | Parallel Houses, shared Parliament, then convergence | Concept; detailed rules are incomplete in the v3 consolidation | Deal generation intentionally refuses this mode |
| 20+ | Multi-box extension | Additional Houses and/or Parliaments | Not specified well enough to implement | No support |
| 2 | Shadow Duel | Hidden backing | Experimental side mode, outside the 3–20+ target | Seeded deal generation only |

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

### 2. Implement the 3–4 player Identity Gradient

- Model public Chairs and secret Proteges as separate Chairs owned by one
  player.
- Encode Shock Reveal, succession bounce, Ghost Ballot ownership, Speaker
  promotion, per-Chair Parliament votes, and Coup evaluation.
- Keep unresolved succession and exposed-Protege behavior identified in OQ-005
  until there is a source-backed ruling.

### 3. Complete the 5–10 player Council range

- Make 5–7 the canonical baseline with no provisional content in its default
  setup.
- Add explicit 8–10 role and Snap Purge rules, including both RED effects.
- Check that the transition system remains valid at every supported count from
  5 through 10.

### 4. Build the multi-House Republic

- Specify chamber sizes and assignment for every supported total, especially
  11–13 players.
- Define whether each House elects its own Speaker, how the shared Gallery
  chooses a Speaker, how federal powers affect independent House state, and how
  cross-House movement works.
- Define double-cut rounds, convergence conditions, the joint Parliament's
  voting weight, and the multi-First-Victim Finale tie.
- Make chamber count configurable so “20+” has a precise meaning. Decide
  whether it means more than two boxes, larger Houses, or a fixed maximum.
- Test the Republic as concurrent instances of the shared loop plus explicit
  federation transitions. Do not simulate it as a flat 20-player Council.

### 5. Add time-scale profiles

- Separate game state transitions from clocks and facilitation schedules.
- Define fast, standard, and slow-burn profiles in data.
- Preserve synchronized deadlines across Houses and the shared Parliament.

## Current automated coverage

- `make test` checks the current pure rule helpers, data, generated materials,
  and seeded setup packets.
- `make verify` exhaustively checks Council Phase-1 ballot profiles for 5–7
  players and modeled Cut-protection combinations for 3–7 Living Chairs.
- `make simulate` runs the stateful v3 one-Chair Council loop for 5–10 players,
  including Dispatch and Minister state effects, Ghost Ballots, Seals, Perjury,
  receipts, and Snap Purge. It supports random and hand-coded archetype policies
  and reports outcomes by archetype. It models discrete choices, not open-ended
  table talk or human strategy; its event rates are not evidence of balance or
  human experience.
- None of these checks validates Double Life, the completeness of 8–10 player
  content, Republic federation, time-scale facilitation, fun, teachability, or
  social engagement.

## Remaining design questions

- **OQ-005:** Double Life succession and ownership edge cases.
- **OQ-006–007:** Full Council RED Snap Purge effects and optional Chairs.
- **OQ-016:** Reconcile the Republic in v1 with the thinner v3 concept and
  specify its chamber, Gallery, merge, and clock rules.
- **OQ-022:** Define the supported maximum and box/chamber topology for
  “20+ players.”
- **OQ-020:** Human playtests remain necessary for fun, pacing, teachability,
  engagement, and whether groups want to play again.
