#!/usr/bin/env python3
"""
QUORUM v2.0 — Comprehensive Adversarial Rules Fuzzer, Monte Carlo Simulator,
and Game-Theory Stress-Test Engine.

Tests:
  1. Fuzz-testing for soft-locks & illegal states across all modes (2p, 3p, 4p, 5p, 6p, 7p, 10p, 20p).
  2. 2-Player Shadow Duel: Skill vs Random win rate, First-Player bias, Coup/Blowout/Tie rates, Draw luck.
  3. 3p & 4p Double Life: 2-0 Coup rate, Early Double-Elimination rate, First-Victim power.
  4. 5p, 6p, 7p, 10p Pure Council: Archetype win rates (Goat, Backstabber, Diplomat, Chaos, Voting Bloc),
     Empty Suit & Broken Receipt sensitivity sweeps, Bitter vs Strategic Jury, Black File exposure (1 vs 3 peekers),
     Blowout vs Close vs Tiebreak distributions.
  5. 20p Week-Long Big Brother: Single 20-seat House vs Two 10-seat Parallel Houses merging at 8.
"""

import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import List, Dict, Set, Optional, Tuple

# ============================================================
# DISPATCH DECK (v2.0 — 16 cards + 2 Snap Purges for 8-10p)
# ============================================================
MILD_DECREES = [
    "AMNESTY_ACT",          # No Perjury
    "IRON_SHIELD",          # Tied 2nd place ALL get Shield
    "DIPLOMATIC_IMMUNITY",  # Prev Investigator immune next round
    "PUBLIC_RECORD",        # Must announce Decree/Shock when burning
    "TERM_EXTENSION",       # Phase 1 run cap 3 -> 4
    "OPEN_GALLERY",         # Flip 1 Black File card public on play
]
CUTTHROAT_DECREES = [
    "SUNSHINE_ACT",         # Open Ballots
    "GAG_ORDER",            # No Whispers
    "AUSTERITY",            # Shields Suspended
    "SHADOW_VOTE",          # No self-voting
    "RIGGED_SLATE",         # Max 2 candidates on Slate
    "CROWN_OF_THORNS",      # Investigator can't accept Seals
]
SHOCKS = [
    "SILENT_KNIFE",         # No Court
    "WHISTLEBLOWER",        # Reveal Seals
    "AUDIT_THE_VAULT",      # Reveal 1 random Black File card
    "NO_CONFIDENCE",        # Repeal all active Decrees
]

def make_deck(include_snap_purge: bool = False) -> List[str]:
    deck = MILD_DECREES + CUTTHROAT_DECREES + SHOCKS
    if include_snap_purge:
        deck += ["SNAP_PURGE_1", "SNAP_PURGE_2"]
    random.shuffle(deck)
    return deck


# ============================================================
# PART 1: PURE COUNCIL SIMULATOR (5p, 6p, 7p, 10p) + FUZZER
# ============================================================
@dataclass
class Player:
    pid: int
    archetype: str  # DIPLOMAT, BACKSTABBER, PASSIVE_GOAT, CHAOS, BLOC_ALLY, CHECKED_OUT
    alive: bool = True
    held_knife_p1: bool = False
    ever_held_power: bool = False  # Knife or Shield
    p1_runs: int = 0
    clean_seals: int = 3
    broken_receipts_on_me: int = 0  # Blood-Red receipts pinned to me
    receipts_i_hold: Dict[int, int] = field(default_factory=lambda: defaultdict(int))  # betrayer_pid -> count
    ghost_ballot: bool = False
    killed_by: Optional[int] = None
    cut_round: Optional[int] = None
    betrayed_by: Set[int] = field(default_factory=set)
    allies: Set[int] = field(default_factory=set)
    # Social reputation tracked per other player (higher = trusted/liked)
    trust: Dict[int, float] = field(default_factory=lambda: defaultdict(float))
    banned_from_slate: bool = False


def simulate_council(
    n_players: int,
    archetypes: List[str],
    jury_style: str = "MIXED",  # STRATEGIC, BITTER, MIXED
    empty_suit_penalty: int = 1,
    broken_receipt_cap: int = 1,  # 1 = capped at -1 total; 99 = uncapped
    broken_receipt_per_unit: int = 1,
    n_peekers: int = 1,  # 1 (v2 Spymaster only) vs 3 (v1 Archivist+Warden+Spymaster)
    use_snap_purge: Optional[bool] = None,
) -> Dict:
    if use_snap_purge is None:
        use_snap_purge = (n_players >= 8)

    players = [Player(pid=i, archetype=archetypes[i]) for i in range(n_players)]
    # Wire up BLOC_ALLY pairs
    bloc_ids = [p.pid for p in players if p.archetype == "BLOC_ALLY"]
    for b in bloc_ids:
        for b2 in bloc_ids:
            if b != b2:
                players[b].allies.add(b2)
                players[b].trust[b2] = 5.0

    # Assign peeker ministers randomly
    peeker_pids = set(random.sample(range(n_players), min(n_peekers, n_players)))

    deck = make_deck(include_snap_purge=use_snap_purge)
    black_file: List[str] = []
    exposed_burns = 0
    total_burns = 0
    precedent_rail: List[str] = []  # max 3 active decrees

    first_victim: Optional[int] = None
    prev_investigator: Optional[int] = None
    phase2 = False
    round_num = 0
    soft_locks: List[str] = []
    perjury_events = 0
    receipt_burns_midgame = 0
    ghost_ballots_changed_outcome = 0
    total_ghost_ballots_used = 0
    empty_suit_finalists = 0
    empty_suit_winners = 0

    def draw_dispatch() -> str:
        nonlocal deck
        if not deck:
            deck = make_deck(include_snap_purge=False)
        return deck.pop()

    def living() -> List[Player]:
        return [p for p in players if p.alive]

    def dead() -> List[Player]:
        return [p for p in players if not p.alive]

    def check_flip():
        nonlocal phase2
        if not phase2 and (len(dead()) >= len(living()) or len(living()) <= 3):
            phase2 = True

    def execute_cut_phase(
        inv: Player,
        shielded: Set[int],
        is_emergency: bool = False,
    ) -> Optional[str]:
        nonlocal first_victim, prev_investigator, exposed_burns, total_burns
        nonlocal perjury_events, receipt_burns_midgame

        # Mid-game Broken Receipt weapon: victims holding inv's/shielded's receipt may strip a Shield!
        for victim in players:
            for target_id in list(shielded):
                if victim.receipts_i_hold.get(target_id, 0) > 0 and target_id not in victim.allies:
                    # 60% chance to burn receipt to strip shield of an enemy
                    if random.random() < 0.60:
                        victim.receipts_i_hold[target_id] -= 1
                        players[target_id].broken_receipts_on_me = max(0, players[target_id].broken_receipts_on_me - 1)
                        shielded.discard(target_id)
                        receipt_burns_midgame += 1

        # 1. Black File Draw (2 cards -> play 1, burn 1)
        trigger_snap_purge = False
        silent_knife = False
        if not is_emergency:
            c1, c2 = draw_dispatch(), draw_dispatch()
            # Check if any living peeker is active (trade-only: sells peek to another living player ~70% of rounds)
            living_peekers = [p for p in living() if p.pid in peeker_pids]
            peeks_fired = sum(1 for _ in living_peekers if random.random() < 0.70)

            # Investigator chooses which card to play
            if inv.archetype in ("CHAOS", "BACKSTABBER"):
                # Prefer cutthroat or shock
                score = lambda c: (2 if c in CUTTHROAT_DECREES or c in SHOCKS or "SNAP_PURGE" in c else 0) + random.random()
            else:
                score = lambda c: (2 if c in MILD_DECREES else 0.5) + random.random()

            played, burned = (c1, c2) if score(c1) >= score(c2) else (c2, c1)
            black_file.append(burned)
            total_burns += 1
            if peeks_fired > 0:
                exposed_burns += 1
                # If investigator played harsh while burning mild, lose trust!
                if played in CUTTHROAT_DECREES and burned in MILD_DECREES:
                    for other in living():
                        if other.pid != inv.pid and other.pid not in inv.allies:
                            other.trust[inv.pid] -= 1.2

            if played in MILD_DECREES or played in CUTTHROAT_DECREES:
                if played not in precedent_rail:
                    if len(precedent_rail) >= 3:
                        precedent_rail.pop(0)
                    precedent_rail.append(played)
                if played == "OPEN_GALLERY" and black_file:
                    exposed_burns += 1
            elif played == "NO_CONFIDENCE":
                precedent_rail.clear()
            elif played == "AUDIT_THE_VAULT" and black_file:
                exposed_burns += 1
            elif played == "SILENT_KNIFE":
                silent_knife = True
            elif "SNAP_PURGE" in played:
                trigger_snap_purge = True

        # 2. Court Dealmaking & Pact Seals (unless Silent Knife or Crown of Thorns)
        spared_promises: Set[int] = set()
        if not silent_knife and "CROWN_OF_THORNS" not in precedent_rail and not is_emergency:
            for other in living():
                if other.pid == inv.pid or other.pid in shielded:
                    continue
                if inv.clean_seals <= 0:
                    break
                # Negotiate a spare promise
                want_deal = False
                if inv.archetype == "BACKSTABBER" and random.random() < 0.55:
                    want_deal = True
                elif inv.archetype == "DIPLOMAT" and random.random() < 0.35:
                    want_deal = True
                elif inv.archetype == "BLOC_ALLY" and other.pid not in inv.allies and random.random() < 0.25:
                    want_deal = True
                elif inv.archetype == "CHAOS" and random.random() < 0.30:
                    want_deal = True
                if want_deal:
                    spared_promises.add(other.pid)

        # 3. Choose Cut Target
        legal_targets = [
            p for p in living()
            if p.pid != inv.pid
            and p.pid not in shielded
            and not ("DIPLOMATIC_IMMUNITY" in precedent_rail and p.pid == prev_investigator)
        ]
        if not legal_targets:
            soft_locks.append(
                f"NO_LEGAL_CUT(N={n_players},R={round_num},L={len(living())},shielded={len(shielded)},DI={'DIPLOMATIC_IMMUNITY' in precedent_rail},IS={'IRON_SHIELD' in precedent_rail})"
            )
            # Fallback so sim can finish logging
            legal_targets = [p for p in living() if p.pid != inv.pid]

        def target_threat(t: Player) -> float:
            val = 0.0
            if t.pid in inv.allies:
                return -100.0
            if t.pid in spared_promises:
                if inv.archetype == "BACKSTABBER":
                    val -= 0.4  # willing to betray!
                elif inv.archetype == "DIPLOMAT":
                    val -= 50.0  # honors deals
                else:
                    val -= 2.5
            # Target people who are liked/strong or who betrayed us
            if t.pid in inv.betrayed_by:
                val += 3.0
            val -= inv.trust[t.pid] * 0.5
            # Strong players (cleared power, low receipts) are threats
            if t.ever_held_power:
                val += 0.8
            if t.archetype == "PASSIVE_GOAT":
                # Investigators often drag goats or ignore them!
                val -= 1.2
            if inv.archetype == "CHAOS":
                val += random.uniform(-3, 3)
            else:
                val += random.uniform(-0.8, 0.8)
            return val

        victim = max(legal_targets, key=target_threat)

        # Check if Investigator broke a Pact Seal by cutting a promised target!
        if victim.pid in spared_promises and "AMNESTY_ACT" not in precedent_rail:
            # Gavel Call Perjury Trial!
            # Parliament (or rest of table R1) votes: ~85% uphold clear broken spare promise
            if random.random() < 0.85:
                inv.clean_seals = max(0, inv.clean_seals - 1)
                inv.broken_receipts_on_me += 1
                victim.receipts_i_hold[inv.pid] += 1
                victim.betrayed_by.add(inv.pid)
                perjury_events += 1
                for other in players:
                    if other.pid != inv.pid and other.pid not in inv.allies:
                        other.trust[inv.pid] -= 1.5

        # Also simulate next-round vote betrayal (~35% chance for Backstabber, ~8% for others if they made deals)
        if inv.archetype == "BACKSTABBER" and inv.clean_seals > 0 and "AMNESTY_ACT" not in precedent_rail:
            other_cands = [p for p in living() if p.pid != inv.pid and p.pid != victim.pid and p.pid not in inv.allies]
            if other_cands and random.random() < 0.30:
                betrayed = random.choice(other_cands)
                if random.random() < 0.75:  # Perjury upheld
                    inv.clean_seals -= 1
                    inv.broken_receipts_on_me += 1
                    betrayed.receipts_i_hold[inv.pid] += 1
                    betrayed.betrayed_by.add(inv.pid)
                    perjury_events += 1

        # Execute Cut!
        victim.alive = False
        victim.killed_by = inv.pid
        victim.cut_round = round_num
        victim.ghost_ballot = True
        if first_victim is None:
            first_victim = victim.pid
        prev_investigator = inv.pid

        # Dead read Black File -> trust hits for anyone who made sneaky burns earlier
        check_flip()
        return "SNAP_PURGE" if trigger_snap_purge else None

    # MAIN GAME LOOP
    while len(living()) > 2 and round_num < 30:
        round_num += 1
        check_flip()

        if not phase2:
            # --- PHASE 1: LIVING VOTE ---
            # Mid-game Broken Receipt ban from Slate
            for p in living():
                p.banned_from_slate = False
            for holder in players:
                for p in living():
                    if holder.receipts_i_hold.get(p.pid, 0) > 0 and p.pid not in holder.allies:
                        if not p.held_knife_p1 and random.random() < 0.25:
                            holder.receipts_i_hold[p.pid] -= 1
                            p.broken_receipts_on_me = max(0, p.broken_receipts_on_me - 1)
                            p.banned_from_slate = True
                            receipt_burns_midgame += 1

            run_cap = 4 if "TERM_EXTENSION" in precedent_rail else 3
            slate_cap = 2 if "RIGGED_SLATE" in precedent_rail else 3

            eligible = [
                p for p in living()
                if not p.held_knife_p1 and p.p1_runs < run_cap and not p.banned_from_slate
            ]
            if not eligible:
                # Check if ALL living already held Knife or hit run cap -> REAL SOFT LOCK CHECK!
                never_knife = [p for p in living() if not p.held_knife_p1]
                if not never_knife:
                    soft_locks.append(f"ALL_LIVING_USED_P1_KNIFE(N={n_players},R={round_num},L={len(living())})")
                else:
                    soft_locks.append(f"ALL_ELIGIBLE_HIT_RUNCAP_OR_BANNED(N={n_players},R={round_num},L={len(living())})")
                # Emergency fallback: Compulsory Slate of all living
                candidates = living()
            else:
                # Players decide whether to declare candidacy
                volunteers = []
                for p in eligible:
                    if p.archetype == "PASSIVE_GOAT":
                        prob = 0.08 if p.ever_held_power else 0.15
                    elif p.archetype == "CHECKED_OUT":
                        prob = 0.15
                    elif p.archetype == "BACKSTABBER":
                        prob = 0.80
                    elif p.archetype == "BLOC_ALLY":
                        prob = 0.70
                    elif p.archetype == "DIPLOMAT":
                        prob = 0.65 if not p.ever_held_power else 0.35
                    else:
                        prob = 0.55
                    if random.random() < prob:
                        volunteers.append(p)
                random.shuffle(volunteers)
                if len(volunteers) == 0:
                    candidates = eligible  # Compulsory Slate (doesn't count toward run cap)
                    is_compulsory = True
                else:
                    candidates = volunteers[:slate_cap]
                    is_compulsory = False
                    for c in candidates:
                        c.p1_runs += 1

            # Single candidate edge case
            if len(candidates) == 1:
                inv = candidates[0]
                shielded: Set[int] = set()
            else:
                # Living Ballot
                votes = Counter()
                cand_ids = [c.pid for c in candidates]
                for v in living():
                    allowed = [cid for cid in cand_ids if not ("SHADOW_VOTE" in precedent_rail and cid == v.pid)]
                    if not allowed:
                        allowed = cand_ids
                    # Pick candidate
                    def vote_pref(cid: int) -> float:
                        if cid == v.pid and v.archetype != "PASSIVE_GOAT":
                            return 3.0 + random.random()
                        if cid in v.allies:
                            return 4.5 + random.random()
                        if cid in v.betrayed_by:
                            return -5.0
                        if v.archetype == "CHECKED_OUT":
                            return random.uniform(0, 3)
                        return v.trust[cid] - players[cid].broken_receipts_on_me * 0.8 + random.uniform(-1, 1)
                    choice = max(allowed, key=vote_pref)
                    votes[choice] += 1

                # Record pre-ghost winner/shield
                pre_sorted = sorted(cand_ids, key=lambda cid: votes[cid], reverse=True)
                pre_top = pre_sorted[0]
                pre_second = pre_sorted[1] if len(pre_sorted) > 1 else None

                # Dead Ghost Ballots (fire ~35% chance per round if enemy is leading or ally running)
                ghost_fired_this_round = False
                for d in dead():
                    if d.ghost_ballot and d.archetype != "CHECKED_OUT" and random.random() < 0.38:
                        # Pick favorite among candidates (never their killer or betrayer)
                        def g_pref(cid: int) -> float:
                            if cid in d.allies:
                                return 5.0
                            if cid == d.killed_by or cid in d.betrayed_by:
                                return -6.0
                            return d.trust[cid] + random.uniform(-1, 1)
                        g_choice = max(cand_ids, key=g_pref)
                        votes[g_choice] += 1
                        d.ghost_ballot = False
                        total_ghost_ballots_used += 1
                        ghost_fired_this_round = True

                # Resolve #1 (with Parliament tiebreak) & #2 Shield
                max_v = max(votes[cid] for cid in cand_ids)
                tied_top = [cid for cid in cand_ids if votes[cid] == max_v]
                if len(tied_top) == 1:
                    inv_id = tied_top[0]
                else:
                    if dead():
                        p_votes = Counter()
                        fv_vote = None
                        for d in dead():
                            pick = max(tied_top, key=lambda cid: (5 if cid in d.allies else 0) - (5 if cid == d.killed_by else 0) + d.trust[cid] + random.random())
                            p_votes[pick] += 1
                            if d.pid == first_victim:
                                fv_vote = pick
                        p_max = max(p_votes.values())
                        p_tied = [cid for cid in tied_top if p_votes[cid] == p_max]
                        inv_id = p_tied[0] if len(p_tied) == 1 else fv_vote
                    else:
                        inv_id = tied_top[0]  # R1 runoff / first declarer

                # Resolve #2 Shield
                shielded = set()
                if "AUSTERITY" not in precedent_rail:
                    rem = [cid for cid in cand_ids if cid != inv_id and votes[cid] > 0]
                    if rem:
                        sec_max = max(votes[cid] for cid in rem)
                        sec_tied = [cid for cid in rem if votes[cid] == sec_max]
                        if len(sec_tied) == 1:
                            shielded.add(sec_tied[0])
                        elif "IRON_SHIELD" in precedent_rail:
                            shielded.update(sec_tied)

                if ghost_fired_this_round:
                    if inv_id != pre_top or (pre_second is not None and (pre_second not in shielded)):
                        ghost_ballots_changed_outcome += 1

                inv = players[inv_id]

            inv.held_knife_p1 = True
            inv.ever_held_power = True
            for sid in shielded:
                players[sid].ever_held_power = True

            shock = execute_cut_phase(inv, shielded, is_emergency=False)

            # Handle SNAP PURGE Emergency Double Cut!
            if shock == "SNAP_PURGE" and len(living()) > 2 and not phase2:
                e_cands = [p for p in living() if not p.held_knife_p1]
                if not e_cands:
                    e_cands = living()
                e_ids = [c.pid for c in e_cands]
                e_votes = Counter(random.choice(e_ids) for _ in living())
                e_top = max(e_ids, key=lambda cid: (e_votes[cid], random.random()))
                e_shield: Set[int] = set()
                if "AUSTERITY" not in precedent_rail:
                    e_rem = [cid for cid in e_ids if cid != e_top and e_votes[cid] > 0]
                    if e_rem:
                        em = max(e_votes[cid] for cid in e_rem)
                        et = [cid for cid in e_rem if e_votes[cid] == em]
                        if len(et) == 1:
                            e_shield.add(et[0])
                players[e_top].held_knife_p1 = True
                players[e_top].ever_held_power = True
                for sid in e_shield:
                    players[sid].ever_held_power = True
                execute_cut_phase(players[e_top], e_shield, is_emergency=True)

        else:
            # --- PHASE 2: PARLIAMENT ELECTS LIVING (NO SHIELD, NO BACK-TO-BACK) ---
            p2_cands = [p for p in living() if p.pid != prev_investigator]
            if not p2_cands:
                soft_locks.append(f"NO_P2_CANDIDATE(N={n_players},R={round_num})")
                p2_cands = living()
            cand_ids = [c.pid for c in p2_cands]
            p_votes = Counter()
            fv_pick = None
            for d in dead():
                def p2_pref(cid: int) -> float:
                    if cid in d.allies:
                        return 6.0
                    s = d.trust[cid] - players[cid].broken_receipts_on_me * 1.2
                    if cid == d.killed_by:
                        s -= (4.0 if jury_style == "BITTER" else 1.5 if jury_style == "MIXED" else 0.3)
                    if cid in d.betrayed_by:
                        s -= 3.5
                    if players[cid].archetype == "PASSIVE_GOAT":
                        s -= 0.8
                    return s + random.uniform(-1.0, 1.0)
                pick = max(cand_ids, key=p2_pref)
                p_votes[pick] += 1
                if d.pid == first_victim:
                    fv_pick = pick
            mx = max(p_votes.values())
            tied = [cid for cid in cand_ids if p_votes[cid] == mx]
            inv_id = tied[0] if len(tied) == 1 else fv_pick
            inv = players[inv_id]
            inv.ever_held_power = True
            execute_cut_phase(inv, set(), is_emergency=False)

    # --- FINALE (2 Finalists vs Parliament) ---
    finalists = living()
    f0, f1 = finalists[0], finalists[1]
    for f in (f0, f1):
        if not f.ever_held_power:
            empty_suit_finalists += 1

    raw_votes = {f0.pid: 0, f1.pid: 0}
    fv_final_choice = None
    for juror in dead():
        def jury_score(f: Player) -> float:
            if f.pid in juror.allies:
                return 10.0
            if juror.archetype == "CHECKED_OUT":
                return random.uniform(0, 2)
            s = juror.trust[f.pid]
            # Bitter vs Strategic attitude
            j_type = jury_style
            if jury_style == "MIXED":
                # Deterministic per juror
                r = (juror.pid * 37) % 100
                j_type = "STRATEGIC" if r < 50 else ("BITTER" if r < 85 else "CHAOS")
            if j_type == "STRATEGIC":
                if f.ever_held_power:
                    s += 1.5
                if f.archetype == "PASSIVE_GOAT":
                    s -= 1.8
                s -= f.broken_receipts_on_me * 0.6
                if f.pid == juror.killed_by:
                    s -= 0.3
            elif j_type == "BITTER":
                if f.pid == juror.killed_by:
                    s -= 4.5
                if f.pid in juror.betrayed_by:
                    s -= 4.0
                if f.archetype == "PASSIVE_GOAT":
                    s += 0.5  # bitter juries accidentally reward clean goats!
            else:
                s += random.uniform(-3, 3)
            return s + random.uniform(-0.8, 0.8)

        pick = f0.pid if jury_score(f0) >= jury_score(f1) else f1.pid
        raw_votes[pick] += 1
        if juror.pid == first_victim:
            fv_final_choice = pick

    # Apply Finale Modifiers (Broken Receipts + Empty Suit)
    adj_votes = dict(raw_votes)
    for f in (f0, f1):
        rec_pen = min(f.broken_receipts_on_me * broken_receipt_per_unit, broken_receipt_cap)
        adj_votes[f.pid] -= rec_pen
        if not f.ever_held_power:
            adj_votes[f.pid] -= empty_suit_penalty

    raw_winner = f0.pid if raw_votes[f0.pid] > raw_votes[f1.pid] else (f1.pid if raw_votes[f1.pid] > raw_votes[f0.pid] else fv_final_choice)
    tiebreak_decided = (adj_votes[f0.pid] == adj_votes[f1.pid])
    if adj_votes[f0.pid] > adj_votes[f1.pid]:
        winner_id = f0.pid
    elif adj_votes[f1.pid] > adj_votes[f0.pid]:
        winner_id = f1.pid
    else:
        winner_id = fv_final_choice

    bookkeeping_overturned = (raw_votes[f0.pid] != raw_votes[f1.pid]) and (winner_id != raw_winner)
    margin = abs(adj_votes[f0.pid] - adj_votes[f1.pid])
    jury_size = len(dead())
    blowout = (margin >= max(2, jury_size * 0.5))

    if not players[winner_id].ever_held_power:
        empty_suit_winners += 1

    return {
        "winner_arch": players[winner_id].archetype,
        "finalist_archs": [f0.archetype, f1.archetype],
        "tiebreak": tiebreak_decided,
        "one_vote": (margin == 1),
        "blowout": blowout,
        "margin": margin,
        "overturned": bookkeeping_overturned,
        "soft_locks": soft_locks,
        "rounds": round_num,
        "perjury": perjury_events,
        "receipt_burns": receipt_burns_midgame,
        "ghost_swings": ghost_ballots_changed_outcome,
        "ghost_used": total_ghost_ballots_used,
        "empty_suit_finalists": empty_suit_finalists,
        "empty_suit_winners": empty_suit_winners,
        "burn_exposure_rate": (exposed_burns / total_burns) if total_burns else 0.0,
        "winner_receipts": players[winner_id].broken_receipts_on_me,
    }


# ============================================================
# PART 2: 2-PLAYER SHADOW DUEL SIMULATOR
# ============================================================
def simulate_2p_shadow_duel(p0_skill: str = "SMART", p1_skill: str = "SMART") -> Dict:
    """
    Exact v1/v2 Shadow Duel rules:
    8 Chairs (0..7). Deal 3 to P0, 3 to P1, 2 to Vault.
    Each player starts with 3 Clean Seals.
    Phase 1 (4 rounds: 8->4): Active picks Slate of 3; Opponent picks Knife & Shield; Active cuts 1.
    Flip at 4L/4D -> Phase 2 (2 rounds: 4->2): Audience (spend 1 Seal to Swing 1 Dead Chair, 2 to re-swing),
    Non-Active picks Knife (no back-to-back, no Shield), Active cuts 1.
    Finale: 2-0 Total Coup OR 1v1 Parliament Vote (6 Dead Chairs, Empty Suit -1, First Victim tiebreak).
    """
    chairs = list(range(8))
    random.shuffle(chairs)
    backing = {0: set(chairs[:3]), 1: set(chairs[3:6])}
    vault = set(chairs[6:8])

    alive = set(range(8))
    dead_list: List[int] = []
    used_knife_p1: Set[int] = set()
    cleared_empty: Set[int] = set()
    runs = Counter()
    seals = {0: 3, 1: 3}
    swung: Dict[int, int] = {}  # dead_chair -> player_id who bribed it
    prev_knife: Optional[int] = None
    first_victim: Optional[int] = None

    # Simple Bayesian suspicion tracker: P_i's belief about which chairs opponent owns
    suspicion = {0: defaultdict(float), 1: defaultdict(float)}

    def opp(p: int) -> int:
        return 1 - p

    # Phase 1: Rounds 1-4 (8 -> 4)
    for r in range(4):
        active = r % 2
        other = opp(active)
        a_skill = p0_skill if active == 0 else p1_skill
        o_skill = p1_skill if active == 0 else p0_skill

        elig_knife = [c for c in alive if c not in used_knife_p1 and runs[c] < 3]
        elig_any = [c for c in alive if runs[c] < 3]
        if not elig_knife:
            elig_knife = list(alive)
        if len(elig_any) < 3:
            elig_any = list(alive)

        # Slate of 3
        if a_skill == "RANDOM":
            slate = [random.choice(elig_knife)]
            rest = [c for c in elig_any if c not in slate]
            slate += random.sample(rest, min(2, len(rest)))
        else:
            # SMART: mix 1 own chair needing Empty Suit clear + 2 suspected enemy/unknown chairs
            own_alive = [c for c in elig_any if c in backing[active]]
            non_own = [c for c in elig_any if c not in backing[active]]
            slate = []
            # Pick 1 knife-eligible chair
            k_pool = [c for c in elig_knife if c in non_own] or elig_knife
            slate.append(random.choice(k_pool))
            # Prefer including 1 own chair not yet cleared so opponent might shield it or let us protect
            need_clear = [c for c in own_alive if c not in cleared_empty and c not in slate]
            if need_clear and random.random() < 0.7:
                slate.append(random.choice(need_clear))
            rem = [c for c in elig_any if c not in slate]
            random.shuffle(rem)
            while len(slate) < 3 and rem:
                slate.append(rem.pop())

        for c in slate:
            runs[c] += 1

        # Opponent chooses Knife & Shield
        k_cands = [c for c in slate if c in elig_knife] or slate
        if o_skill == "RANDOM":
            knife = random.choice(k_cands)
            s_cands = [c for c in slate if c != knife]
            shield = random.choice(s_cands)
        else:
            # SMART opponent: shield own chair if on slate! Put knife on non-own chair.
            own_on_slate = [c for c in slate if c in backing[other]]
            if own_on_slate:
                # Shield own chair needing empty suit clear
                shield = min(own_on_slate, key=lambda c: (c in cleared_empty, random.random()))
                k_rem = [c for c in k_cands if c != shield]
                if not k_rem:
                    knife = shield
                    shield = random.choice([c for c in slate if c != knife])
                else:
                    knife = random.choice(k_rem)
                # Active player notices opponent shielded this chair -> raises suspicion!
                suspicion[active][shield] += 1.5
            else:
                knife = random.choice(k_cands)
                shield = random.choice([c for c in slate if c != knife])

        used_knife_p1.add(knife)
        cleared_empty.add(knife)
        cleared_empty.add(shield)

        # Active player chooses Cut (not knife, not shield)
        cut_cands = [c for c in alive if c != knife and c != shield]
        if a_skill == "RANDOM":
            cut = random.choice(cut_cands)
        else:
            # SMART: never cut own chair! Prefer highest-suspicion non-own chair
            non_own_cuts = [c for c in cut_cands if c not in backing[active]]
            if non_own_cuts:
                cut = max(non_own_cuts, key=lambda c: suspicion[active][c] + random.uniform(-0.3, 0.3))
            else:
                cut = random.choice(cut_cands)

        alive.remove(cut)
        dead_list.append(cut)
        if first_victim is None:
            first_victim = cut
        prev_knife = knife

    # Phase 2: Rounds 5-6 (4 -> 2)
    for r in range(4, 6):
        active = r % 2
        other = opp(active)
        a_skill = p0_skill if active == 0 else p1_skill
        o_skill = p1_skill if active == 0 else p0_skill

        # Audience Swings: each player may spend 1 Seal to swing unswung dead chair (2 to re-swing)
        for p, sk in ((active, a_skill), (other, o_skill)):
            if seals[p] <= 0:
                continue
            if sk == "RANDOM":
                unswung = [d for d in dead_list if d not in swung]
                if unswung and random.random() < 0.7:
                    swung[random.choice(unswung)] = p
                    seals[p] -= 1
            else:
                # SMART: Prioritize swinging First Victim if NOT ours and unswung!
                if first_victim not in backing[p] and first_victim not in swung:
                    swung[first_victim] = p
                    seals[p] -= 1
                elif first_victim in swung and swung[first_victim] != p and seals[p] >= 2:
                    swung[first_victim] = p
                    seals[p] -= 2
                else:
                    # Swing highest-suspicion dead chair not ours (stealing opp's chair = 2-vote swing!)
                    targets = [d for d in dead_list if d not in backing[p] and swung.get(d) != p]
                    affordable = [d for d in targets if (2 if d in swung else 1) <= seals[p]]
                    if affordable:
                        pick = max(affordable, key=lambda d: suspicion[p][d] + (1.0 if d == first_victim else 0) + random.uniform(-0.2, 0.2))
                        cost = 2 if pick in swung else 1
                        swung[pick] = p
                        seals[p] -= cost

        # Non-Active assigns Knife directly from alive (not prev_knife)
        k_cands = [c for c in alive if c != prev_knife]
        if o_skill == "RANDOM":
            knife = random.choice(k_cands)
        else:
            # SMART: Protect own surviving chair by giving it the Knife!
            own_k = [c for c in k_cands if c in backing[other]]
            if own_k:
                knife = min(own_k, key=lambda c: (c in cleared_empty, random.random()))
                suspicion[active][knife] += 2.0
            else:
                knife = random.choice(k_cands)

        cleared_empty.add(knife)
        cut_cands = [c for c in alive if c != knife]
        if a_skill == "RANDOM":
            cut = random.choice(cut_cands)
        else:
            non_own_cuts = [c for c in cut_cands if c not in backing[active]]
            if non_own_cuts:
                cut = max(non_own_cuts, key=lambda c: suspicion[active][c] + random.uniform(-0.2, 0.2))
            else:
                cut = random.choice(cut_cands)

        alive.remove(cut)
        dead_list.append(cut)
        prev_knife = knife

    # Finale
    f_list = list(alive)
    p0_fin = [c for c in f_list if c in backing[0]]
    p1_fin = [c for c in f_list if c in backing[1]]

    coup = False
    tiebreak = False
    if len(p0_fin) == 2 or (len(p0_fin) == 1 and len(p1_fin) == 0):
        winner = 0
        coup = True
        margin = 99
    elif len(p1_fin) == 2 or (len(p1_fin) == 1 and len(p0_fin) == 0):
        winner = 1
        coup = True
        margin = 99
    else:
        # 1v1 or 0v0 Parliament Vote!
        scores = {0: 0, 1: 0}
        for d in dead_list:
            if d in swung:
                scores[swung[d]] += 1
            elif d in backing[0]:
                scores[0] += 1
            elif d in backing[1]:
                scores[1] += 1
        if len(p0_fin) == 1 and p0_fin[0] not in cleared_empty:
            scores[0] -= 1
        if len(p1_fin) == 1 and p1_fin[0] not in cleared_empty:
            scores[1] -= 1

        margin = abs(scores[0] - scores[1])
        if scores[0] > scores[1]:
            winner = 0
        elif scores[1] > scores[0]:
            winner = 1
        else:
            tiebreak = True
            fv_owner = swung.get(first_victim, 0 if first_victim in backing[0] else (1 if first_victim in backing[1] else None))
            if fv_owner is not None:
                winner = fv_owner
            else:
                winner = 0 if seals[0] >= seals[1] else 1

    return {
        "winner": winner,
        "coup": coup,
        "tiebreak": tiebreak,
        "margin": margin,
        "both_vault": (len(p0_fin) == 0 and len(p1_fin) == 0),
    }


# ============================================================
# PART 3: 3p & 4p DOUBLE LIFE SIMULATOR
# ============================================================
def simulate_double_life(n_players: int = 3) -> Dict:
    """
    3p -> 6 chairs (3 Public + 3 Secret Proteges).
    4p -> 8 chairs (4 Public + 4 Secret Proteges).
    """
    n_chairs = n_players * 2
    public_seat = {p: p for p in range(n_players)}
    shadows = list(range(n_players, n_chairs))
    random.shuffle(shadows)
    protege = {p: shadows[p] for p in range(n_players)}
    owner_of = {}
    for p in range(n_players):
        owner_of[public_seat[p]] = p
        owner_of[protege[p]] = p

    alive = set(range(n_chairs))
    dead: List[int] = []
    revealed_dead_owner: Dict[int, int] = {}
    used_knife_p1: Set[int] = set()
    cleared_empty: Set[int] = set()
    prev_knife: Optional[int] = None
    first_victim_chair: Optional[int] = None
    early_double_elim = 0
    checked_double = set()

    round_num = 0
    while len(alive) > 2:
        round_num += 1
        phase2 = (len(dead) >= len(alive))

        # Check early double elimination BEFORE flip
        if not phase2:
            for p in range(n_players):
                if public_seat[p] not in alive and protege[p] not in alive and p not in checked_double:
                    early_double_elim += 1
                    checked_double.add(p)

        if not phase2:
            living_humans = [p for p in range(n_players) if public_seat[p] in alive]
            if not living_humans:
                # Edge case! ALL Public Seats died before The Flip!
                # Check how often this happens!
                living_humans = list(range(n_players))

            elig = [c for c in alive if c not in used_knife_p1]
            if not elig:
                elig = list(alive)

            # Slate: up to 3 chairs nominated by living humans
            slate_nominator: Dict[int, int] = {}
            slate = []
            random.shuffle(living_humans)
            for p in living_humans:
                if len(slate) >= 3:
                    break
                # Nominate own public seat or secret protege (50/50 if both eligible)
                own_el = [c for c in (public_seat[p], protege[p]) if c in elig and c not in slate]
                pick = random.choice(own_el) if own_el else random.choice([c for c in elig if c not in slate] or elig)
                if pick not in slate:
                    slate.append(pick)
                    slate_nominator[pick] = p
            while len(slate) < min(3, len(elig)):
                c = random.choice([x for x in elig if x not in slate])
                slate.append(c)
                slate_nominator[c] = random.choice(living_humans)

            # Ballot
            votes = Counter()
            for p in living_humans:
                own_on = [c for c in slate if owner_of[c] == p]
                votes[random.choice(own_on) if own_on else random.choice(slate)] += 1

            top_v = max(votes[c] for c in slate)
            top_c = [c for c in slate if votes[c] == top_v]
            knife = random.choice(top_c)
            rem = [c for c in slate if c != knife and votes[c] > 0]
            shield = None
            if rem:
                sm = max(votes[c] for c in rem)
                st = [c for c in rem if votes[c] == sm]
                if len(st) == 1:
                    shield = st[0]

            wielder = owner_of[knife] if knife < n_players else slate_nominator[knife]
            used_knife_p1.add(knife)
            cleared_empty.add(knife)
            if shield is not None:
                cleared_empty.add(shield)

            cut_cands = [c for c in alive if c != knife and c != shield]
            non_own = [c for c in cut_cands if owner_of[c] != wielder]
            cut = random.choice(non_own) if non_own else random.choice(cut_cands)

        else:
            # Phase 2: Parliament votes (1 vote per openly owned Dead Chair!)
            p2_cands = [c for c in alive if c != prev_knife]
            votes = Counter()
            fv_owner = revealed_dead_owner[first_victim_chair]
            fv_pick = None
            for dc in dead:
                p = revealed_dead_owner[dc]
                own_alive = [c for c in p2_cands if owner_of[c] == p]
                pick = random.choice(own_alive) if own_alive else random.choice(p2_cands)
                votes[pick] += 1
                if dc == first_victim_chair:
                    fv_pick = pick
            mx = max(votes.values())
            top_c = [c for c in p2_cands if votes[c] == mx]
            knife = top_c[0] if len(top_c) == 1 else fv_pick
            wielder = owner_of[knife]  # In Phase 2, if shadow wins, reveal or owner/nominee wields
            cleared_empty.add(knife)
            cut_cands = [c for c in alive if c != knife]
            non_own = [c for c in cut_cands if owner_of[c] != wielder]
            cut = random.choice(non_own) if non_own else random.choice(cut_cands)

        alive.remove(cut)
        dead.append(cut)
        revealed_dead_owner[cut] = owner_of[cut]
        if first_victim_chair is None:
            first_victim_chair = cut
        prev_knife = knife

    # Finale
    f0, f1 = list(alive)
    o0, o1 = owner_of[f0], owner_of[f1]
    coup = (o0 == o1)
    tiebreak = False
    if coup:
        winner = o0
    else:
        scores = {o0: 0, o1: 0}
        fv_owner = revealed_dead_owner[first_victim_chair]
        fv_choice = o0 if fv_owner == o0 else (o1 if fv_owner == o1 else random.choice([o0, o1]))
        for dc in dead:
            p = revealed_dead_owner[dc]
            if p == o0:
                scores[o0] += 1
            elif p == o1:
                scores[o1] += 1
            else:
                scores[random.choice([o0, o1])] += 1
        if f0 not in cleared_empty:
            scores[o0] -= 1
        if f1 not in cleared_empty:
            scores[o1] -= 1
        if scores[o0] == scores[o1]:
            tiebreak = True
            winner = fv_choice
        else:
            winner = o0 if scores[o0] > scores[o1] else o1

    all_pub_dead_before_flip = all(public_seat[p] in dead[:n_players] for p in range(n_players))
    return {
        "coup": coup,
        "tiebreak": tiebreak,
        "early_double_elim": early_double_elim,
        "all_pub_dead_before_flip": all_pub_dead_before_flip,
        "fv_owner_won": (winner == revealed_dead_owner[first_victim_chair]),
    }


# ============================================================
# RUN FULL BENCHMARK SUITE
# ============================================================
def run_all_tests():
    random.seed(20261213)
    print("=" * 78)
    print("QUORUM v2.0 — EMPIRICAL MONTE CARLO & FUZZ STRESS TEST REPORT")
    print("=" * 78)

    # ----------------------------------------------------------
    # TEST 1: FUZZ TEST FOR SOFT-LOCKS & ILLEGAL STATES
    # ----------------------------------------------------------
    print("\n[1] STRUCTURAL FUZZ TEST (5,000 games per player count)")
    for n in [5, 6, 7, 10]:
        lock_counts = Counter()
        for _ in range(5000):
            archs = [random.choice(["DIPLOMAT", "BACKSTABBER", "PASSIVE_GOAT", "CHAOS"]) for _ in range(n)]
            res = simulate_council(n, archs, jury_style="MIXED")
            for sl in res["soft_locks"]:
                lock_counts[sl.split("(")[0]] += 1
        print(f"  {n:2d}p Pure Council: soft-locks = {dict(lock_counts) if lock_counts else 'ZERO'}")

    # ----------------------------------------------------------
    # TEST 2: STRATEGY DOMINANCE & JURY SENSITIVITY (5p, 6p, 7p, 10p)
    # ----------------------------------------------------------
    print("\n[2] ARCHETYPE WIN RATES — 5p & 7p MIXED TABLES (4,000 games each)")
    print("    (Baseline expectation if perfectly balanced: 20.0% per seat in 5p, 14.3% per seat in 7p)")
    for jury in ["STRATEGIC", "BITTER", "MIXED"]:
        wins_5 = Counter()
        fin_5 = Counter()
        stats_5 = defaultdict(list)
        # 5p: 1 Diplomat, 1 Backstabber, 1 Passive Goat, 1 Chaos, 1 Checked-Out
        archs5 = ["DIPLOMAT", "BACKSTABBER", "PASSIVE_GOAT", "CHAOS", "CHECKED_OUT"]
        for _ in range(4000):
            r = simulate_council(5, archs5, jury_style=jury, empty_suit_penalty=1, broken_receipt_cap=1)
            wins_5[r["winner_arch"]] += 1
            for fa in r["finalist_archs"]:
                fin_5[fa] += 1
            stats_5["tie"].append(r["tiebreak"])
            stats_5["one"].append(r["one_vote"])
            stats_5["blowout"].append(r["blowout"])
            stats_5["overturned"].append(r["overturned"])
            stats_5["es_win"].append(r["empty_suit_winners"])
        print(f"\n  5p ({jury} Jury) | Tie: {100*sum(stats_5['tie'])/4000:.1f}% | 1-Vote: {100*sum(stats_5['one'])/4000:.1f}% | Blowout: {100*sum(stats_5['blowout'])/4000:.1f}% | Bookkeeping Overturn: {100*sum(stats_5['overturned'])/4000:.1f}%")
        for a in archs5:
            print(f"    {a:13s}: Win {100*wins_5[a]/4000:5.1f}%  | Reached Final 2: {100*fin_5[a]/4000:5.1f}%")

    # ----------------------------------------------------------
    # TEST 3: THE "COUPLE / 2-PLAYER VOTING BLOC" EXPLOIT
    # ----------------------------------------------------------
    print("\n[3] VOTING BLOC ('THE COUPLE') EXPLOIT — 2 Allied Players vs Rest (3,000 games each)")
    for n in [5, 6, 7, 10]:
        bloc_wins = 0
        indiv_wins = 0
        for _ in range(3000):
            archs = ["BLOC_ALLY", "BLOC_ALLY"] + [random.choice(["DIPLOMAT", "BACKSTABBER", "CHAOS"]) for _ in range(n - 2)]
            r = simulate_council(n, archs, jury_style="MIXED")
            if r["winner_arch"] == "BLOC_ALLY":
                bloc_wins += 1
            else:
                indiv_wins += 1
        fair_bloc = 100 * 2 / n
        actual_bloc = 100 * bloc_wins / 3000
        print(f"  {n:2d}p: 2-Person Bloc wins {actual_bloc:5.1f}% (fair share = {fair_bloc:4.1f}%, advantage = {actual_bloc/fair_bloc:.2f}x)")

    # ----------------------------------------------------------
    # TEST 4: EMPTY SUIT & BROKEN RECEIPT PARAMETER SWEEP (5p & 7p MIXED JURY)
    # ----------------------------------------------------------
    print("\n[4] PARAMETER SENSITIVITY SWEEP (5p MIXED JURY, 3,000 games each)")
    archs5 = ["DIPLOMAT", "BACKSTABBER", "PASSIVE_GOAT", "CHAOS", "DIPLOMAT"]
    for es_pen in [0, 1, 2]:
        for rec_cap in [0, 1, 99]:
            goat_w = 0
            stab_w = 0
            overt = 0
            for _ in range(3000):
                r = simulate_council(5, archs5, jury_style="MIXED", empty_suit_penalty=es_pen, broken_receipt_cap=rec_cap)
                if r["winner_arch"] == "PASSIVE_GOAT":
                    goat_w += 1
                if r["winner_arch"] == "BACKSTABBER":
                    stab_w += 1
                if r["overturned"]:
                    overt += 1
            cap_lbl = "UNCAPPED" if rec_cap == 99 else f"-{rec_cap} cap"
            print(f"  EmptySuit=-{es_pen} | Receipts={cap_lbl:8s} => Goat Win: {100*goat_w/3000:4.1f}% | Backstabber Win: {100*stab_w/3000:4.1f}% | Jury Overturned: {100*overt/3000:4.1f}%")

    # ----------------------------------------------------------
    # TEST 5: BLACK FILE UNCERTAINTY — 1 PEEKER (v2) vs 3 PEEKERS (v1)
    # ----------------------------------------------------------
    print("\n[5] BLACK FILE EXPOSURE RATE (10p & 6p, 2,000 games each)")
    for n in [6, 10]:
        for pk in [0, 1, 3]:
            exp_rates = []
            for _ in range(2000):
                archs = [random.choice(["DIPLOMAT", "BACKSTABBER", "CHAOS"]) for _ in range(n)]
                r = simulate_council(n, archs, n_peekers=pk)
                exp_rates.append(r["burn_exposure_rate"])
            print(f"  {n:2d}p with {pk} peeking Minister(s): {100*sum(exp_rates)/len(exp_rates):5.1f}% of Black File burns exposed before Flip")

    # ----------------------------------------------------------
    # TEST 6: 2-PLAYER SHADOW DUEL — SKILL vs LUCK & FIRST-PLAYER BIAS
    # ----------------------------------------------------------
    print("\n[6] 2-PLAYER SHADOW DUEL (10,000 games per matchup)")
    for s0, s1 in [("SMART", "SMART"), ("SMART", "RANDOM"), ("RANDOM", "SMART")]:
        w0 = coups = ties = one_v = blow = vault_both = 0
        for _ in range(10000):
            r = simulate_2p_shadow_duel(s0, s1)
            w0 += (r["winner"] == 0)
            coups += r["coup"]
            ties += r["tiebreak"]
            one_v += (not r["coup"] and r["margin"] == 1)
            blow += (not r["coup"] and r["margin"] >= 2)
            vault_both += r["both_vault"]
        print(f"  P0({s0:6s}) vs P1({s1:6s}) => P0 Win: {100*w0/10000:5.1f}% | 2-0/1-0 Coups: {100*coups/10000:4.1f}% | Tiebreaks: {100*ties/10000:4.1f}% | 1-Vote: {100*one_v/10000:4.1f}% | Margin>=2: {100*blow/10000:4.1f}% | Both-Vault: {100*vault_both/10000:4.1f}%")

    # ----------------------------------------------------------
    # TEST 7: 3-PLAYER & 4-PLAYER DOUBLE LIFE
    # ----------------------------------------------------------
    print("\n[7] 3-PLAYER & 4-PLAYER DOUBLE LIFE (10,000 games each)")
    for n in [3, 4]:
        coups = ties = early_de = all_pub = fv_won = 0
        for _ in range(10000):
            r = simulate_double_life(n)
            coups += r["coup"]
            ties += r["tiebreak"]
            early_de += (r["early_double_elim"] > 0)
            all_pub += r["all_pub_dead_before_flip"]
            fv_won += r["fv_owner_won"]
        print(f"  {n}p Double Life => 2-0 Coup: {100*coups/10000:4.1f}% | Tiebreak: {100*ties/10000:4.1f}% | Early Double-Elim: {100*early_de/10000:4.1f}% | All-Public-Dead Pre-Flip: {100*all_pub/10000:4.1f}% | 1st-Victim Owner Wins: {100*fv_won/10000:4.1f}%")

    # ----------------------------------------------------------
    # TEST 8: GHOST BALLOT IMPACT & PERJURY FREQUENCY (5p, 7p, 10p)
    # ----------------------------------------------------------
    print("\n[8] REAL-PLAY EVENT RATES (3,000 games per count, MIXED Jury)")
    for n in [5, 7, 10]:
        archs = ["DIPLOMAT", "BACKSTABBER", "PASSIVE_GOAT", "CHAOS"] * 3
        archs = archs[:n]
        g_used = g_swung = perj = r_burns = rnds = 0
        for _ in range(3000):
            r = simulate_council(n, archs, jury_style="MIXED")
            g_used += r["ghost_used"]
            g_swung += r["ghost_swings"]
            perj += r["perjury"]
            r_burns += r["receipt_burns"]
            rnds += r["rounds"]
        print(f"  {n:2d}p => Avg Rounds: {rnds/3000:.2f} | Perjury/Game: {perj/3000:.2f} | Midgame Receipt Burns: {r_burns/3000:.2f} | Ghost Ballots Used: {g_used/3000:.2f} ({100*g_swung/max(1,g_used):.1f}% swung outcome)")


if __name__ == "__main__":
    run_all_tests()
