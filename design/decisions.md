# Design Decision Log

Append-only record of **why** the rules are the way they are. One entry per decision, newest at the bottom.
Format: `DL-NNNN · date · title`, then Context → Decision → Consequences → Links.
Rules changes must cite a DL entry in [`changelog.md`](changelog.md).

---

### DL-0001 · 2026-12-13 · Adopt v3.0 as the canonical baseline
- **Context:** Three rule generations exist: the v1 Master Doc, the v2 Playtest Kit, and the v3 Patch (a diff on top of v2).
- **Decision:** v3.0 (v2 base + v3 overrides) is canonical. It is consolidated into
  [`rules/quorum-v3.md`](rules/quorum-v3.md) with data in `data/v3/`. v1 and v2 are archived as history. v1 stays the reference for tone, lore and playthrough scripts.
- **Consequences:** Ambiguities created by merging a patch onto a kit are logged as OQ-001…OQ-009, each with a *working ruling* so a playtest can run today.
- **Links:** [archive/README.md](../archive/README.md)

### DL-0002 · 2026-12-13 · Tabletop-first; digital companion later
- **Context:** The 6-Day Slow Burn and the week-long Republic imply a web companion. The core product is a boxed tabletop game.
- **Decision:** The repo is organized around the tabletop rules, card data and playtest tooling. The Python engine exists to *simulate and validate* rules, not to ship a digital game. A companion app becomes its own module later.
- **Consequences:** Engine code stays pure (no UI), deterministic (seeded) and data-driven, so a future app can reuse the data and logic.

### DL-0003 · 2026-12-13 · Data files are the single source of truth for cards and numbers
- **Context:** Card text and constants drifted across the v1/v2/v3 docs and the sims (e.g. Spymaster is #7 in v1 and #2 in v2; deck numbering changed every version).
- **Decision:** Minister/Dispatch text and every tunable number live in `data/v3/*.toml` (standard-library TOML reader, no runtime dependencies). The rulebook references the data; print sheets are generated (`make cards`); the CLI loads the data and checks its structure.
- **Consequences:** A rules change edits data first, then prose. See [the rules-change workflow](workflows/rules-change.md).

### DL-0004 · 2026-12-13 · Treat v3 sim claims as unvalidated
- **Context:** The audit found the v3 verifier's key claims are toy models, a hard-wired stat, or contradicted by its own output (2p bias 70.1%, not 55.0%).
- **Decision:** v3 patches stay adopted as design intent, but no v3 number is quoted as evidence until a faithful engine re-measures it or humans confirm it.
- **Links:** [research/audits/2026-12-13-legacy-sim-audit.md](../research/audits/2026-12-13-legacy-sim-audit.md)

### DL-0005 · 2026-12-13 · Keep the first project tools standard-library only
- **Context:** The working data is hand-edited and the project should be usable
  without installing runtime dependencies.
- **Decision:** Use the standard-library TOML reader and a small CLI for data
  validation, facilitator deals, and generated card sheets.
- **Consequences:** The CLI targets a source checkout or editable install; the
  project does not yet package a standalone wheel with its external TOML data.

### DL-0006 · 2026-12-13 · Keep the 3–20+ fractal target as the product north star
- **Context:** The original master design is a self-similar political game for
  3–20+ players. The v2/v3 consolidation names 5–7 player Council as the
  flagship, while the current 11–20 player Republic remains a concept.
- **Decision:** Treat the Council as the first implementation and validation
  slice, not as a narrowing of the product to 5–7 players. The 3–20+ Identity
  Gradient and the shared Parliament remain the architecture target. Shadow
  Duel stays an experimental side mode outside that target.
- **Consequences:** Track shared state and the multi-House federation explicitly
  in the [fractal scale roadmap](fractal-roadmap.md). Automated checks can
  establish structural correctness; human sessions still determine whether
  the experience works.
- **Links:** [Vision](vision.md), [OQ-016 and OQ-022](open-questions.md).

### DL-0007 · 2026-12-13 · Prevent election effects from locking the game
- **Context:** Seeded 7-player runs found a state where Blackmail banned the
  only remaining Knife-eligible chair. Stacked Phase-2 Receipt vetoes could
  also remove every candidate after the no-back-to-back exclusion. Full
  Council traces found Snap Purge can trigger after all remaining Chairs have
  already held the Phase-1 Knife.
- **Decision:** A Blackmail Slate ban expires if it would leave no legal
  Phase-1 candidate. A Phase-2 Receipt veto cannot remove the last eligible
  candidate. Snap Purge skips its forced ballot when no Knife-eligible chair
  remains; the once-per-Chair limit stays in force.
- **Consequences:** The election loop remains live, and each skipped or blocked
  effect is recorded in the trace. This is a narrow v3.1 rules clarification.
- **Links:** [Working Rules §7.2](rules/quorum-v3.md), [Changelog](changelog.md).
