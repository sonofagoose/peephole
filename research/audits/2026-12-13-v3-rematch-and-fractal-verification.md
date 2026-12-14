# QUORUM v3.1/v3.2 — Blind Multi-Agent Rematches & Full 2–24+ Fractal Verification Report

> **Date:** 2026-12-13
> **Evidence Discipline (Zero Fabrication):**
> - Every blind-agent finding traces verbatim to full session transcripts under `playtests/sessions/`:
>   - Match 1 (`agent`, 3p Double Life v3.1, `seed = 303101`): [2026-12-13-agent-double-life-3p-v3.md](../../playtests/sessions/2026-12-13-agent-double-life-3p-v3.md)
>   - Match 2 (`agent`, 5p Council Game 3 v3.1, `seed = 503103`): [2026-12-13-agent-council-5p-game3-v3.md](../../playtests/sessions/2026-12-13-agent-council-5p-game3-v3.md)
> - Every simulation percentage traces directly to runnable in-repo modules (`src/quorum/shadow_duel.py`, `src/quorum/double_life.py`, `src/quorum/gameplay.py`, `src/quorum/republic.py`) with exact seeds and commands below.
> - **Zero human playtests** have been run (`OQ-020`). Agent and simulation results stress-test rules and incentives; they do not establish human fun, social comfort, or teachability.

---

## Executive Summary

- **5p Council Game 3 (`seed 503103`, `agent`):** `#3 Bea` won `3–0` over `#2 Alex`. **Verdict: `0/5` "run it back as-is" / `5/5` "NO, NEEDS FIXES FIRST"** — unanimous praise for the v3.1 political core (No Self-Voting, `2/2` Shields, Max 1 Seal/Court, R2-Knife Red Parliament tiebreak killing Speaker dictatorship), paired with unanimous rejection of the 5p dead-text Red Deck, `0/3` Black File lies, and `4/5` unused / structurally dead Chair powers.
- **3p Double Life Rematch (`seed 303101`, `agent`):** `#5 Maya` won `3–1` over `#2 Dev` (Chloe blocked a `2–0` Coup in Round 4). **Verdict: `0/3` "run it back as-is" / `3/3` "NO, NEEDS FIXES FIRST"** — massively closer to "run it back" than v2 (`0` deadlocks, `3/3` Shields, great R1–R2), but Round 3 hit the exact live `Shield vs. Phase-1 Succession` collision (`13.9%` in `double_life.py`), double-eliminating Chloe to `0L/2D` solo kingmaker, while Clean Seals as Tiebreak #1 froze early Seals and all 3 Shadow powers.
- **2p Shadow Duel Symmetry (`sim`, 20,000 games per matchup, `seed = 20261213`):** **SOLVED PROPERLY (`DL-0010`).** P0 win rate dropped from `70.1%` (archived v3 verifier) to **`51.25%` (`SMART vs SMART`)**, **`49.95%` (`AGGRESSIVE`)**, **`50.78%` (`CONSERVATIVE`)**, and **`50.96%` (`BLUFF`)** — all squarely inside **47%–53%** while preserving **`95.84%`** vs **`95.91%`** skill edge over `RANDOM`, **`2.5%`** Coups, and **`0`** arbitrary fallbacks.
- **Black File Exposure Metric Bug Fixed (`sim`):** Replaced the archived peek-counter (`>100%`) with bounded unique burned cards exposed (`[0, 1]`): `28.9%` (5p), `30.1%` (7p), `34.3%` (8p), `42.9%` (10p), `27.4%` (3p), `28.0%` (4p).

---

## 1. What Broke (Unvarnished — Same Volume as Wins)

### A. Final-Cut RED Dispatches Are 100% Dead Text at 3p and 5p (`OQ-023` — P0)
In **both** 5p Council (Round 3: `3L → 2L → Finale`) and 3p Double Life (Round 4: `3L → 2L → Finale`), Phase 2 consists of **one single round**. Every RED-side card referencing *"next round"* or *"next Phase-2 round"* is blank cardboard at the climax of the game:
- **Match 2 (5p Round 3):** Bea drew **`04 ★ Coronation`** (*"swap who breaks a 1–1 Phase-2 tie next round"*) and **`05 ★ Shadow Broker`** (*"cancel 1 Parliament member's non-Finale Red Parliament vote next round"*). **Both cards did literally nothing.**
- **Match 1 (3p Round 4):** Dev drew **`10 Gag Order`** (*"Public Audiences... all Phase-2 pleas happen in front of everyone"*) and **`05 ★ Shadow Broker`**. **Both cards did literally nothing**, letting Dev fulfill Maya's Repeal Seal at zero opportunity cost.
- **Match 2 overall Dispatch impact:** Across all 3 rounds, **0 Decrees ever hit the Precedent Rail (`0/3`)**, and 2 of 3 played Dispatches were literal no-ops (`16 No Confidence` on an empty R1 Rail; `04 ★ Coronation` dead text in R3).

### B. Selfish Temptations Triggered `0/7` Black File Lies Across Both Matches (`OQ-024` — P0)
- **Match 2 (5p):** `0/3` Investigators lied (`Bea` R1 `07 Iron Shield`, `Eli` R2 `06 ★ Clemency`, `Bea` R3 `05 ★ Shadow Broker` — all verified 100% honest).
- **Match 1 (3p):** `0/4` Investigators lied (`Chloe` R1 verified by Spymaster; `Dev` R2 & R4 face-down Repeals; `Maya` R3 `12 Crown of Thorns` honest).
- **Why honesty strictly dominated:** Every Cut victim joins Parliament seconds later, reads the entire Black File, and immediately becomes the **Finale Jury**. Lying buys ~60 seconds of Court cover at the cost of guaranteed Finale detection. Worse, **burning a `★` card truthfully (`06 ★ Clemency`!) became a free virtue-signaling badge** rather than a temptation.

### C. `Shield vs. Phase-1 Succession` Collision Re-Opened 3p Double-Eliminations (`OQ-005` — P0)
- **Simulation truth vs. archived `and False` bug:** The archived `quorum_v3_verify.py` claimed `0.0%` early double-eliminations via a hard-coded `and False`. Our truthful `src/quorum/double_life.py` (5,000 games, `seed = 20261213`) measured **`13.9%` residual early double-eliminations at 3p (`7.3%` at 4p)** — matching `13.9%` / `7.3%` Succession fallbacks whenever the sole 0-dead player holds both Knife and Shield on their two Chairs.
- **Reproduced live in Match 1 Round 3:** Because Dev nominated Maya's Shadow Chair (`#5`), Maya exploited the **Shadow Self-Vote Loophole** (legally voting for her own Shadow Chair `#5` because she didn't nominate it!) to sweep `#1` Knife + `#5` Shield while Dev (`#2`) and Chloe (`#6`) were both Succession-immune. Under the `OQ-005` fallback (`Shield > Succession`), Maya double-eliminated Chloe to `0L/2D` (0% win equity, 2-of-3 solo kingmaker for Round 4 and Finale).

### D. `4/5` Chair Powers Never Fired in 5p Council (`OQ-025` — P0)
Only `#1 The Whip` fired once in Match 2; the other four Chairs sat at `0` activations all game:
- **`#5 The Prosecutor` (Binding Lock):** Mathematically **dead text** in 5p Round 2 whenever a Shield lands (`4L - Knife - Shield = 2` unprotected targets → naming 2 of 2 does nothing!) and in Round 3 (`3L - Knife = 2` unprotected targets).
- **`#4 The Envoy` (Slate Swap):** Mathematically **dead text** in 5p Round 2 (R1 Knife is ineligible, leaving only 3 eligible Chairs — zero off-Slate Chairs exist to swap in), and kicking someone in R1 creates a suicidal blood feud.
- **`#2 The Spymaster` (Once-per-game Pre-Draw Peek):** Mathematically optimal for Alex to leave **unused all 3 rounds** (pre-draw timing can't be traded during Court; R2 Cut reads the Black File 2 minutes later anyway; at 3L Trade-Only leaves only the Investigator or your sole survival rival).
- **`#3 The Censor`:** `0/3` uses — zero Decrees ever touched the Rail, and muting a juror-to-be has terrible Finale optics.

### E. Clean Seals as 3p Tiebreak #1 Froze the Seal Economy & All Shadow Powers (`OQ-012` — P1)
- In `double_life.py`, Clean-Seal primary tiebreak reduced 3p First-Victim win skew from **`45.6% → 38.3%`** (`fair = 33.3%`).
- **Live backfire in Match 1:** Making Clean Seals Tiebreak #1 made all 3 players guard Seals like Fort Knox. **0 Seals moved in Rounds 1–2**, and **0 of 3 Shadow Chair powers** (`#4, #5, #6`) were ever activated because paying 1 Clean Seal to the Speaker is a 2-Seal swing on Tiebreak #1!

### F. Other Friction Caught Live or in Simulation
- **3p Shadow secrecy collapsed after Cut #1 (`OQ-026`):** Once `#4` Shock-Revealed as Dev's on Turn 1, Maya and Chloe immediately deduced `#5` and `#6` by subtraction.
- **Zero Broken Receipts across both matches (`0/0`):** Flat `-1` on a 3-juror Finale + angry victim makes Seals functionally unbreakable handcuffs (leaving Broken Receipt burn powers unused).
- **Phase-1 Tiebreak Cup starred-slip gap (`OQ-027`):** Caught by `republic.py` — in a 3-way tie, the First Victim's pre-cast starred slip can name a candidate eliminated by the Tiebreak Cup. Patched across all three engines with a live First Victim pick among remaining tied leaders.
- **Rules-sheet omissions:** Agents flagged missing handout clarity on Round 2 Speaker Tiebreak Cup replacing earliest-declarer, Phase-2 self-voting carve-out in Double Life, and honored Pact Seals returning clean.

---

## 2. What Held (Empirically Proven Strengths)

1. **Universal No Self-Voting (`5/5` Match 2, `3/3` Match 1):** Unanimous best rule in v3.1. **Phase-1 Shields recovered to `100%` live** (`2/2` in Match 2, `3/3` in Match 1; `74.0%` at 3p and `56.6%` at 4p in `double_life.py`). Eliminated Round-1 Double Life deadlocks live and produced Match 2's electric 6-ballot Round 2 counterplay (Eli reading Alex/Carlos's `3–3` Tiebreak Cup ambush and counter-voting Dana).
2. **Outgoing Round 2 Knife Breaks 5p `1–1` Red Parliament Ties (`5/5` Match 2):** Completely killed the 2-Dead Speaker dictatorship. Turned Round 2 Court into a fierce 3-way auction, made Victim #2's vote matter (Dana), made Speaker Carlos's eliminated gameplay *more* engaging, and forced the dramatic `2–0` Red Parliament upset that shattered the Eli–Alex cartel.
3. **Max 1 Pact Seal per Investigator per Court (`5/5` Match 2):** Eliminated Game 2's Round-1 3-Seal cartel cleanly and created intense multi-way auctions in both Round 1 (4 bids) and Round 2 (3 bids).
4. **No Ghost Ballot Stacking in Double Life (`3/3` Match 1):** Created a genuine strategic split between cutting a Public Seat (grants Ghost Ballot) vs. sniping a Shadow Chair (no Ghost Ballot).
5. **2p Shadow Duel Balanced Symmetry (`DL-0010`, `sim`):** Snake `ABBA-AB` + P1 Vault Peek + Fortify Locks + Speaker Cascade hit **`49.95%–51.25%`** across every symmetric smart policy over 20,000 games each while keeping **`95.8%–95.9%`** skill edge over `RANDOM` and **`2.5%`** Coups.
6. **20p Two 10-Seat Houses Merging at 8 Over 12 Days (`DL-0009`, `sim`):** Verified with real parallel House turns in `republic.py`: exact **`12.0` days total**, **Day `6.0` Convergence**, **`5.0`-day Cut #1 wait** (vs `18` days / `9`-day wait in a single 20-seat House), **`54.7%` cross-House Finales**, and diluted 2-person bloc skew (`0.87×` same-House, `1.24×` split-House).

---

## 3. What to Change Next (Proposed v3.3 Patch — Pending Designer Approval)

Do **not** expand scope. Fix these five verified failures before running Game 4 or human playtests:

1. **Close `OQ-005` in Double Life (Succession Strictly Trumps `#2 Shield` + Close Shadow Self-Vote Loophole):**
   - In Phase 1 of Double Life, **never allow voting for ANY Chair you own (Public or Shadow, regardless of nominator)**.
   - Make **Phase-1 Succession strictly outrank `#2 Shield`**: if the lone 0-dead player holds both Knife and Shield, their `#2 Shield` yields (or a 0-dead player's second Chair cannot take Shield while they hold the Knife), guaranteeing `100%` of 3p games reach the Flip at `1L/1D`.
2. **Scrub ALL "Next Phase-2 Round" Dead Text from the 3p/5p RED Deck (`OQ-023`):**
   - Rewrite RED sides of `04 ★ Coronation`, `05 ★ Shadow Broker`, and `10 Gag Order` so every card has immediate live teeth on a Final Cut (`3L → 2L` / Finale) — e.g., affecting Finale vote secrecy, Finale tiebreak priority, or immediate Red Court constraints — and add an empty-Rail fallback to `16 No Confidence`.
3. **Fix the `★` Selfish Temptation / Black File Lying Incentive (`OQ-024`):**
   - Make `★` cards offer hard personal survival or Finale leverage worth taking jury heat for (e.g., immediate Finale tiebreak steal, stripping a Seal, or a **Sealed Burn** variant where the burned card stays hidden from Parliament until *after* Finale unless exposed by Spymaster / Audit / Open Gallery — removing the 60-second auto-notary effect that makes honesty strictly dominant!).
4. **Patch the 5p Chair Dead Zones (`OQ-025`):**
   - **`#5 Prosecutor`:** Add a 2-target fallback (when ≤2 unprotected Chairs remain, Investigator must lock their Cut target at 60s left *or* flip their burned Black File card face-up before the Cut).
   - **`#4 Envoy`:** Add a Phase-1/2 fallback when no 4th eligible Chair exists (e.g., force a 2-seat Slate or grant +1 Audience minute / steal First-Call).
   - **`#2 Spymaster`:** Test shifting from pre-draw to **post-draw Black File audit** (privately peek at the card just burned during Court) so it becomes a live mid-Court trading chip rather than an un-tradable pre-draw hoard.
5. **Untangle 3p Shadow Powers from Clean-Seal Hoarding (`OQ-012`):**
   - Drop the "pay 1 Clean Seal *to Speaker*" cost on Double Life Shadow powers (make them free once-per-game, or pay to box, and test an alternate tiebreak or non-hoarding Seal economy).
6. **Next human milestone (`OQ-020`):** Once the designer approves the v3.3 card/Chair pass, run back-to-back **5-player human Council** sessions and log them under `playtests/sessions/`.

---

## 4. Reproducible Verification Benchmarks (`sim` Evidence)

### 4.1 2-Player Shadow Duel Symmetry (`20,000` games per matchup, `seed = 20261213`)

Command:
```sh
PYTHONPATH=src python3 -m quorum simulate --players 2 --games 20000 --seed 20261213 --p0-policy SMART --p1-policy SMART
```

| Matchup (`P0` vs `P1`) | `P0` Win Rate | `P1` Win Rate | Coup Rate | Tiebreak Rate | Arbitrary Fallback |
|---|---:|---:|---:|---:|---:|
| `SMART` vs `SMART` | **`51.25%`** | `48.75%` | `2.5%` | `42.0%` | `0` |
| `AGGRESSIVE` vs `AGGRESSIVE` | **`49.95%`** | `50.05%` | `2.5%` | `52.1%` | `0` |
| `CONSERVATIVE` vs `CONSERVATIVE` | **`50.78%`** | `49.22%` | `2.5%` | `45.3%` | `0` |
| `BLUFF` vs `BLUFF` | **`50.96%`** | `49.04%` | `2.5%` | `42.6%` | `0` |
| `SMART` vs `RANDOM` | **`95.84%`** | `4.16%` | `74.4%` | `4.4%` | `0` |
| `RANDOM` vs `SMART` | **`4.09%`** | **`95.91%`** | `71.8%` | `6.7%` | `0` |

*Comparison vs. archived scripts:* v2 (`quorum_sim.py`) = `66.8%` P0; archived v3 (`quorum_v3_verify.py`) = `70.1%` P0 (misreported as `55.0%`); v3.2 (`shadow_duel.py`) = **`49.95%–51.25%` P0** across all four symmetric smart strategies.

### 4.2 3p & 4p Double Life (`5,000` games each, `seed = 20261213`)

Command:
```sh
PYTHONPATH=src python3 -m quorum simulate --players 3 --games 5000 --seed 20261213
```

| Config | Coup | Early Double-Elim *(Truthful!)* | Succession Fallback | R1 Deadlock | FV Owner Win *(Fair)* | P1 Shield | Unique BF Exposure |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3p `succ=False`, `first_victim` | `21.5%` | `56.6%` | `0.0%` | `25.0%` | `28.6%` (`33.3%`) | `74.5%` | `27.3%` |
| 3p `succ=True`, `first_victim` | `4.1%` | **`13.9%`** | **`13.9%`** | `25.0%` | `45.6%` (`33.3%`) | `74.0%` | `27.4%` |
| 3p `succ=True`, `clean_seals_then_fv` | `4.1%` | **`13.9%`** | **`13.9%`** | `25.0%` | **`38.3%`** (`33.3%`) | `74.0%` | `27.4%` |
| 4p `succ=False`, `first_victim` | `25.4%` | `77.3%` | `0.0%` | `0.0%` | `16.8%` (`25.0%`) | `57.6%` | `27.8%` |
| 4p `succ=True`, `first_victim` | `2.7%` | **`7.3%`** | **`7.3%`** | `0.0%` | `31.8%` (`25.0%`) | `56.6%` | `28.0%` |
| 4p `succ=True`, `clean_seals_then_fv` | `2.7%` | **`7.3%`** | **`7.3%`** | `0.0%` | **`27.5%`** (`25.0%`) | `56.6%` | `28.0%` |

### 4.3 5–10p Council (`1,000` games each, `seed = 20261213`, `archetype_mix`)

Command:
```sh
PYTHONPATH=src python3 -m quorum simulate --players 5 --games 1000 --seed 20261213 --policy archetype_mix --jury-style mixed
```

| Players | Jury Style | Unique BF Exposure (`<=100%`) | Passive Goat F2 | Passive Goat Win | `ExecPriv` Reclaims | P2 Vetoes |
|---:|---|---:|---:|---:|---:|---:|
| 5 | `strategic` | `28.9%` | `71.0%` | `14.0%` | `1` | `1` |
| 5 | `mixed` | `28.9%` | `71.0%` | `25.6%` | `1` | `1` |
| 5 | `bitter` | `28.9%` | `71.0%` | `41.2%` | `1` | `1` |
| 7 | `strategic` | `30.1%` | `68.2%` | `1.4%` | `3` | `0` |
| 7 | `mixed` | `30.1%` | `68.2%` | `14.2%` | `3` | `0` |
| 7 | `bitter` | `30.1%` | `68.2%` | `43.8%` | `3` | `0` |
| 8 | `strategic` | `34.3%` | `73.6%` | `2.7%` | `3` | `1` |
| 8 | `mixed` | `34.3%` | `73.6%` | `21.3%` | `3` | `1` |
| 8 | `bitter` | `34.3%` | `73.6%` | `50.9%` | `3` | `1` |
| 10 | `strategic` | `42.9%` | `66.5%` | `1.4%` | `7` | `2` |
| 10 | `mixed` | `42.9%` | `66.5%` | `17.9%` | `7` | `2` |
| 10 | `bitter` | `42.9%` | `66.5%` | `51.5%` | `7` | `2` |

### 4.4 11–24p Multi-House Republic (`1,000` games each, `seed = 20261213`)

Command:
```sh
PYTHONPATH=src python3 -m quorum simulate --players 20 --games 1000 --seed 20261213 --policy bloc_test --bloc-placement same_house
```

| Topology | Days Total | Convergence Day | Cut #1 Wait | Cross-House Finales | Same-House 2p Bloc | Split-House 2p Bloc | Fair 2p Share |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11p (`2` Houses) | `8.0` | `2.0` | `1.0d` | `60.5%` | `16.1%` (`0.89×`) | `20.3%` (`1.12×`) | `18.2%` |
| 16p (`2` Houses) | `10.0` | `4.0` | `3.0d` | `54.5%` | `12.1%` (`0.97×`) | `14.5%` (`1.16×`) | `12.5%` |
| **20p (`2` Houses → Merge at 8)** | **`12.0`** | **`6.0`** | **`5.0d`** | **`54.7%`** | **`8.7%` (`0.87×`)** | **`12.4%` (`1.24×`)** | `10.0%` |
| 20p (`1` Single House baseline) | `18.0` | `10.0` | `9.0d` | `0.0%` | `8.3%` (`0.83×`) | — | `10.0%` |
| 24p (`3` Houses → Merge at 9) | `12.0` | `5.0` | `4.0d` | `73.3%` | `8.4%` (`1.01×`) | `9.7%` (`1.16×`) | `8.3%` |
