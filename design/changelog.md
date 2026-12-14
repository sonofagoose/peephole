# Project and Rules Changelog

This file records project setup and rules changes. Rules changes cite a decision
(`DL-xxxx`); repository setup entries are labeled separately.
Bump the minor version (3.1, 3.2…) for any rules change that affects play; bump
`version` in `data/v3/*.toml` to match.

## v3.4: First-principles equilibrium pass & zero-redundancy cleanup (2026-12-14, DL-0015)
- **Unified Black File & public 16-card reference sheet (`DL-0015`, closes `OQ-024`, `OQ-030`):** Removed the separate `★ Cover-Up` slot in favor of one unified Black File sealed throughout Phase 1 and opened together by Parliament at **The Quorum Flip** (except burns permanently buried by `#3 Censor`'s Redact); Phase-2 burns remain sealed until post-Finale unless cracked. Rewrote `05 RED` Final Cut (steal any Living/Dead Chair power — even on self — OR force 1 juror to cast their Finale vote first face-up) and `01 RED` fallback (cleanly void 1 active Clean Pact Seal).
- **Knife-only `Empty Suit` (`DL-0015`, updates `OQ-010`):** Only holding The Knife clears `Empty Suit` (`#2 Shield` grants Cut protection only), lifting non-Knife Finalist Empty Suit enforcement from `68.8% → 100.0%` and cutting non-Knife Finalist wins (`16.6% → 15.3%`, 1,000 paired 5p `sim` runs).
- **Consensual Living-human Trade-Only & streamlined `#1–#5` (`DL-0015`, closes `OQ-028`, `OQ-031`):** All Trade-Only powers require a consenting OTHER Living human player. Replaced `#3 Censor`'s Seal-block exploit with **2-round Decree Suspend OR burn Redact**; `#2 Spymaster` inspects any Black File card with optional permanent public flip; `#1 Whip` grants a consenting Dead juror `+1` non-Finale Red Parliament ballot after the final Phase-1 election; `#4 Envoy` adds Finale rebuttal; `#5 Prosecutor` Subpoena puts Investigator under oath + `≤ 2` target lock.
- **Flip Seal expiration & Living-only Seals (`DL-0015`, closes `OQ-032`):** Gold Phase-1 Pact Seals automatically expire and return clean at The Quorum Flip; Dead Parliament jurors cannot give or hold Pact Seals.
- **Double Life (`3–4p`) equilibrium (`DL-0015`, closes `OQ-029`):** Unified `no_back_to_back` Phase-1 Knife, Tiebreak Cup included in Phase-1 self-vote ban, unreachable `Coup` text removed (`0.0%`), and `per_player` Finale voting — lifting 3p contested tiebreaks from `0.12% → 14.44%` (`563` Active-Office decisions, `FV win=36.2%` across 5,000 `sim` games).
- **Final-Phase-1-round Dispatch triggers (`DL-0015`, closes `OQ-031`):** Added final-Phase-1-round triggers on `03/04/07/11/16` GOLD and speaker Black File peek on `14` GOLD (`0` dead Dispatches across 3p–10p).
- **Verification:** `make cards && make validate && make test && make verify && make benchmark` all green (`61/61` tests, `190,281` exhaustive proofs, `9/9` Gate-2 KPIs PASS, `seed=20261213`).

## v3.3: Blind-rematch structural fixes & Gate-2 A/B benchmark (2026-12-14, DL-0011..DL-0014)
- **Double Life structural repair (`DL-0011`, closes `OQ-005`):** Enforced Phase-1 ownership self-vote ban (cannot vote for Public Chair, Secret Protege, or nominated Shadow Chair), promoted `Phase-1 Succession > #2 Shield` in `cut.py` (mathematically eliminating all pre-Flip double-eliminations across 3p & 4p), removed the 1-Seal Shadow power tax (now free once per round), and replaced Clean-Seal hoarding tiebreak with Active Offices (`most_active_offices`, then `first_victim`). Fixed human-consistency Finale voting in `double_life.py`.
- **Zero dead-text Dispatches & 5p Chair dead zones (`DL-0012`, closes `OQ-006`, `OQ-008`, `OQ-023`, `OQ-025`):** Rewrote RED sides of `01`, `04`, `05`, `06`, `10`, added empty-Rail Compulsory Slate fallback to `16 GOLD`, and defined `17/18 Snap Purge` RED (*Emergency Tribunal*), removing all `TBD` texts. Added live fallbacks to Chairs `#1 Whip`, `#3 Censor`, `#4 Envoy`, and `#5 Prosecutor`.
- **`★` Cover-Up & post-draw `#2 Spymaster` (`DL-0013`):** Playing a `★` Selfish Dispatch (`01–06`) slides its burned partner into a Sealed Cover-Up slot unreadable by Parliament unless cracked by `#2 Spymaster` (shifted to post-draw mid-Court audit), `08 Open Gallery`, `15 Audit the Vault`, `#5 Prosecutor`'s 2-target fallback, or a `Broken Receipt`.
- **Tiebreak Cup live fallback (`DL-0014`, closes `OQ-027`):** Formalized `first_victim_live_pick` in `ballot.py` across all engines.
- **Verification & handouts:** Expanded `verify_core_rules()` with exhaustive 3p/4p Double Life Succession Cut & ownership self-vote proofs, added unified Gate-2 `make benchmark` (`src/quorum/benchmark.py`), and added concise table quick-reminders to generated card sheets and player handouts (`render.py`).

## v3.2: Designer locks, balanced 2p symmetry, and full 2–20+ fractal engine (2026-12-13, DL-0008..DL-0010)
- **Designer locks (`DL-0008`, `DL-0009`):** Locked QUORUM as standalone pure political game theory with Protocol 0 strictly optional (closing `OQ-014`, `OQ-019`), and locked 20p Republic to Two 10-Seat Houses merging at 8 survivors over 12 days.
- **Shadow Duel symmetry solved (`DL-0010`):** Added Snake `ABBA-AB` turn order `[0, 1, 1, 0, 0, 1]`, P1 Opening Vault Peek komi, Fortify Locks on own Dead Chairs, and Speaker Succession Cascade tiebreak — verified `49.95%–51.25%` P0 across 20,000 games/policy in `src/quorum/shadow_duel.py`.
- **Full 2–20+ fractal engine & CLI:** Built `src/quorum/shadow_duel.py` (2p), `src/quorum/double_life.py` (3–4p with truthful Succession/fallback tracking and Clean-Seal tiebreak comparison), `src/quorum/republic.py` (11–30+p parallel-House kernel), upgraded `src/quorum/gameplay.py` (reshuffle guard, multi-round pacts activating `executive_privilege`, consistent First Victim Finale vote, configurable jury styles, and bounded unique-card Black File exposure metric), expanded `make verify` & `make deal` (2–20+p), and added workspace skills in `.agents/skills/`.
- **Blind v3.1 rematches (`agent` evidence):** Ran complete unscripted blind multi-agent rematches at 3p Double Life (`seed 303101`) and 5p Council Game 3 (`seed 503103`) with full verbatim transcripts. Logged critical newly verified failures (`OQ-023..027` + live reproduction of `OQ-005`) without prematurely mutating base rules before designer review.

## Repository bootstrap (2026-12-13, DL-0005)

- Archived the six supplied source documents and scripts with import checksums.
- Consolidated the v2 playtest kit and v3 patch into a working v3 rulebook, data
  files, and an open-question backlog.
- Added a standard-library CLI for structural data validation, seeded facilitator
  deals, card-sheet generation, and running legacy simulations.
- Added project instructions, repeatable rules-change and playtest-debrief
  workflows, and human session templates.

## Engineering and scale update (2026-12-13, DL-0006)

- Added pure ballot, Cut, Flip, and Finale helpers; standard-library unit tests;
  an exhaustive Council invariant checker; and a stateful 5–10 player one-Chair
  Council loop from setup through Finale. The loop handles Dispatches, Ministers,
  Ghost Ballots, Seals, Perjury, receipts, and Snap Purge. `random` and
  `archetype_mix` policies expose reproducible scenarios and per-archetype outcomes.
- Reframed the vision and added a scale roadmap: the 5–7 Council is the first
  build slice of the original 3–20+ target. Double Life and the multi-House
  Republic remain implementation gaps; human playtests remain necessary for
  experience claims.
- The simulator models discrete game state and hand-coded choices, not open-ended
  table talk, human strategy, balance, or experience. Double Life, Shadow Duel,
  and Republic still need their own mode adapters; unresolved Snap Purge RED text
  is logged as an explicit no-op.

## v3.1: Election lockout clarification (2026-12-13, DL-0007)
- Expire a Blackmail Slate ban when it would remove the only Phase-1 Knife
  candidate; prevent a Phase-2 Receipt from vetoing the final eligible chair;
  skip a Snap Purge forced ballot when no Knife-eligible chair remains.
- Shuffle the Dispatch deck from the supplied game seed. The earlier Council
  simulation used ID order, which made Snap Purge appear in every 8–10 player
  game's opening draw; those earlier Full Council rates are invalid.
- Add tests for deck shuffling, election safety rules, and the Snap Purge edge.

## v3.0: Consolidated working baseline (2026-12-13, DL-0001)
The v2 kit with the v3 Surgical Patch applied, merged into one document ([rules/quorum-v3.md](rules/quorum-v3.md)).
- **No self-voting** on Phase-1 ballots (including Shadow Chairs you nominated).
- **First-Call Token** for rotating Slate declarations; **3-run cap removed**.
- **Max 1 Pact Seal accepted per Investigator per Court.**
- **The Knife Always Cuts** yield order (see OQ-002).
- **Broken Receipt weapon:** strip Shield / veto P2 Knife eligibility / force reveal both draws.
- **2-Dead Phase-2 split** is broken by the excluded previous Investigator.
- **Double Life:** Phase-1 Succession, no Ghost stacking, 3p Clean-Seal finale tiebreak.
- **Shadow Duel:** simultaneous blind Audience bids, Fortify, symmetric Phase 2 (P1 R5 / P0 R6).
- **Whip** limited to Living Phase-1 ballots.
- **Ministers:** Spymaster once per game; Envoy rewritten (Slate swap / Shield tiebreak); Prosecutor becomes a binding lock.
- **Dispatches:** new 16-card **dual-mode** deck (GOLD/RED sides) with **6 Selfish Temptation** cards.
- **12–20+:** two 10-seat Houses merging at 8 (concept).

## v2.0: Playtest Kit
- Title becomes standalone **QUORUM**. Teach cut to 5 minutes (Leaks, Subpoenas, Law Tiles, legacy parked).
- **7 Ministers**: cut the Archivist & Warden peeks, leaving one peeker (Spymaster, now #2).
- **16 Dispatches** (Snap Purge only at 8–10p). Precedent Rail cap 4 → 3.
- **Court timer never pauses.** Perjury moves to a 15s **Gavel Call** after the Cut.
- **Public Dump** ballot protocol. Starred First-Victim tiebreak slip.
- Finale modifiers capped: Broken Receipts flat −1 (no stacking), Empty Suit −2 → −1. Double Jeopardy and receipt handoffs removed.
- Mid-game Broken Receipt burn (strip Shield / ban from Slate).
- 20p gong speedrun removed in favor of honest time scaling (week-long format).
- 2p Shadow Duel marked experimental.

## v1.0: The Mole: QUORUM Master Design Document
Fractal 2–20+ design evolved from Morgan Espitia's original *The Mole*: 10 Trade-Only Ministers, 24 Dispatches, 12 Black Mandates, Protocol 0, The Black Book, Fractal Republic. See [archive](../archive/source/QUORUM_The_Mole_Master_Design_Document.md).
