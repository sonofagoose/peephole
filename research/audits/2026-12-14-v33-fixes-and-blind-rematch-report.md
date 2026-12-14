# QUORUM v3.3 — Proactive Fixes, 4-Gate Verification & Concurrent Blind Rematch Report

> **Date:** 2026-12-14
> **Evidence Discipline (Zero Fabrication):**
> - **Gate 1 (`verify` / unit tests):** `61` standard-library tests + `20,480` exhaustive Double Life Succession Cut proofs + `28,712` Council profiles + `140,768` Cut protection profiles + `20` Republic partitions (`make validate && make test && make verify`).
> - **Gate 2 (`sim`):** Full 2–20p A/B KPI benchmark (`make benchmark`, `seed = 20261213`, **8/8 KPI checks PASS** in `21s`). Heuristic policy models only — never human playtest evidence.
> - **Gate 3 (`agent`):** Two concurrent, unscripted blind multi-agent rematches using 8 freshly isolated `quorum_player_v33` subagents and real seeded deals:
>   - Match 3 (3p Double Life v3.3, `seed = 303301`): [2026-12-14-agent-double-life-3p-v33.md](../../playtests/sessions/2026-12-14-agent-double-life-3p-v33.md)
>   - Match 4 (5p Council Game 4 v3.3, `seed = 503304`): [2026-12-14-agent-council-5p-game4-v33.md](../../playtests/sessions/2026-12-14-agent-council-5p-game4-v33.md)
> - **Zero human playtests** have been run yet (`OQ-020`).

---

## Executive Summary

- **Every structural v3.2 bug targeted by v3.3 was mathematically eliminated in Gates 1–2 (`sim`/`verify`):**
  - 3p & 4p pre-Flip double-eliminations dropped **`13.5% → 0.0%` (3p)** and **`7.4% → 0.0%` (4p)** across 5,000 games each — proven exhaustively across `20,480` Cut states (`0` failures) and confirmed live (`0` double-elims in Match 3!).
  - `quorum validate` now reports **`0` unresolved `TBD` card texts**; Gate 2 measured **`0` dead Dispatch plays** and healthy firing across all 5 Chairs (`whip 393`, `spymaster 618`, `censor 383`, `envoy 336`, `prosecutor 476` per 1,000 games).
  - 2p Shadow Duel (`51.25%` P0, `0` fallback over 20,000 games) and 20p Republic (`12.0d`, Day `6.0` Convergence, `5.0d` Cut #1 wait) stayed 100% green.
- **AND Gate 3 (`agent` blind rematches) proved why live unscripted agent play catches things Monte Carlo CANNOT:**
  - **Match 3 (3p Double Life, `seed 303301`):** `#4 Chloe` won `3–1` over `#1 Dev`. **`0/3` "run it back as-is" / `3/3` "NO, NEEDS FIXES FIRST"** — Succession (`1L/1D` Flip), Active Offices, and Ownership Self-Vote Ban held brilliantly, **BUT** v3.3's new `#3 Censor` `"block 1 Pact Seal"` wording triggered a **4-for-4 unilateral Seal shutdown exploit (`0/4` Seals signed all game!)**, and both `sim` (`99.94%` 3–1 vote decisions!) and `agent` (`3/3`) exposed 3p Double Life's **2-vote solo kingmaker ("poisoned chalice" Phase-2 Knife)**!
  - **Match 4 (5p Council Game 4, `seed 503304`):** `#2 Alex` won `2–1` over `#4 Dana` in an electric Q&A Finale. **`0/5` "run it back as-is" / `5/5` "NO, NEEDS FIXES FIRST"** — Chair usage jumped from `1/5 → 3/5`, `10 Gag Order` RED transformed the Finale, Double-Burn Repeal saved R2, and No Self-Voting produced a legendary 6-ballot proof — **BUT** `05 ★ Shadow Broker` RED was still strictly negative-EV on Final Cut, `11 Austerity` GOLD is dead text in 5p R2, `0/3` Black File lies happened (amplified by players not having a public 16-card Dispatch Reference Sheet!), cross-phase R2 Seals pre-locked R3's Final Cut, and Shield clearing Empty Suit made Phase-1 Knife feel like a hot potato.

---

## 1. What Broke (Unvarnished — Full Volume)

### A. `#3 Censor` 4-for-4 Unilateral Seal Shutdown Exploit in 3p Double Life (`OQ-028` — P0)
- **What happened live (Match 3):** Maya activated `#3 The Censor` (*"For another Chair: block 1 Pact Seal from being signed this Court"*) in **ALL FOUR ROUNDS (`R1, R2, R3, R4`)** at zero cost simply by naming a non-consenting opponent Chair (`#4 Envoy` three times, `#2 Spymaster` once) as the dummy "other Chair"!
- **Damage:** **0 of 4 Pact Seals were signed all game** — erasing `#1 Whip`, Perjury Trials, Gavel Calls, Broken Receipts, and turning Dev's Round 4 `[12 Crown of Thorns]` RED into a zero-Seal brick.
- **Structural Catch-22 spotted by Maya (`agent`):** In a 3-player game, requiring a *consenting* third player to block a Seal makes `"block 1 Pact Seal"` 100% dead text (neither Seal-signer wants their own Seal blocked!); allowing *unconsented* targeting makes it an infinite unilateral Seal-delete button. And in 5p Match 4, `#3 Censor` went `0/3` unused because its timing (blind preemptive vs. reactive interrupt) and cross-round Decree suspension scope were ambiguous.

### B. 3p Double Life's "Poisoned Chalice" Phase-2 Knife & Unreachable Coup Text (`OQ-029` — P0)
- **Cross-validated by BOTH `sim` AND `agent`:**
  - In Gate 2 (`double_life.py`, 5,000 games with consistent per-human Finale voting fixed), **`4,997 / 5,000` (`99.94%`) of 3p Finales were decided outright `3–1` by the eliminated 3rd player's 2 Dead-Chair votes** (`0.06%` tiebreak rate!).
  - Live in Match 3 (`3/3` agents independently diagnosed it): once every player enters Phase 2 cleanly at `1L/1D`, the Finalists cancel `1–1` and the sole Phase-2 victim holds **2 votes** (overriding even `-1 Empty Suit`!). Whoever wins the Phase-2 Red Knife gets punished either way, making *dodging* the Phase-2 Knife strictly higher-EV than winning it!
  - **Dead text exposed:** `"If one player owns both Finalists = instant Coup win"` is **mathematically unreachable (`0.0%` in 10,000 `sim` games)** once Phase-1 Succession guarantees `1L/1D` at The Flip!
  - **Round 3 zero-agency collapse:** With `#1` and `#2` already Knife-used in R1–R2, Round 3 collapsed to a 2-Chair Slate (`[#3, #4]`) where 2 of 3 players had forced opposite ballots and the winner had a forced self-cut.

### C. `05 ★ Shadow Broker` RED Is Still Negative-EV on Final Cut & `0/7` Black File Lies Persisted (`OQ-024`, `OQ-030` — P0)
- **Mirror-image failure in BOTH matches:** By pure RNG, **`05 ★ Shadow Broker` RED** landed on the Final Cut (`3L → 2L`) of **both** Match 3 (Dev) and Match 4 (Alex) — and **both Investigators independently rejected playing it and burned it face-up into the Open Black File as a free virtue-signaling trophy!**
- **Why:** Privately reading the Black File gives zero verifiable proof to show jurors before Finale votes, shredding 1 card has zero mechanical Finale score impact, and playing a `★` card triggers a Cover-Up stain right before Finale!
- **Two newly uncovered causes of `0/7` lies (`0/4` Match 3, `0/3` Match 4):**
  1. **Missing Public Dispatch Reference Sheet (`OQ-030`):** Alex caught that without a public list of all 16 Dispatches in players' hands, quoting `[06 ★ Clemency]`'s exact number, name, and text proved Bea actually drew it — destroying Round 1 bluffing!
  2. **Round 1 `★ Cover-Up` blanks Cut #1's Black File + 1x/Game `#2 Spymaster` Trap:** Both Speakers (`Eli` in Match 4, `Dev` in Match 3) opened an empty **0-card Open Black File**, while `#2 Spymaster` went unused in Match 3 (`0/3`) and was hoarded until R3 in Match 4 because a private 1x/game peek can't publicly expose a Cover-Up before post-Finale!

### D. Remaining 5p Dead-Text & Timing Edges (`OQ-031` — P1)
- **Round 2 GOLD Phase-1-ballot Decrees (`11 Austerity`, `07 Iron Shield`, `04 Coronation`):** Drawn in 5p Round 2 (the final Phase-1 round before Shield-less Phase 2), `11 Austerity` GOLD was 100% dead text (only saved in Match 4 because Dana could Double-Burn Repeal Bea's `02 Immunity Pardon`!).
- **`14 Whistleblower` GOLD:** Redundant when Pact Seals are negotiated and handed over openly at the table.
- **`#1 The Whip` dead in 5p R2 Court + Phase-2 mismatch:** Still Phase 1 in R2 Court, yet no next Phase-1 election exists! And its Phase-2 `+30s Private Audience` power cannot be traded to the excluded R2 Investigator (who has no Private Audience) and is self-sabotage in 3p Double Life.
- **`#4 The Envoy` dead modes in 5p:** R1→R2 First-Call has near-zero teeth in 5p (all 3 remaining eligible Chairs fit on a 3-seat Slate, and R2 ties use the Tiebreak Cup, not earliest declarer), R2 Slate Swap has no off-Slate Chair, and R3 Envoy has zero triggers after Private Audiences end.
- **`#5 The Prosecutor` R1 weakness & `<= 2` wording hole:** On 3 unprotected R1 targets, Binding Lock had zero R1 trade currency; and when `02 Immunity Pardon` + Shield leaves **1** unprotected target in R2, `"If only 2 unprotected targets exist"` leaves 1-target boards undefined (`<= 2` needed).

### E. Cross-Phase R2 Omnibus Seals, Shield Clearing Empty Suit, & Rules Ambiguities (`OQ-032`, `OQ-010` — P1)
- **Cross-phase R2→R3 Pact Seals hollowed out Round 3 Red Court (`OQ-032`):** Packing Cut + Envoy + R3 1–1 tiebreak + R3 Final Cut into a single Round 2 Seal turned Round 3 Short Red Court into a zero-agency formality for Carlos, AND **Broken Receipt midgame weapons (`strip Shield / veto P2 Knife / reveal draws`) are 100% unusable on a Final-Cut betrayal**!
- **Shield clearing Empty Suit over-rewards passive play (`OQ-010`):** Both Bea and Dana independently flagged that Phase-1 Shield strictly dominates Phase-1 Knife (Cut immunity + 0 jury blood + no exclusion + Empty Suit cleared), making R2 Knife a hot potato.
- **Live rules ambiguities caught:** (1) Can Dead Parliament jurors legally receive/hold a Pact Seal in Phase 2? (2) Does Double Life's Phase-1 self-vote ban cover the Parliament Tiebreak Cup? (3) Player summaries must explicitly include Double-Burn Repeal, Perjury Trial naming, and the public 16-card Dispatch Reference Sheet!

---

## 2. What Held (Empirically Proven Wins Across Gates 1, 2 & 3)

1. **`Succession > #2 Shield` (`DL-0011`, `verify` + `sim` + `agent`):** Exhaustively verified across **`20,480` Cut states (`0` broken Successions)**, dropped pre-Flip double-eliminations **`13.5% → 0.0%` (3p)** and **`7.4% → 0.0%` (4p)** across 10,000 `sim` games, and worked flawlessly live in Match 3 (`3/3` praise, clean `1L/1D` Flip!).
2. **Universal No Self-Voting (`8/8` across both matches):** Unanimous star of the entire system — drove Match 4's legendary 6-ballot proof (Alex forcing Dana onto the R2 Knife while Dana couldn't self-vote!) and `100%` non-Austerity Phase-1 Shields across both rematches.
3. **Double-Burn Repeal (`5/5` Match 4 praise):** Turned a locked `02 Immunity Pardon` Round 2 auto-Cut into the headline political moment of Game 4 and put verified non-`★` evidence straight into Parliament's Open Black File.
4. **`10 Gag Order` RED — Skip Solo Speeches -> Live Parliament Q&A (`5/5` Match 4 praise):** Fired live on Round 3 and produced the sharpest, tightest `2–1` Finale Q&A across all four Council blind games!
5. **`#4 Envoy` Last Private Audience (`8/8` across both matches):** Fired live in BOTH Match 3 (Chloe → Dev) and Match 4 (Dana → Alex) and created concrete Phase-2 bargaining leverage.
6. **Active Offices Tiebreak (`3/3` Match 3 praise):** Eliminated v3.1's Clean-Seal hoarding paralysis completely and anchored Rounds 2–3 competition in Match 3.
7. **2p Shadow Duel (`51.25%` P0, `0` fallback over `20,000` games) & 20p Two-House Republic (`12.0d`, Day `6.0` Convergence, `5.0d` Cut #1 wait, `54.8%` cross-House Finales):** Both regression benchmarks stayed 100% locked green in Gate 2.

---

## 3. What to Change Next (Targeted v3.4 Priority List — Pending Designer Approval)

Do **not** expand scope. Six laser-focused fixes close every P0/P1 flaw surfaced by v3.3 blind play before running Game 5 or human playtests (`OQ-020`):

1. **Fix Trade-Only Consent & Rework `#3 Censor` (`OQ-028` — P0):**
   - Clarify universally: **Trade-Only powers require a consenting OTHER Living HUMAN player** (never an unrevealed Shadow Chair or unwilling target).
   - Replace `#3 Censor`'s abusive repeatable `"block 1 Pact Seal"` / dead `"mute 60s"` modes with a clean, consensual Trade-Only political tool (e.g., *"For a consenting Living player: suspend 1 active Decree this round, OR force 1 active Clean Pact Seal to be publicly read/voided ONCE per game, OR grant them +1 Ballot in the next Gavel Call / Phase-2 Audience rebuttal"*).
2. **Fix 3p Double Life's Solo 2-Vote Finale Kingmaker & Clean Dead 3p Rules (`OQ-029` — P0):**
   - Remove the unreachable *"Instant Coup win"* rule from 3p Double Life (keep for 4p only if Succession ever allows or drop from Double Life entirely).
   - Break the 1-person `3–1` Phase-2 Knife poisoned chalice by giving **Active Offices / Clean Record real Finale weight** (e.g., in 3p Double Life, use **1 Parliament vote per human (`per_player`)** instead of 2 votes for the eliminated player — making raw Finale `2–1` so Empty Suit/Broken Receipt `-1` OR **+1 Active Office majority bonus** can genuinely compete with a single bitter victim!).
   - Clarify explicitly whether Double Life's Phase-1 self-vote ban applies to the Parliament Tiebreak Cup.
3. **Make `05 ★ Shadow Broker` RED & `★` Temptations Actually Worth Playing — AND Include a Public Dispatch Reference Sheet (`OQ-024`, `OQ-030` — P0):**
   - Give every player a **public 16-card Dispatch Reference Sheet** at setup (`cards-v3.md` / handout) so any Investigator can credibly bluff any burned card!
   - Replace `05 ★ Shadow Broker` RED's negative-EV Final-Cut Black File shred with real Finale/survival leverage (e.g., *"On Final Cut (`3L → 2L`), steal and immediately use ANY Living or Dead Chair's power — OR force 1 Parliament juror to cast their Finale vote FIRST face-up before anyone else votes"*).
   - Upgrade `#2 Spymaster` so a caught `★ Cover-Up` lie can be **flipped publicly into the Open Black File** (ending unverifiable he-said/she-said and making Spymaster genuinely terrifying in R1–R2!).
4. **Cap Pact Seals to Atomic / Same-Phase Terms & Clarify Dead-Juror Seals (`OQ-032` — P1):**
   - Explicitly rule: **Gold Phase-1 Pact Seals expire at The Quorum Flip** (cannot pre-lock the Round 3 Final Cut in Round 2!) and **only Living players may give or hold Pact Seals** (clearing Carlos's & Eli's Phase-2 ambiguity).
5. **Test Knife-Only Empty Suit Clearance (`OQ-010` — P1):**
   - A/B test in `gameplay.py` + `benchmark.py` requiring **holding the Knife** (not just `#2 Shield`) to clear Empty Suit so Phase-1 Shield stops strictly dominating Phase-1 Knife!
6. **Close Remaining 5p Chair & R2 GOLD Dispatch Dead Zones (`OQ-031` — P1):**
   - Add a **Phase-1-final-round fallback** (or immediate Shock secondary effect) to `11 Austerity` / `07 Iron Shield` GOLD when drawn right before The Flip; change `#5 Prosecutor` wording to `"2 or fewer unprotected targets"` + add R1 trade teeth; give `#1 Whip` an R2/Phase-2 Audience/Q&A option that works for ANY other Living Chair (including the excluded R2 Knife!).

---

## 4. Reproducible Gate-1 & Gate-2 Benchmarks (`verify` & `sim` Evidence)

### Gate 1 — Deterministic Verification (`make validate && make test && make verify`)
- `make validate`: `Ruleset v3.3: structurally valid` (**0** unresolved `TBD` texts)
- `make test`: **`61` tests in `7.758s`, OK**
- `make verify`: `129` Council slates · `28,712` Council vote profiles · `172` Double Life 3p ownership-banned ballot profiles · **`20,480` Double Life Succession Cut proofs (`0` broken Successions)** · `140,768` Cut protection profiles · `20` Republic 11–30p partitions.

### Gate 2 — Full 2–20p A/B Simulation Benchmark (`make benchmark`, `seed = 20261213`, `sim`)

| Mode / Variant | Games | Key Metric A | Key Metric B | Key Metric C | Status |
|---|---:|---|---|---|---|
| **2p Shadow Duel (`SMART vs SMART`)** | `20,000` | `P0 = 51.25%` | `Coup = 2.50%` | `Fallback = 0` | **PASS** |
| **3p Double Life (v3.2 baseline)** | `5,000` | `Early DE = 13.50%` | `Coup = 4.08%` | `Shadow Power = 29.5%` | Baseline |
| **3p Double Life (v3.3 `active_offices`)** | `5,000` | **`Early DE = 0.00%`** | **`Coup = 0.00%`** | `FV Win = 35.88%` (`99.94%` 3–1 votes) | **PASS** |
| **4p Double Life (v3.2 baseline)** | `5,000` | `Early DE = 7.42%` | `Coup = 2.38%` | `Shadow Power = 29.3%` | Baseline |
| **4p Double Life (v3.3)** | `5,000` | **`Early DE = 0.00%`** | **`Coup = 0.00%`** | `Shadow Power = 55.2%` | **PASS** |
| **5p Council (`archetype_mix`, `mixed`)** | `1,000` | `Dead Disp = 0` | `Cover-Up = 1510 / 644 cracked` | `BF Exp = 37.1%` · `#1–#5` all `336–618` | **PASS** |
| **7p Council (`archetype_mix`, `mixed`)** | `1,000` | `Dead Disp = 0` | `Cover-Up = 2555 / 980 cracked` | `BF Exp = 34.2%` · `#1–#7` all `453–750` | **PASS** |
| **8p Council (`archetype_mix`, `mixed`)** | `1,000` | `Dead Disp = 0` | `Cover-Up = 2589 / 1122 cracked` | `BF Exp = 38.1%` · `#1–#7` all `458–842` | **PASS** |
| **10p Council (`archetype_mix`, `mixed`)** | `1,000` | `Dead Disp = 0` | `Cover-Up = 3351 / 1676 cracked` | `BF Exp = 42.6%` · `#1–#7` all `563–1070` | **PASS** |
| **20p Republic (`2` Houses -> `8`)** | `500` | `Days = 12.0` | `Conv = Day 6.0` (`5.0d` wait) | `Cross-House Finale = 54.8%` | **PASS** |
