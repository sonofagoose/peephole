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

### DL-0011 · 2026-12-14 · Double Life v3.3 structural repair (Succession > #2 Shield, Ownership Self-Vote Ban, Free Shadow Powers, Active-Offices Tiebreak)
- **Context:** Truthful simulation (`double_life.py`, 5,000 games) measured `13.9%` residual early double-eliminations at 3p (`7.3%` at 4p) under `Shield > Succession`, and blind Match 1 (`seed 303101`) walked straight into that collision on Round 3 via the Shadow Self-Vote Loophole (Maya voted Dev-nominated `#5`, sweeping `#1` Knife + `#5` Shield and double-eliminating Chloe to `0L/2D`). Simultaneously, Clean Seals as Tiebreak #1 plus the 1-Seal-to-Speaker Shadow power tax froze all early Seals and all 3 Shadow powers (`0/3`).
- **Decision:** (1) Ban Phase-1 voting for **any Chair you own (Public or Secret Protege)** or nominated; (2) make **Phase-1 Succession strictly outrank `#2 Shield`** (`legal_cut_targets(..., succession_protected=...)`), mathematically guaranteeing `0.00%` pre-Flip double-eliminations in 3p and 4p; (3) make Shadow Chair powers **free once per round** (0 Seals, Trade-Only); (4) replace `most_clean_seals` as 3p Finale Tiebreak #1 with **`most_active_offices`** (total Knives + Shields earned across both Chairs, then First Victim) so tiebreaks reward active politics rather than hoarding.
- **Consequences:** Closes `OQ-005`; updates `OQ-012` and `OQ-026`. Verified exhaustively in `verification.py` and benchmarked in `benchmark.py` (`sim`), pending v3.3 blind rematch (`agent`) and human playtest (`OQ-020`).
- **Links:** [Working Rules §7.1, §8.3](rules/quorum-v3.md), [double_life.py](../src/quorum/double_life.py).

### DL-0012 · 2026-12-14 · Eliminate Final-Cut RED Dispatch dead text, empty-Rail no-ops, Snap Purge RED TBDs, and 5p Chair dead zones
- **Context:** In both 3p (Round 4) and 5p (Round 3), Phase 2 is a single round (`3L → 2L → Finale`), causing RED Dispatches referencing a "next Phase-2 round" (`04 ★ Coronation`, `05 ★ Shadow Broker`, `10 Gag Order`) to land as 100% dead text in both blind rematches. `16 No Confidence` GOLD was also a no-op on an empty Round 1 Rail, `17/18 Snap Purge` RED were `TBD`, and `4/5` Chair powers never fired in 5p Match 2 (`#5 Prosecutor` dead at 2 unprotected targets; `#4 Envoy` dead in 5p R2/Phase 2; `#3 Censor` dead on empty Rail; `#1 Whip` dead in Phase 2).
- **Decision:** Rewrote `01 RED` (Seal-steal fallback when 0 Receipts), `04 RED` (Royal Prerogative: waive Phase-2 back-to-back + `+30s` Finale rebuttal), `05 RED` (4+L cancel vote / Final-Cut Black File inspect & shred 1 card), `06 RED` (self-only Empty Suit & Broken Receipt Clean Slate / 4+L Perjury block), `10 RED` (Public Floor: no private Audiences + skip Finale solo speeches), `16 GOLD` (empty-Rail Compulsory Slate + First-Call transfer), and `17/18 RED` (Emergency Tribunal 2nd Red Cut at 4+L / halved Finale Q&A at 3L). Added live fallbacks to Chairs `#1`, `#3`, `#4`, and `#5` while preserving strict Trade-Only rules.
- **Consequences:** Closes `OQ-006`, `OQ-008`, `OQ-023`, and `OQ-025`. `quorum validate` now reports **0 unresolved `TBD` card texts**, and Gate-2 `benchmark.py` asserts `dead_dispatch_plays == 0` and active firing across all 5 Chairs.
- **Links:** [dispatches.toml](../data/v3/dispatches.toml), [ministers.toml](../data/v3/ministers.toml).

### DL-0013 · 2026-12-14 · Add ★ Cover-Up sealed burns and shift #2 Spymaster to post-draw mid-Court audit
- **Context:** Across both v3.1 blind rematches, `0/7` Investigators lied about The Black File (`0/3` in Match 2, `0/4` in Match 1) because every Cut victim immediately audited the full Black File for the Finale jury minutes later, turning honest `★` burns into a free virtue-signaling badge. Meanwhile `#2 Spymaster` sat unused all 3 rounds because pre-draw timing could not be traded during Court.
- **Decision:** Introduce **Cover-Up (`★`)** (`court.selfish_cover_up_sealed_burn = true`): playing any `★` Selfish Dispatch (`01–06`) slides its burned partner into the **Sealed Cover-Up** slot (unreadable by Parliament unless cracked by `#2 Spymaster`, `08 Open Gallery`, `15 Audit the Vault`, `#5 Prosecutor`'s 2-target fallback, or a `Broken Receipt`; otherwise revealed post-Finale). Normal plays still feed the readable Black File (preserving Cut #1's immediate Speaker read). Move `#2 Spymaster` (once per game, Trade-Only) to **post-draw during The Court** so it can inspect the card just burned — including `★` Cover-Up burns.
- **Consequences:** Gives Investigators genuine cover to play greedy `★` cards and bluff about what they buried, turns anti-corruption cards and `#2 Spymaster` into live mid-Court leverage, and requires zero extra components. Tracks `OQ-024` through Gate-3 blind validation.
- **Links:** [Working Rules §3 Beat 3](rules/quorum-v3.md), [gameplay.py](../src/quorum/gameplay.py).

### DL-0014 · 2026-12-14 · Promote First Victim live tiebreak pick when pre-cast Tiebreak Cup slip is eliminated
- **Context:** Multi-House Republic simulation (`republic.py`) exposed a 3-way Phase-1 tie edge case where the First Victim's pre-cast starred slip in the Tiebreak Cup named a candidate eliminated by the Cup (`cup_leaders` excluded `fv_slip`).
- **Decision:** Formalize `first_victim_live_pick` directly in `src/quorum/rules/ballot.py` and `data/v3/rules.toml`: if the First Victim's starred slip does not name a remaining tied leader after the Tiebreak Cup dump, the First Victim chooses directly among the remaining tied leaders.
- **Consequences:** Closes `OQ-027` cleanly across Council, Double Life, and Republic engines.
- **Links:** [Working Rules §3 Beat 2](rules/quorum-v3.md), [ballot.py](../src/quorum/rules/ballot.py).

### DL-0015 · 2026-12-14 · QUORUM v3.4 first-principles equilibrium pass (Unified Black File, Knife-Only Empty Suit, Consensual Trade-Only, Flip Seal Expiry, Double Life Per-Player Finale, Zero Dead Dispatches)
- **Context:** First-principles analysis (corroborated by the v3.3 blind matches and `make benchmark`) exposed six structural flaws that could be eliminated cleanly with fewer moving parts instead of layering patches: (1) v3.3's separate `★ Cover-Up` slot publicly tagged corrupt plays and blanked Cut #1's Black File while `05 RED` shred had zero Finale equity; (2) `#2 Shield` clearing `Empty Suit` let non-Knife Finalists dodge the `-1` penalty `31.2%` of the time; (3) Trade-Only powers lacked human consent, letting `#3 Censor` unilaterally block `4/4` Seals; (4) Gold Phase-1 omnibus Seals pre-locked Round 3 Red Court and left dead-juror Seal eligibility ambiguous; (5) Double Life's `per_chair` Finale created a `99.9%` `3–1` solo kingmaker (`0.12%` tiebreaks), unreachable `0.0%` Coup text, and Round 3 2-Chair Slate collapse; and (6) `03/04/07/11/14/16` GOLD and Chairs `#1/#4/#5` still had final-Phase-1-round dead zones.
- **Decision:** Adopt six unified, zero-redundancy rules in `data/v3/*.toml`, `design/rules/quorum-v3.md`, and the 2–20+ mode engines:
  1. **Single Unified Black File + Public 16-Card Reference Sheet:** Drop the separate `★ Cover-Up` slot (`court.black_file_opens_at_flip = true`). All Phase-1 burns stay sealed face-down until **The Quorum Flip** (when Parliament opens them together, except burns permanently buried by `#3 Censor`'s Redact); Phase-2 burns stay sealed until post-Finale unless cracked. Hand out the public 16-card Dispatch sheet before Round 1. Rewrote `05 ★ Shadow Broker` RED Final Cut to steal any Living/Dead Chair's power (even on self) OR force 1 juror to cast their Finale vote first face-up, and `01 RED` fallback to cleanly void 1 active Clean Pact Seal.
  2. **Knife-Only `Empty Suit` (`finale.empty_suit_cleared_by_shield = false`):** Only holding The Knife clears `Empty Suit`; `#2 Shield` grants Cut protection only.
  3. **Consensual Living-Human Trade-Only + Streamlined `#1–#5`:** All Trade-Only powers target a **consenting OTHER Living human player** (never self, never unrevealed Shadow Chair, never unwilling). `#3 Censor` replaces Seal-block/mute with **2-round Decree Suspend OR Redact** (buries current burn permanently); `#2 Spymaster` inspects ANY Black File card and chooses secret OR permanent public flip; `#1 Whip` grants a consenting Dead juror `+1` non-Finale Red Parliament ballot after the final Phase-1 election; `#4 Envoy` adds Finale closing rebuttal; `#5 Prosecutor` Subpoena puts Investigator under oath + `≤ 2` target lock.
  4. **Gold Seals Expire at The Flip & Living-Only (`seals.expire_at_flip = true`, `seals.living_players_only = true`):** Round 3 Red Court always opens clean; Dead Parliament members cannot give or receive Pact Seals.
  5. **Double Life (`3–4p`) Equilibrium (`modes.toml`):** Unified `no_back_to_back` Phase-1 Knife, Tiebreak Cup included in Phase-1 ownership self-vote ban, unreachable `Coup` text removed (`coup_enabled = false`), and `per_player` Finale voting (1 vote per human, including Finalists).
  6. **Final-Phase-1-Round Dispatch Triggers:** Added immediate final-Phase-1-round teeth to `03/04/07/11/16` GOLD and speaker Black File peek to `14 Whistleblower` GOLD so zero cards brick.
- **Consequences:** Closes `OQ-024`, `OQ-028`, `OQ-029`, `OQ-030`, `OQ-031`, and `OQ-032`; advances `OQ-010` (pending human validation `OQ-020`). Verified in Python (`seed=20261213`, `sim`/`verify` evidence): `61/61` tests PASS, `190,281` exhaustive proofs PASS, and `9/9` Gate-2 benchmark KPIs PASS — 3p Double Life contested Finale tiebreaks jumped `0.0012 → 0.1444` (`563` Active-Office decisions, `FV win=0.362`), 5p non-Knife Finalist Empty Suit penalty jumped `0.688 → 1.000` (dropping non-Knife Finalist win rate `0.166 → 0.153`), `0` dead Dispatches across 3p–10p, and balanced firing across all 5 Chairs (`379–590` per 1,000 games).
- **Links:** [Working Rules](rules/quorum-v3.md), [rules.toml](../data/v3/rules.toml), [modes.toml](../data/v3/modes.toml), [ministers.toml](../data/v3/ministers.toml), [dispatches.toml](../data/v3/dispatches.toml), [benchmark.py](../src/quorum/benchmark.py).
