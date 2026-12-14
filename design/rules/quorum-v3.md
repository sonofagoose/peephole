# QUORUM — Working Rules v3.4

> **Status:** WORKING BASELINE; not yet validated in a human playtest. Incorporates the v3.4 first-principles equilibrium pass (`DL-0015`): unified Black File opening at The Quorum Flip + `#3 Censor` Redact, Knife-only Empty Suit clearance, Gold Phase-1 Seals expiring at The Flip (Living players only), consensual Living-human Trade-Only powers, Double Life unified `no_back_to_back` Knife + `per_player` Finale, and zero round-end dead-text Dispatches.
> **Built from:** v2.0 Playtest Kit (base) + v3.0 Surgical Patch, v3.1 election safety rulings (`DL-0007`), v3.2 designer locks + Shadow Duel symmetry (`DL-0008..0010`), v3.3 Double Life Succession & zero-TBD fixes (`DL-0011..0014`), and v3.4 first-principles equilibrium pass (`DL-0015`). v1 Master Doc is history.
> **Numbers** (timers, caps, penalties) are mirrored from [`data/v3/rules.toml`](../../data/v3/rules.toml).
> **Card text** lives only in [`data/v3/ministers.toml`](../../data/v3/ministers.toml) and
> [`data/v3/dispatches.toml`](../../data/v3/dispatches.toml). The print sheet
> [`playtests/kit/cards-v3.md`](../../playtests/kit/cards-v3.md) is generated from them (`make cards`).
> **`⚠ OQ-xxx`** marks an unresolved ambiguity. See [`open-questions.md`](../open-questions.md).
> Rulings adopted provisionally are labelled *Working ruling*.

---

## 0. The Five-Sentence Teach

1. Every round has 4 beats. **Slate:** up to 3 players run. **Ballot:** most votes takes the **Knife**, second-most takes the **Shield**. **Court:** 3 minutes of deals while the Investigator draws 2 Dispatches, plays 1 and secretly burns 1. **Cut:** the Investigator removes one unprotected player.
2. Your Minister power **can never be used on yourself** — you can only gift or sell it to a **consenting other Living human**.
3. Deals made right now are binding; promises about the future are not, unless you hand over your **Pact Seal** (Living players only; Gold Phase-1 Seals expire at The Flip). Break that promise and the Seal can be flipped to **BROKEN**.
4. When you're Cut you join **Parliament** and get **1 Ghost Ballot**; if you were Cut #1, you become **the Speaker**. Every Phase-1 burn stays sealed face-down in **The Black File** until Parliament opens it together at **The Quorum Flip**.
5. When **Dead ≥ Living** (or only 3 Living remain), the board **flips to Red**: the Dead elect the Living, there are no Shields, and at Final Two Parliament crowns the winner.

---

## 1. Components (Playtest Kit)

| Component | Qty | Notes |
|---|---:|---|
| Minister Placards (tents) | 7 (+3 optional) | Chairs 1–7 canonical; 8–10 provisional for 8–10p |
| Pact Seals (two-sided chips: Clean / BROKEN) | 3 per player | |
| Classified Dispatches | 16 (+2 for 8–10p) | Dual-mode: GOLD side and RED side |
| The Knife, The Shield, Speaker's Gavel | 1 each | Any tokens |
| Ghost Ballot tokens | 1 per player | |
| Board sheet | 1 | GOLD side "Cabinet" / RED side "Parliament", with a **Precedent Rail** (3 slots) and a **Black File** slot |
| Main Bowl + Tiebreak Cup | 1 each | Plus slips and pens; the First Victim gets a distinct **starred** slip |
| First-Call Token | 1 | Rotates clockwise each round |
| Timer | 1 | 3:00 Court / 1:30 Short Court / 1:00 Audiences |

---

## 2. Setup

1. Each player takes one Minister Placard and **3 Clean Pact Seals**. At 5–7p use Chairs `#1–#N` (`⚠ OQ-009`: fixed 1..N versus a draft).
2. Board **GOLD side up**. Leave the Precedent Rail empty.
3. Shuffle the 16 Dispatches (add 17–18 *Snap Purge* at 8–10p) and place a **public 16-card Dispatch Reference Sheet** visible to all players (`DL-0015`). Leave space for **The Black File** beside Parliament.
4. Place the Knife, Shield, Gavel, Main Bowl, Tiebreak Cup, slips and timer.
5. Give the **First-Call Token** to a random player.
6. *(Optional, first night only: Protocol 0, §9.1.)*

---

## 3. Phase 1: The 4-Beat Loop (GOLD side, ~7 min per round)

### Beat 1: The Slate (≈1 min)
- **Declaring:** Starting with the First-Call Token holder and going clockwise, each eligible Living player says **YES** or **NO** until **3** candidates are locked or everyone has answered. Pass the token clockwise at the end of the round.
- **Eligibility:** You may hold the Knife **once** in Phase 1. There is **no limit** on how many times you run (v3 removed the 3-run cap).
- **1 candidate:** wins the Knife unopposed. No Shield is awarded.
- **0 candidates:** **Compulsory Slate**. Every Knife-eligible Living player is on the ballot.

### Beat 2: The Ballot (≈1 min)
- Each Living player secretly writes **one candidate's Chair number** (no names) and drops it in the **Main Bowl**.
- **No self-voting.** You may never vote for your own Chair — or, in Double Life, for **any Chair you own (Public or Secret Protege)** or any Shadow Chair you nominated.
- Each Dead player drops an anonymous slip in the **Tiebreak Cup**. The First Victim uses the **starred** slip.
- **Ghost Ballot:** once per game, a Dead player may wrap their Ghost token around a candidate slip and put it in the **Main Bowl**. It counts as a full Living vote. Phase 1 only.
- **The Whip's** extra ballot (if granted) goes in the Main Bowl.
- **Public Dump:** the Speaker (a volunteer in Round 1) dumps the Main Bowl **face-up** and sorts the piles in plain view.
  - **#1 most votes → The Knife** (becomes the Investigator; clears Empty Suit; Phase-1 Knife used).
  - **#2 → The Shield**, but only if #2 has more than 0 votes **and** is untied (*Iron Shield* and *The Envoy* modify this). The Shield protects against the next Cut — it does **not** clear Empty Suit (`DL-0015`).
- **Tie for #1:**
  1. Dump the Tiebreak Cup, counting only slips for the tied leaders.
  2. Still tied: the tied leader on the First Victim's starred slip wins. If the pre-cast starred slip names a candidate eliminated by the Tiebreak Cup, the First Victim chooses directly among the remaining tied leaders (`DL-0014`).
  3. **Round 1** (empty Parliament): 30-second runoff. If still tied, the earliest declarer in First-Call order wins.

### Beat 3: The Court (3:00, and the timer NEVER pauses)
Everything below happens live, before time runs out:
- **Black File Draw (first 30s):** the Investigator secretly draws **2 Dispatches**, plays **1** using its **GOLD** side, and burns the other **face-down into The Black File**.
  - **Unified Black File (`DL-0015`):** All Phase-1 burns stay sealed face-down until **The Quorum Flip**, when Parliament opens the entire Black File together (except any burn permanently buried by `#3 Censor`'s Redact). Phase-2 burns stay sealed until post-Finale unless cracked. Cards `08 Open Gallery`, `14 Whistleblower`, `15 Audit the Vault`, `#2 Spymaster`, or a `Broken Receipt` can expose sealed burns earlier.
  - *Decree* → goes on the Precedent Rail (max **3**; when a 4th arrives, the Investigator picks one to remove). *Shock* → resolve, then discard.
  - *Alternative:* burn **both** cards face-down into The Black File to **Repeal** any 1 active Decree.
  - No Living player may look at The Black File unless granted by a card or `#2 Spymaster`.
- **Consensual Trade-Only Minister Powers (`DL-0015`):** each Living player may use their Minister power **once per round**, strictly on or for a **consenting OTHER Living human player** (never yourself, never an unrevealed Shadow Chair, never an unwilling target; `#1 Whip` may target a consenting Dead Parliament juror after the final Phase-1 election). Immediate trades (powers, repeals, handing over Seals) are **binding** once agreed aloud. `#2 Spymaster` (once per game) inspects **any** face-down Black File card and chooses to keep it secret OR flip it face-up permanently; `#3 Censor` suspends 1 active Decree through the end of the next round OR **Redacts** the card just burned so it stays permanently unreadable even at The Flip.
- **Pact Seals:** see §4. Living players only; the Investigator may **give or receive at most 1 Pact Seal per Court** (`⚠ OQ-001`), and all Gold Phase-1 Seals expire and return clean at **The Quorum Flip** (`DL-0015`).
- **Open table talk:** the Dead may talk, question, accuse and bluff freely from Parliament.

### Beat 4: The Cut & Gavel Call (≈1 min)
- When time runs out, the Investigator names **1 unprotected Living player**: not themselves, not the Shield holder, not anyone made immune by a card. If there's no legal target, see §7.1, "The Knife Always Cuts".
- The Cut player lays their placard flat across into Parliament and immediately:
  1. Takes **1 Ghost Ballot** (Phase 1 only).
  2. If this is **Cut #1**, takes **the Speaker's Gavel**: they run the clock, dump ballots and break ties for the rest of the game.
  3. *(At The Quorum Flip, Parliament opens every unredacted Phase-1 card in **The Black File** together; they may quote, warn about, or lie about it, never showing the cards to the Living.)*
- **Gavel Call (15s):** immediately after the Cut, anyone holding a Clean Seal they say was broken slams it down. The accuser gets 10s, the accused gets 10s, then Parliament votes by show of hands (the rest of the table in Round 1; the Speaker breaks ties). **Guilty** → the Seal flips to **BROKEN** and is pinned to the betrayer.
- **Flip check** (§5).

---

## 4. Pact Seals, Perjury & Broken Receipts

- **Future promises are non-binding.** To make one believable, a Living promiser hands **their own Clean Seal** to a **Living** promisee and states the terms aloud (`DL-0015`). Dead Parliament members cannot give or receive Pact Seals. *Working ruling* (`⚠ OQ-001`).
- **Honored & Flip Expiration:** the holder returns the Seal clean when honored. All unaccused **Gold Phase-1 Pact Seals automatically expire and return clean at The Quorum Flip** so Round 3 Red Court opens fresh (`DL-0015`).
- **Perjury:** only at the Gavel Call (§3, Beat 4). Never during Court.
- **Broken Receipt weapon (v3):** at any time before the Finale, the holder of a BROKEN Seal may **burn it** (remove it from the game) to do one of:
  - strip the betrayer's **Phase-1 Shield**, or
  - **veto** the betrayer's **Phase-2 Knife eligibility** for that election, or
  - force the betrayer to reveal **both drawn Dispatches** face-up (the betrayer must be the Investigator at the time).

  *Working ruling:* this list replaces v2's "ban from Slate" option (`⚠ OQ-004`). A burned Receipt no longer counts in the Finale.

---

## 5. The Quorum Flip & Phase 2 (RED side)

**Trigger:** the instant **Dead ≥ Living** OR **Living ≤ 3**, the Speaker flips the board to RED.

- **Black File Opens & Gold Seals Expire (`DL-0015`):** Parliament immediately opens every unredacted Phase-1 card in **The Black File** together (Phase-2 burns remain sealed until post-Finale unless cracked). All unaccused Gold Phase-1 Pact Seals expire and return clean.
- Decrees on the Rail at the moment of the Flip: `⚠ OQ-003` (keep their GOLD effect, switch to their RED effect, or clear). *Working ruling:* they stay and keep their **GOLD** text until repealed.
- **The Dead elect the Living.** Only Parliament votes, using the Public Dump. Unused Ghost Ballots are retired.
- **Every Living player is a candidate** except the **immediately previous Investigator** (no back-to-back).
- **No Shields.**
- **Round flow:**
  1. **Private Audiences:** each eligible Living player gets 60s alone with Parliament.
  2. **Parliament Ballot:** most votes takes the Knife.
     - **2-Dead Parliament split 1–1:** the **excluded previous Investigator** breaks the tie (v3; ends the 5p Speaker dictatorship).
     - Any other tie: instant runoff between the tied leaders, then the **First Victim** chooses.
  3. **Short Court (1:30):** the Investigator draws 2, plays 1 using its **RED** side and burns 1 face-down to The Black File (sealed until post-Finale unless cracked). Then **the Cut**.
- Repeat until **2 Finalists** remain.

---

## 6. The Finale

1. **Speeches & Q&A:** 60s pitch per Finalist, then 3 minutes of rapid-fire questions from Parliament.
2. **Vote:** each Parliament member drops 1 anonymous vote for the player they want to **win**. Public Dump.
3. **Modifiers** (bookkeeping never overturns a landslide):
   - **Broken Receipts:** a flat **−1** if the Finalist has **any** unburned Broken Receipt pinned to them. Does not stack.
   - **Empty Suit:** **−1** if the Finalist **never held The Knife** (`DL-0015`; `#2 Shield` grants Cut protection only).
4. **Tie:** the **First Victim** decides.

---

## 7. Priority Rules & Edge Cases

### 7.1 The Knife Always Cuts
If every other Living Chair is protected, protections yield in this order until a legal target exists:
1. *Immunity Pardon* (card 02) yields. *Working ruling:* v3 named "Diplomatic Immunity", a card that is no longer in the v3 deck (`⚠ OQ-002`).
2. The **extra** Shield granted by *Iron Shield* yields. The Investigator picks which tied Shield holder loses protection.
3. **Double Life Phase-1 only (`DL-0011`):** if Phase-1 Succession protects every remaining 1-dead player's Chair and the sole 0-dead player holds both the Knife and the regular `#2 Shield`, **the regular `#2 Shield` yields** so Phase-1 Succession is NEVER broken (`0%` pre-Flip double-eliminations).

The Investigator can never Cut themselves.

### 7.2 Rulings carried from v1 that still apply
- Forced candidacies (Compulsory Slate, Snap Purge) count toward the Phase-1 Knife limit and clear Empty Suit.
- The Shield protects against the **very next Cut**, including a Snap Purge Cut seconds later.
- Cutting the previous Investigator is legal (unless something protects them).
- Parliament may rule on spirit versus letter in a Perjury trial however it likes. That argument is a feature.
- The Dead may describe, exaggerate or lie about The Black File, but may never show it.
- Empty Suit is checked **per Chair** (matters in Double Life and Shadow Duel).
- A Blackmail Slate ban expires if it would leave no Phase-1 Knife-eligible
  candidate. A Phase-2 Broken Receipt veto cannot remove the last eligible
  candidate. If Snap Purge has no Knife-eligible Living Chair after the regular
  Cut, skip its forced ballot and keep the once-per-Chair limit. These safety
  rulings prevent election lockouts (`DL-0007`).

---

## 8. Modes by Player Count (The Identity Gradient)

Mode status comes from [`data/v3/modes.toml`](../../data/v3/modes.toml).

### 8.1 Council, 5–7p *(FLAGSHIP, 35–60 min)*
Everything above, with **1 human = 1 Chair**. No Snap Purge.

### 8.2 Full Council, 8–10p *(RETEST, 75–120 min or Slow Burn)*
- Add Dispatches 17–18 (*Snap Purge I & II*, including v3.3 Emergency Tribunal RED side `DL-0012`).
- Chairs 8–10 are **provisional** (`⚠ OQ-007`).
- **Six-Day Slow Burn:** 1 round = 1 real day. 10:00 AM Cut announced (except Day 1). 10:30 AM–4:50 PM Slate and campaigning. 5:00 PM ballot closes. 5:30 PM–9:59 AM the Overnight Court. The Phase-2 Investigator submits their Cut by 11:00 PM; it is announced at 10:00 AM.

### 8.3 Double Life, 3–4p *(RETEST, 30–45 min — v3.4 equilibrium pass `DL-0011`, `DL-0015`)*
Same rules, with these changes:
1. **Chairs:** 3p uses Chairs 1–6; 4p uses Chairs 1–8. Each player gets **1 Public Chair** (face-up: your seat and active power) and **1 Secret Protege** (face-down, dealt from the remaining Shadow Chairs).
2. **Unified No Back-to-Back Knife (`DL-0015`):** Instead of once-per-Phase-1 per Chair, no Chair may hold the Knife two rounds in a row (keeps Phase-1 Slates wide open without collapsing Round 3).
3. **Shadow Chair control & Free Shadow Powers (`DL-0011`, `DL-0015`):** any Living player may nominate a Shadow Chair. If it wins the Knife, **whoever nominated it** wields the Knife and the Black File draw. Any Living player may trigger an unrevealed Shadow Chair's Trade-Only power **once per round for FREE (0 Seals)** for a **consenting OTHER Living human player** (never yourself, never an unrevealed Shadow Chair, never an unwilling target).
4. **Phase-1 Ownership Self-Vote Ban (`DL-0011`, `DL-0015`):** in Phase 1 — **including the Round 2+ Tiebreak Cup** — you may NEVER vote for **any Chair you own (Public Chair OR Secret Protege)** or any Shadow Chair you nominated. (If you own every candidate on a 2-chair Slate, you abstain.) In **Phase 2 and the Finale**, you **MAY** vote for your own Living Chair in Parliament.
5. **Shock Reveal:** when a Shadow Chair is Cut, its owner flips their Protege face-up and enters Parliament with that Chair (becomes Speaker if it's Cut #1), **while their Public Seat is still alive**. When your Public Seat is Cut first, your Secret Protege remains face-down until targeted (Succession Bounce) or until The Flip (when all surviving Proteges reveal as Public Seats for Phase 2).
6. **No Ghost stacking (v3):** you only get a Ghost Ballot when your **Public Seat** dies.
7. **Phase-1 Succession (`Succession > #2 Shield`, `DL-0011`):** before the Flip, a player who already owns 1 Dead Chair **cannot lose their second**. If the Investigator targets that player's hidden Protege, it flips face-up and becomes their new Living Public Seat (**Succession Bounce**). The Investigator must then Cut a Chair belonging to a player with **0 Dead Chairs** — and if the sole 0-dead player holds both the Knife and the regular `#2 Shield`, **their `#2 Shield` yields** so they must cut their own second Chair (`0%` pre-Flip double-eliminations; every player reaches The Flip at `1L/1D`, so Coup is impossible and omitted).
8. **Phase 2 & Per-Player Finale (`DL-0015`):** each human with at least 1 Dead Chair casts **1 Parliament vote per human** (including Finalists in the Finale). At Final Two, apply `-1` Empty Suit (Knife-only) and `-1` Broken Receipt.
9. **Finale tiebreak (`DL-0011`, `DL-0015`):** 3p uses **most Active Offices (total Knives + Shields earned across both of your Chairs)**, then the First Victim. Under `per_player` voting, 3p Finales split `2–1` raw so Empty Suit, Broken Receipts, and Active Offices regularly decide outcomes instead of being drowned out by a `3–1` solo kingmaker. 4p uses the First Victim.

### 8.4 Big Brother Republic, 11–20+p *(LOCKED TOPOLOGY `DL-0009`; cross-House Gallery rules open `⚠ OQ-016`)*
Time scales with headcount (no gong, no speedrun): **1 round = 1 real day**. At 20 players, **Two 10-Seat Houses** run in parallel, sharing one Parliament chat from Day 1. When each House reaches 4 survivors (Day 6, 8 Living / 12 Dead), they **merge into one 8-seat Supreme House** for Days 7–12 (12 days total). Parallel House execution is simulated in `src/quorum/republic.py`; cross-House Gallery powers and 11p/21+ details remain open (`⚠ OQ-016`, `⚠ OQ-022`).

### 8.5 Shadow Duel, 2p *(EXPERIMENTAL — symmetry balanced in v3.2 `DL-0010`; human booth test pending `⚠ OQ-013`)*
- **Setup:** 8 Chairs. Deal **3 Backing cards** face-down to each player and **2 to the Vault** (unaligned). Each player gets 3 Clean Seals.
  - **Opening Vault Peek (P1 komi):** Before Round 1 starts, **P1 secretly peeks at 1 of the 2 Vault cards** and returns it face-down.
- **Turn Order (`Snake ABBA-AB`):** Phase 1 active order is **P0, P1, P1, P0** (Rounds 1–4); Phase 2 active order is **P0, P1** (Rounds 5–6).
- **Phase 1 (Rounds 1–4):**
  - **Slate:** the active player names 3 Living Chairs (at least 1 Knife-eligible).
  - **I Cut, You Choose:** the opponent puts the **Knife** on 1 eligible Chair of the 3 and the **Shield** on a second.
  - **Court (1:30):** the active player wields the Knife: draws 2, plays 1, burns 1. Either player may activate any Living Chair's power (except the Knife Chair's, and never on itself) by handing 1 Clean Seal to the opponent. The non-active player may pay 1 Seal to the active player to inspect the card just burned.
  - **Cut:** the active player cuts 1 unprotected Chair. Backing stays secret. Cut #1 is the First Victim.
- **Flip at 4 Living / 4 Dead:** board to RED, and **The Black File is flipped face-up**. Any Seal-backed lie it proves flips that Seal to BROKEN.
- **Phase 2 (Rounds 5–6: P0 active R5, P1 active R6):**
  - **Simultaneous blind Audience bids with Fortify Lock:** each player secretly picks one Dead Chair and a Seal bid. Swinging an unswung Chair costs 1 Seal; re-swinging an opponent's unlocked Chair costs 2 Seals. If both pick the same Chair, the higher bid wins and pays; on a tie both bids bounce and nobody pays. **Fortify Lock:** if you win a bid on your **own** unswung Dead Chair, flip its Backing card face-up to **lock** it permanently to your side (it can never be re-swung).
  - The **non-active** player assigns the Knife to any eligible Living Chair (no back-to-back). The active player cuts 1 other Chair.
- **Finale (2 Living / 6 Dead):** reveal all remaining Backing and Vault cards.
  - **Coup:** if one player owns both Finalists, or owns one and the other is Vault, that player wins.
  - Otherwise each Dead Chair votes for its owner, or for whoever swung/fortified it (unswung Vault Chairs abstain). Apply −1 Empty Suit per Finalist Chair.
  - **Tie (Speaker Succession Cascade):** whoever controls **Cut #1 (First Victim)** wins. If Cut #1 is an unswung Vault Chair, cascade down Cut #2 → Cut #3 → ... until a controlled/owned Dead Chair breaks the tie (fallback: most remaining Clean Seals).

---

## 9. Optional & Parked Modules

### 9.1 Protocol 0: First-Night Envelope *(LOCKED OPTIONAL ONLY `DL-0008`)*
QUORUM is standalone pure political game theory; Protocol 0 stays strictly as an optional first-night envelope, never a core dependency. If used on a group's first night, deal everyone a folded slip reading `CLEAN — FIND THE MOLE` and place a sealed envelope reading `THE FILE WAS EMPTY. THERE WAS NEVER A MOLE.` Open it after the winner is crowned.

### 9.2 Parked (cut from the base game in v2; candidates for expansions)
Anonymous Leaks · formal Subpoenas · Custom Law Tiles · the 12 Black Mandates (Envelope II) · The Black Book and Incumbent's Collar (legacy) · the 20p synced-gong Fractal Republic. Full text is in the [v1 Master Doc](../../archive/source/QUORUM_The_Mole_Master_Design_Document.md) (§§4.2, 4.4, 5.4, 6.3). See `⚠ OQ-015`.
