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
| OQ-007 | P1 | 8–10p | Optional Chairs 8–10 (Treasurer, Arbitrator, Steward) weren't reviewed for v3. Steward conflicts with anonymous ballots and the Public Dump. 4p Double Life needs Chair 8. | | Treasurer and Arbitrator usable; Steward excluded until redesigned. |
| OQ-009 | P1 | Setup | At 5–6p, use Chairs 1..N (no Chancellor/Herald at 5p) or draft N of the 7? | v1 5p playthrough drafted; v2 says #1–#N. | Chairs 1..N. |
| OQ-010 | P1 | Balance | Passive/low-engagement players reach Final Two far too often. | v2 sim: Passive Goat reaches F2 72–74%. v3.4 (`DL-0015`) locked **Knife-only `Empty Suit`** (`finale.empty_suit_cleared_by_shield = false`): in paired-seed 5p Council `sim` (`seed 20261213`, 1,000 games), non-Knife Finalist Empty Suit enforcement rose `68.8% → 100.0%` and non-Knife Finalist win rate fell `16.6% → 15.3%` (`18.1% → 15.0%` over 2,000 games), while 3p Double Life contested Active-Office tiebreaks jumped `5.4% → 14.1%`. Keep open until human tables (`OQ-020`) test whether a passive goat can still ride a bitter human jury. | Knife-only clears `Empty Suit` (`DL-0015`). |
| OQ-011 | P2 | Balance | A 2-person voting bloc wins ~1.6× its fair share (5–10p). Acceptable "alliances matter", or does it need a counter? | v2 sim test [3]. | Accept for now. |
| OQ-012 | P1 | Double Life | 3p: Round-1 1-1-1 deadlock (`25.0%` sim) and First-Victim skew; v3.3/v3.4 (`DL-0011`, `DL-0015`) removed Shadow Seal tax, added Active Offices tiebreak, unified `no_back_to_back` Knife, and switched Finale to `per_player`. | `make benchmark` (`seed 20261213`, `sim`): `0.00%` pre-Flip double-elims, `14.44%` contested tiebreaks (`563` Active-Office decisions), `36.2%` FV win rate (fair `33.3%`). Pending human 3p playtest confirmation (`OQ-020`). | Free Shadow powers + Active Offices tiebreak + `per_player` Finale (`DL-0011`, `DL-0015`). |
| OQ-013 | P2 | Shadow Duel | 2p symmetry mathematically solved in v3.2 (`DL-0010`: `49.95%–51.25%` across 20,000 games/policy in `shadow_duel.py`); human booth playtest still needed to verify feel and Dispatch interaction. | [Rematch & Fractal Verification Report](../research/audits/2026-12-13-v3-rematch-and-fractal-verification.md). | Mode stays `experimental` until human booth playtest. |
| OQ-015 | P2 | Scope | Which parked v1 modules come back (Leaks, Subpoena, Law Tiles, Black Mandates, Black Book legacy), and as base or expansion? | v2 cut them for a 5-minute teach. | Parked. |
| OQ-016 | P2 | Republic | Core 20p topology locked by `DL-0009` (Two 10-Seat Houses merging at 8 over 12 days) and simulated in `republic.py`. Still open: cross-House Gallery powers (Federal Decree/Subpoena/Reshuffle), 11–13p odd-size House handling, and daily clock facilitation. | `republic.py` verified 12.0 days / Day 6 Convergence / 5.0d Cut #1 wait across 1,000 runs (`seed 20261213`). | Parallel Houses share Parliament from Day 1, merge at 4/House (3/House for 3+ Houses). |
| OQ-017 | P1 | Ballot | With no self-vote, a Round-1 runoff between 2 tied candidates forces each to vote for the other. Intended? | Emergent from v3 rule. Also shapes the "throw the vote for the Shield" play seen in live Game 1. | Yes, as written. |
| OQ-018 | P2 | Pillars | *Shadow Broker* lets the Investigator use a stolen power **on themselves**, breaking the Trade-Only pillar. Intentional "selfish temptation"? | v3 card 05. | Intentional. |
| OQ-020 | P0 | Validation | **Zero human playtests have been run.** All "playtest" evidence is Monte Carlo or LLM agents. | Report v3 methodology + blind rematches. | Run the 5p human playtest per [`playtests/README.md`](../playtests/README.md). |
| OQ-021 | P1 | Double Life setup | Which Chairs are dealt as Public Chairs and which are Secret Proteges? The source names a pool of 6 or 8 chairs but does not state how it is divided. | The setup CLI needs an explicit seeded assignment. | Working setup: Chairs 1..N are Public; Chairs N+1..2N are Proteges, shuffled separately. Confirm at the first 3p/4p table. |
| OQ-022 | P1 | Fractal scale | What does the 3–20+ target mean above 20 players: additional boxes and Houses, larger Houses, or a fixed cap? | `republic.py` cleanly supports `ceil(N/10)` Houses (verified 11–30p: 24p = 3 Houses of 8, 12 days). Decide official product cap. | `ceil(N/10)` Houses in simulation; product cap TBD. |
| OQ-026 | P2 | Double Life | In 3p (6 Chairs), once 1 Shadow Chair flips on Cut #1, the other two 0-dead players can deduce remaining Proteges by subtraction. Worth adding a 7th unaligned "Ghost Chair" or accept as fast deduction? | Confirmed again in Match 3 (`seed 303301`): hidden identity collapsed immediately after Cut #1 (`#5`). | Keep 6 Chairs unless human 3p tables want longer secrecy. |

## Resolved

| ID | Resolved by | Summary |
|---|---|---|
| OQ-005 | DL-0011, DL-0015 | Double Life Phase-1 Succession strictly outranks `#2 Shield` (`0.00%` pre-Flip double-elims); Phase-1 (incl. Tiebreak Cup) bans voting for ANY owned/nominated Chair; Phase-2/Finale uses `per_player` voting (1 vote per human). |
| OQ-006 | DL-0012 | Defined RED side for Dispatches 17–18 (*Snap Purge I/II*: Emergency Tribunal 2nd Red Cut at 4+L / halved Finale Q&A at 3L), clearing all `TBD` texts. |
| OQ-008 | DL-0012 | Replaced unclear/dead `04 ★ Coronation` RED with Royal Prerogative (waive Phase-2 back-to-back + `+30s` Finale rebuttal). |
| OQ-014 | DL-0008 | Protocol 0 stays strictly as an optional First-Night envelope; QUORUM stands as pure open political game theory. |
| OQ-019 | DL-0008 | Standalone title is **QUORUM** (zero Mole branding dependency). |
| OQ-023 | DL-0012 | Scrubbed all "next Phase-2 round" dead-text RED Dispatches (`01`, `04`, `05`, `06`, `10`) and added an empty-Rail fallback to `16 No Confidence` GOLD. |
| OQ-024 | DL-0015 | Replaced the separate `★ Cover-Up` slot with one unified Black File sealed until **The Quorum Flip** (plus `#3 Censor` Redact, `#2 Spymaster` permanent public flip, public 16-card sheet, and `05 RED` Chair steal / open first juror vote). Pending human table feel check (`OQ-020`). |
| OQ-025 | DL-0012, DL-0013, DL-0015 | Closed 5p Chair dead zones cleanly across `#1 Whip` (Phase-2 juror ballot), `#2 Spymaster` (inspect any + public flip), `#3 Censor` (2-round Suspend / Redact), `#4 Envoy` (Swap / Shield tie / Last Audience / Finale rebuttal), and `#5 Prosecutor` (Subpoena oath + `≤ 2` target lock). |
| OQ-027 | DL-0014 | Formalized `first_victim_live_pick` in `ballot.py` and rulebook §3 Beat 2 when the pre-cast starred slip is eliminated by the Tiebreak Cup. |
| OQ-028 | DL-0015 | Enforced Consensual Living-Human Trade-Only across all Ministers and replaced `#3 Censor`'s Seal-block exploit with 2-round Decree Suspend OR burn Redact. |
| OQ-029 | DL-0015 | Switched Double Life Finale to `per_player` (lifting 3p contested tiebreaks `0.12% → 14.44%` with `563` Active-Office decisions in `sim`), removed unreachable `Coup` text (`0.0%`), unified `no_back_to_back` Knife, and included Tiebreak Cup in Phase-1 self-vote ban. |
| OQ-030 | DL-0015 | Mandated the public 16-card Dispatch Reference Sheet (`cards-v3.md`) visible to all players before Round 1 in rulebook §2 and rendered playtest sheets. |
| OQ-031 | DL-0015 | Added final-Phase-1-round triggers to `03/04/07/11/16` GOLD, speaker Black File peek to `14 GOLD`, and live endgame uses to Chairs `#1/#4/#5` (`0` dead Dispatches across 3p–10p). |
| OQ-032 | DL-0015 | Gold Phase-1 Pact Seals expire and return clean at **The Quorum Flip** (`seals.expire_at_flip = true`), and Pact Seals are restricted strictly to Living players (`seals.living_players_only = true`). |
