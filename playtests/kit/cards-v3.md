# QUORUM v3.4 — 5-Player Cards

> Generated from data/v3/. Mode: The Council (flagship).
> Rebuild with make cards PLAYERS=5.

## Ministers

| Chair | Minister | Status | Frequency | Power |
|---:|---|---|---|---|
| 1 | The Whip | canonical | once per round | For a consenting other Living human: grant +1 extra Living Ballot on the next Phase-1 election — OR if no Phase-1 election remains, grant a consenting Dead Parliament juror +1 extra non-Finale Red Parliament Ballot. |
| 2 | The Spymaster | canonical | once per game | ONCE PER GAME: during any Court, let a consenting other Living human inspect ANY 1 face-down card in The Black File and choose to keep it secret OR flip it face-up permanently. |
| 3 | The Censor | canonical | once per round | For a consenting other Living human: suspend 1 active Decree through the end of the NEXT round, OR REDACT (permanently bury face-down, unreadable even at The Flip) the card just burned into The Black File. |
| 4 | The Envoy | canonical | once per round | For a consenting other Living human: swap 1 Chair off a full 3-seat Slate (if off-Slate eligible exists), break a #2 Shield tie in their favor, grant LAST Phase-2 Private Audience, OR grant the closing rebuttal word in Finale Q&A. |
| 5 | The Prosecutor | canonical | once per round | For a consenting other Living human (Subpoena): at 60s left in The Court, the Investigator must narrow their Cut to 2 unprotected targets (or lock their final target if 2 or fewer remain) AND declare their burned card under oath — if later exposed as a lie, the beneficiary pins a Broken Receipt on them. |

## Dispatches

| ID | Dispatch | Status | GOLD | RED |
|---:|---|---|---|---|
| 01 | Executive Privilege | canonical | Shock: Reclaim 1 of your own Clean Seals held by anyone (no Perjury) — OR if you have none out, secretly peek at the top 2 Dispatches of the deck and reorder them. | Shock: Erase 1 Broken Receipt pinned to you right now — OR if you have none, void 1 active Clean Pact Seal on the table cleanly (no Perjury). |
| 02 | Immunity Pardon | canonical | Decree: You (the Investigator who played this) cannot be Cut on the very next round. | Shock: Immediately force Parliament to cast open, face-up Finale votes. |
| 03 | Blackmail Dossier | canonical | Shock: Force any 1 Living player to immediately hand you 1 Clean Seal — or be banned from the next Slate (or next Phase-2 Red Knife election). | Shock: Peek secretly at 1 Parliament member's Finale lean (they must whisper it truthfully), OR strip 1 player's Broken Receipt against you. |
| 04 | Coronation | canonical | Decree: Waive your Knife cap: you may run for the Knife a second time in Phase 1 — OR waive no-back-to-back in the next Phase-2 election. | Shock: Royal Prerogative: waive no-back-to-back for the next Phase-2 election (if any), AND if you reach the Finale you get a +30s solo closing rebuttal after Q&A. |
| 05 | Shadow Broker | canonical | Shock: Steal and immediately use 1 Living Chair's unused Trade-Only Power (even on yourself!). | Shock: Shadow Coup: if 4+ Living remain, cancel 1 Parliament member's next Red Parliament vote. On the Final Cut (3 Living -> 2), instead steal and immediately use ANY 1 Living or Dead Chair's power (even on yourself!) OR force 1 Parliament juror to cast their Finale vote FIRST, face-up. |
| 06 | Clemency | canonical | Decree: No Perjury Trials may be called at Gavel Call while active. | Shock: Clean Slate: waive Empty Suit (-1) and Broken Receipt (-1) penalties for YOURSELF in the Finale (or if 4+ Living remain, block all Perjury Trials this round). |
| 07 | Iron Shield | canonical | Decree: Tied 2nd-place candidates BOTH earn a Shield. On the final Phase-1 round before The Flip, instead protect 1 other Living Chair (not yourself) from this round's Cut. | Shock: Investigator may secretly grant +1 Finale tiebreak priority to one Finalist (if not tied, void). |
| 08 | Open Gallery | canonical | Shock: Parliament immediately flips 1 Black File card face-up publicly (if Round 1, reveals the card you JUST burned!). | Shock: Flip the ENTIRE Black File face-up before the Finale. |
| 09 | Sunshine Act | canonical | Decree: Open Ballots: all Living votes cast face-up (persists at The Flip as Open Jury: Parliament votes face-up). | Decree: Open Jury: all Parliament Phase-2 and Finale votes cast face-up. |
| 10 | Gag Order | canonical | Decree: No Whispers: all Court talk aloud at the table. | Decree: Public Floor: no private Audiences in remaining Phase-2 rounds — AND in the Finale, skip solo opening speeches (go straight to 3:00 Parliament Q&A). |
| 11 | Austerity | canonical | Decree: Shields Suspended: 2nd place wins no Shield. On the final Phase-1 round before The Flip, instead immediately strip the current Shield holder's protection this Court. | Shock: Every Living player discards 1 Clean Seal into the box. |
| 12 | Crown of Thorns | canonical | Decree: Investigator cannot accept any Pact Seals during Court. | Shock: Void all unfulfilled Clean Pact Seals still on the table (returned cleanly, no Perjury). |
| 13 | Silent Knife | canonical | Shock: Timer slams flat immediately; the Cut is named in silence within 30s. | Shock: Silent Final Cut: zero Court lobbying; Investigator cuts in total silence within 20s. |
| 14 | Whistleblower | canonical | Shock: Everyone holding another player's Clean Seal raises it overhead — AND the Speaker privately peeks at 1 random card in The Black File. | Shock: Everyone holding ANY Seal (Clean or Broken) raises it overhead and states who gave it to them. |
| 15 | Audit the Vault | canonical | Shock: Speaker pulls 1 random Black File card and reads it aloud face-up. | Shock: Speaker reads ALL burned Black File cards aloud before the Finale vote. |
| 16 | No Confidence | canonical | Shock: Repeal ALL active Decrees on the Rail. If the Rail is empty, pass First-Call and force a Compulsory Slate next round (or on the final Phase-1 round, waive no-back-to-back so all 3 Living may run in Phase 2). | Shock: Forced Redo: Parliament immediately takes a new 60s collective floor Q&A before the Final Cut. |

## Use notes & Table Quick Reminders

- Mode status: **flagship**.
- Dispatches in this deal: **16**.
- **Unified Black File:** All Phase-1 burns stay sealed face-down until **The Quorum Flip** (when Parliament opens them together, except burns Redacted by `#3 Censor`). Phase-2 burns stay sealed until post-Finale unless cracked. Keep this 16-card sheet visible to all players.
- **Trade-Only Powers:** Always target a **consenting OTHER Living human player** (never yourself, never an unrevealed Shadow Chair, never an unwilling target).
- **Pact Seals:** Living players only; max **1** Seal-backed pact per Investigator per Court. Honored Seals return clean; all Gold Phase-1 Seals expire and return clean at **The Quorum Flip**.
- **Empty Suit:** Only holding **The Knife** clears `Empty Suit` (`-1` Finale vote if you never held the Knife). `#2 Shield` grants Cut protection only.
- **Phase-1 Ties:** Round 1 uses a 30s runoff then earliest First-Call declarer. Round 2+ uses the Parliament Tiebreak Cup, then First Victim's starred slip (or live pick if eliminated).
- Provisional cards are marked in the table; review linked open questions before printing for a human session.
- This is a data-derived reference sheet, not a substitute for the rulebook.
