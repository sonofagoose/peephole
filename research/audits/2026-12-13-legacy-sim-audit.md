# Audit: Legacy Simulators vs. the v3 Report (2026-12-13)

**Question:** Do the archived sims reproduce the numbers in
[QUORUM_Empirical_Playtest_Report_v3.md](../../archive/source/QUORUM_Empirical_Playtest_Report_v3.md)?
And do the v3 "verification" numbers actually measure the patch effects they claim to?

**Method:** I ran both archived scripts unmodified (Python 3.15.2, built-in seed `20261213`).
Raw outputs: [v2](../legacy-sim-output/quorum_sim_v2_seed20261213.txt) ·
[v3](../legacy-sim-output/quorum_v3_verify_seed20261213.txt). Reproduce with `make legacy`.

## Verdict

- **v2 simulator (`quorum_sim.py`): reproduces.** Every v2 figure in the report matches the
  output exactly, with one exception (2p bias, below). It's a reasonable heuristic agent model,
  with hard-coded behavior weights.
- **v3 verifier (`quorum_v3_verify.py`): mostly does NOT validate the patch.** The numbers do
  appear in its output, but several come from toy models where the result follows from the
  setup, from a stat hard-wired to False, or from a comparison that contradicts the report.

## Claim-by-claim

| Report claim | Actual output / finding | Status |
|---|---|---|
| 2p v2 first-player (P0) win bias **84.8%** | v2 sim prints **66.8%**. The v3 script's own label also says "v2 was 66.8%". | ❌ Misreported |
| 2p v3 fix drops P0 bias to **55.0%** | v3 sim prints **70.1%**, *worse* than v2. "Fortify own Dead Chair" isn't implemented (targets exclude own chairs). | ❌ Contradicted |
| 2p skill edge 97.3% / Coups 3.5% | Matches output | ✅ |
| 3p "No self-vote kills 1-1-1 Nash deadlocks" | v3 sim: **24.3%** R1 deadlock at 3p (0.0% at 4p) | ❌ Contradicted for 3p |
| 3p Coups 31.2% → 1.9% | Matches output (v2 31.2%, v3 1.9%) | ✅ (heuristic model) |
| 3p early wipeouts 36.4% → **0.0%** | The v3 stat is `... and False`, so it always returns False. Never measured. The sim's Succession fallback can still double-kill. | ❌ Not measured |
| 3p First-Victim owner wins 47.8% | Matches. The report acknowledges it and proposes a Clean-Seal tiebreak that was **never simulated**. | ⚠ Open (OQ-012) |
| 5p v3: 0 soft-locks | True by construction: with 5 alive, no Iron Shield/Immunity cards are modeled, so a target always exists. | ⚠ Tautological |
| 5p v3: 63.1% Shields | Toy model: random 3-candidate slate, uniformly random voting with no self-vote. Plausible direction, not behavior-based. | ⚠ Toy model |
| 5p v3: Black File exposure **29.1%** | Calculated as "Spymaster fired (≤1/game)" ÷ "total burns (3/game)". The ~29% follows from the setup, not from any measured exposure. | ⚠ Tautological |
| 5p v3: Receipt vetoes **14.2%** | A 25%-per-round random "broke a seal" flag, then a check for whether that player is a P2 candidate. Doesn't model the weapon's value or use. | ⚠ Toy model |
| 5p v3: "42.9% of 1-1 splits rescued" | Counts random 1–1 splits between two coin-flip voters. Doesn't simulate the tiebreak's effect. (42.9% also coincides with the v2 Ghost-swing stat.) | ⚠ Toy model |
| 20p: 18 days vs 12 days; Flip day 10 vs 6 | Day counts are hard-coded constants. Bloc win rates come from arbitrary weights (0.65/0.75). | ⚠ Arithmetic, not sim |
| Soft-locks v2: NO_LEGAL_CUT 5/1/4, RUNCAP 18 (7p) | Matches | ✅ |
| Archetype table, bloc advantage, Black File exposure v1/v2, midgame burns 0.00 | Matches | ✅ |
| "3 Unscripted Blind Multi-Agent Games" | These were LLM subagents, not humans. Useful as a stress test, not as evidence of human fun. | ⚠ Label carefully |

## Design signals worth keeping (from the trustworthy v2 sim)

1. **Passive players reach Final Two ~72–74%** under every jury model. They only win when the
   jury is bitter (48.5%). Empty Suit −1 barely moves the goat's win rate (sweep [4]: 2.8–4.8%).
   → OQ-010.
2. **Real games are mostly blowouts** (~69–72% with Strategic/Mixed juries). Tiebreak rules
   matter less than the scripted playthroughs suggested.
3. **2-person blocs win ~1.6× their fair share** at every count. → OQ-011.
4. **Peeking is the Black File's kryptonite:** 0 / 1 / 3 peekers → 12% / 64% / 102% exposure at 6p
   (the 102% is above 100% because exposures and burns are counted on different events).

## Implications for the project

- Treat the v3 patch as **design intent**, not as validated. The flagship 5–7p evidence rests
  on the v2 sim plus one LLM-agent session.
- A faithful, data-driven engine (in progress at `src/quorum/`) should re-measure every v3
  claim before it is trusted. Tracked in OQ-020 and OQ-010/012/013.
- Human playtests are the critical path.
