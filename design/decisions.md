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

### DL-0008 · 2026-12-13 · Lock QUORUM as standalone pure political game theory; Protocol 0 optional only
- **Context:** Blind multi-agent Games 1–2 (and Game 3) showed the political loop stands without any Mole fiction; players ignored the Mole after Round 1 in Game 1 and rated Game 2 higher without it. Designer made an explicit call.
- **Decision:** The game's title is standalone **QUORUM** (closes `OQ-019`). **Protocol 0** remains strictly an optional First-Night envelope, never a core mechanic or marketing crutch (closes `OQ-014`).
- **Consequences:** All core rules, card sheets, and blind/human playtests assume pure open politics by default.
- **Links:** [Working Rules §9.1](rules/quorum-v3.md), [Open Questions](open-questions.md).

### DL-0009 · 2026-12-13 · Lock 20-player format to Two 10-Seat Houses merging at 8 over 12 days
- **Context:** Time scales with headcount; the v1 80-minute synced-gong 20p format was dropped in v2, and a single 20-seat House takes 18 days with Cut #1 waiting 9–10 days for The Flip. Designer made an explicit topology call.
- **Decision:** The 20-player format is **Two 10-Seat Houses** running in parallel (1 round = 1 real day), sharing a joint Parliament from Day 1, and merging into an **8-seat Supreme House** on Day 6 (12 days total). No gong, no speedrun.
- **Consequences:** Implemented as a real parallel-kernel engine in `src/quorum/republic.py` (generalizing cleanly across 11–30+ players). Cross-House Gallery powers and 11p/21+ details remain tracked in `OQ-016` and `OQ-022`.
- **Links:** [Working Rules §8.4](rules/quorum-v3.md), [Fractal Roadmap](fractal-roadmap.md).

### DL-0010 · 2026-12-13 · Balance 2-player Shadow Duel symmetry via Snake ABBA-AB, P1 Vault Peek, Fortify Locks, and Speaker Cascade
- **Context:** The archived v3 verifier reported 55.0% P0 win rate in prose but actually output **70.1%** (v2 was 66.8%) because Fortify wasn't implemented, `d not in backing[p]` blocked re-swinging own stolen chairs, and `seals[0] >= seals[1]` handed 11% unswung-Vault ties to P0. Designer required iterating in Python until smart-vs-smart lands cleanly between 47% and 53% across 20,000 games.
- **Decision:** Adopt four clean tabletop rules for Shadow Duel (`data/v3/modes.toml`, `src/quorum/shadow_duel.py`): (1) **Snake ABBA-AB** active order `[0, 1, 1, 0, 0, 1]`; (2) **P1 Opening Vault Peek** (komi: P1 secretly inspects 1 of 2 Vault cards at setup); (3) **Fortify Locks** (winning a bid on your own unswung Dead Chair flips its Backing card face-up to lock it permanently); (4) **Speaker Succession Cascade** tiebreak (Cut #1 → Cut #2 → ... → Clean Seals).
- **Consequences:** Verified across **20,000 games per matchup** (`seed=20261213`, `sim` evidence): `SMART vs SMART = 51.25%`, `AGGRESSIVE vs AGGRESSIVE = 49.95%`, `CONSERVATIVE vs CONSERVATIVE = 50.78%`, `BLUFF vs BLUFF = 50.96%`, `SMART vs RANDOM = 95.84%`, `RANDOM vs SMART = 4.09%`, Coup rate `2.5%`, deep fallback `0`. Mode stays `experimental` until human booth playtests validate feel.
- **Links:** [Working Rules §8.5](rules/quorum-v3.md), [Rematch & Fractal Verification Report](../research/audits/2026-12-13-v3-rematch-and-fractal-verification.md).
