# Project and Rules Changelog

This file records project setup and rules changes. Rules changes cite a decision
(`DL-xxxx`); repository setup entries are labeled separately.
Bump the minor version (3.1, 3.2…) for any rules change that affects play; bump
`version` in `data/v3/*.toml` to match.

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
