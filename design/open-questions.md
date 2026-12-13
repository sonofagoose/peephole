# Open Questions (Design Backlog)

Unresolved rules ambiguities and design risks. The rulebook links here with `⚠ OQ-xxx`.
**Close a question** by writing a decision in [`decisions.md`](decisions.md), updating the
rules and data, and moving the row to *Resolved*. Never delete rows.

Priority: **P0** blocks a coherent human playtest · **P1** likely to surface in the first playtests · **P2** later.

| ID | P | Area | Question | Evidence / notes | Working ruling |
|---|---|---|---|---|---|
| OQ-001 | P0 | Seals | Which way do Pact Seals flow, and what exactly does "Investigator may accept at most 1 Pact Seal per Court" cap: Seals the Investigator **receives**, **gives**, or both? | v3 fix aimed at "Carlos signed all three" in live Game 2. The wording suggests the Investigator was *giving* promises. | The promiser hands over their own Seal. The Investigator may **give or receive** at most 1 Seal-backed promise per Court. |
| OQ-002 | P0 | Cut | "The Knife Always Cuts" yield order names *Diplomatic Immunity*, which is not in the v3 deck. | v3 deck card 02 *Immunity Pardon* is the closest analog. | Immunity Pardon yields first, then the extra Iron Shield. |
| OQ-003 | P0 | Dispatches | At The Flip, do GOLD Decrees on the Rail keep their GOLD effect, switch to their RED effect, or clear? | v3 introduced dual-mode cards without saying. Some RED sides are Shocks, so "switch" is ill-defined for them. | Keep the GOLD effect until repealed. |
| OQ-004 | P1 | Receipts | Does the v3 Broken Receipt weapon list (strip Shield / veto P2 Knife / force reveal) **replace** v2's "ban from Slate"? | v2 sim: midgame burns = 0.00. v3's 14.2% "usage" figure comes from a toy model (see audit). | Replaces it. |
| OQ-005 | P0 | Double Life | (a) Parliament votes per Dead Chair or capped at 1 per player? (b) Succession edge cases: target is an already-revealed/public last Chair; no legal bounce target exists. | v3 patch text and sim code count per Chair; the verify docstring says "1 per player cap". Sim falls back to cutting the original target when no bounce target exists, so a double-kill is still possible. | Per Chair. A player's last Chair can't be targeted in Phase 1. If no legal target exists, Knife Always Cuts applies. |
| OQ-006 | P1 | 8–10p | Snap Purge I/II have no RED side. Can they fire in Phase 2? | v1/v2 only define GOLD. | They have no effect if played in Phase 2 (dead text). Needs design. |
| OQ-007 | P1 | 8–10p | Optional Chairs 8–10 (Treasurer, Arbitrator, Steward) weren't reviewed for v3. Steward conflicts with anonymous ballots and the Public Dump. 4p Double Life needs Chair 8. | | Treasurer and Arbitrator usable; Steward excluded until redesigned. |
| OQ-008 | P2 | Dispatches | *Coronation* RED text ("Even if you cut an ally's enemy, you may swap who breaks a 1–1 Phase-2 tie next round") is unclear. | | Treat as: "You choose who breaks the next Phase-2 tie." |
| OQ-009 | P1 | Setup | At 5–6p, use Chairs 1..N (no Chancellor/Herald at 5p) or draft N of the 7? | v1 5p playthrough drafted; v2 says #1–#N. | Chairs 1..N. |
| OQ-010 | P1 | Balance | Passive/low-engagement players reach Final Two far too often. | v2 sim: Passive Goat reaches F2 72–74% under every jury type; Checked-Out wins 30.9% with a strategic jury; bitter jury crowns the goat 48.5%. v3.1 policy sweep: passive profile reaches F2 in 67.6–72.8% across 5, 7, 8, and 10p; see [audit](../research/audits/2026-12-13-council-policy-sweep.md). Policies are hand-coded, not human evidence. Idea floated: Empty Suit cleared only by the Knife or by 2 Shields. | — |
| OQ-011 | P2 | Balance | A 2-person voting bloc wins ~1.6× its fair share (5–10p). Acceptable "alliances matter", or does it need a counter? | v2 sim test [3]. | Accept for now. |
| OQ-012 | P1 | Double Life | 3p: Round-1 1-1-1 deadlock still 24.3% even with no self-vote; First-Victim owner wins 47.8% (fair 33%). The proposed Clean-Seal tiebreak was never simulated. | Archived v3 verify output. | — |
| OQ-013 | P2 | Shadow Duel | v3 fix claimed P0 win bias 84.8% → 55.0%. The archived scripts actually output **66.8% (v2) → 70.1% (v3)**. Fortify isn't implemented in the sim. | See audit. | Mode stays experimental. |
| OQ-014 | P2 | Protocol 0 | Keep the "maybe a Mole" first-night envelope? Add per-round Mole Report flavor cards to make it matter? | 5/5 agents ignored the Mole after R1; Game 2 without it played better. | Optional envelope. |
| OQ-015 | P2 | Scope | Which parked v1 modules come back (Leaks, Subpoena, Law Tiles, Black Mandates, Black Book legacy), and as base or expansion? | v2 cut them for a 5-minute teach. | Parked. |
| OQ-016 | P2 | Republic | 11-player handling; full week-long Republic rules (merge mechanics, chat Parliament, Slow-Burn clock per House). | v3 20p sim hard-codes day counts. | — |
| OQ-017 | P1 | Ballot | With no self-vote, a Round-1 runoff between 2 tied candidates forces each to vote for the other. Intended? | Emergent from v3 rule. Also shapes the "throw the vote for the Shield" play seen in live Game 1. | Yes, as written. |
| OQ-018 | P2 | Pillars | *Shadow Broker* lets the Investigator use a stolen power **on themselves**, breaking the Trade-Only pillar. Intentional "selfish temptation"? | v3 card 05. | Intentional. |
| OQ-019 | P2 | Brand | Final title: "QUORUM" standalone (v2) vs "The Mole: QUORUM" (v1). Repo codename: *peephole*. | v2 chose standalone to avoid trademark friction. | QUORUM. |
| OQ-020 | P0 | Validation | **Zero human playtests have been run.** All "playtest" evidence is Monte Carlo or LLM agents. | Report v3 methodology. | Run the 5p human playtest per [`playtests/README.md`](../playtests/README.md). |
| OQ-021 | P1 | Double Life setup | Which Chairs are dealt as Public Chairs and which are Secret Proteges? The source names a pool of 6 or 8 chairs but does not state how it is divided. | The setup CLI needs an explicit seeded assignment. | Working setup: Chairs 1..N are Public; Chairs N+1..2N are Proteges, shuffled separately. Confirm at the first 3p/4p table. |
| OQ-022 | P1 | Fractal scale | What does the 3–20+ target mean above 20 players: additional boxes and Houses, larger Houses, or a fixed cap? | v1 describes 11–20+ using two boxes; v3 mode data stops at 20. The scale affects House topology, Parliament size, and synchronized facilitation. | — |

## Resolved

| ID | Resolved by | Summary |
|---|---|---|
| — | — | — |
