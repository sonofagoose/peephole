"""Stateful, seeded simulator for 2-player Shadow Duel (v3.2 balanced symmetry).

Fixes the 70.1% P0 bias in the archived v3 verifier via four explicit tabletop rules
loaded from ``data/v3/modes.toml``:
  1. Snake turn order (ABBA-AB): P0, P1, P1, P0 in Phase 1; P0, P1 in Phase 2.
  2. Second-player Vault Peek (komi): P1 secretly inspects 1 of the 2 Vault cards at setup.
  3. Simultaneous Blind Audience Bids with Fortify Lock: bidding on your own unswung Dead
     Chair flips its Backing Card face-up to lock it permanently against re-swinging.
  4. Speaker Succession Cascade tiebreak: Cut #1 (First Victim) breaks Finale ties; if Cut #1
     is an unswung Vault chair, cascade through Cut #2, Cut #3, ... before falling back to
     remaining Clean Seals.
"""

from __future__ import annotations

import random
import secrets
from collections import Counter, defaultdict
from typing import Any

from quorum.data import Ruleset, load_ruleset

SHADOW_DUEL_POLICIES = frozenset({"RANDOM", "SMART", "AGGRESSIVE", "CONSERVATIVE", "BLUFF"})
DEFAULT_TURN_ORDER = (0, 1, 1, 0, 0, 1)


def simulate_shadow_duel_game(
    *,
    p0_policy: str = "SMART",
    p1_policy: str = "SMART",
    seed: int | None = None,
    ruleset: Ruleset | None = None,
    turn_order: tuple[int, ...] | None = None,
    p1_vault_peek: bool | None = None,
    fortify_locks: bool | None = None,
    speaker_cascade_tiebreak: bool = True,
) -> dict[str, Any]:
    """Simulate one reproducible 2-player Shadow Duel game with full trace."""
    p0_pol = p0_policy.upper()
    p1_pol = p1_policy.upper()
    if p0_pol not in SHADOW_DUEL_POLICIES or p1_pol not in SHADOW_DUEL_POLICIES:
        raise ValueError(f"Policies must be in {sorted(SHADOW_DUEL_POLICIES)}")

    rs = ruleset or load_ruleset()
    mode = rs.mode_for(2)
    actual_seed = secrets.randbits(64) if seed is None else seed
    rng = random.Random(actual_seed)

    order = tuple(turn_order if turn_order is not None else mode.raw.get("turn_order", DEFAULT_TURN_ORDER))
    if len(order) != 6 or any(p not in (0, 1) for p in order):
        raise ValueError("Shadow Duel turn_order must contain 6 entries of 0 or 1")
    use_vault_peek = bool(mode.raw.get("p1_vault_peek", True) if p1_vault_peek is None else p1_vault_peek)
    use_fortify = bool(mode.raw.get("fortify_locks", True) if fortify_locks is None else fortify_locks)

    n_chairs = int(mode.raw["chairs"])
    backing_n = int(mode.raw["backing_per_player"])
    starting_seals = int(rs.param("seals.starting_clean_seals"))
    empty_suit_penalty = int(rs.param("finale.empty_suit_penalty"))

    chairs = list(range(1, n_chairs + 1))
    rng.shuffle(chairs)
    backing = {0: set(chairs[:backing_n]), 1: set(chairs[backing_n : backing_n * 2])}
    vault = list(chairs[backing_n * 2 :])

    known_vault: dict[int, set[int]] = {0: set(), 1: set()}
    if use_vault_peek and vault:
        known_vault[1].add(vault[0])

    alive = set(range(1, n_chairs + 1))
    dead_list: list[int] = []
    used_knife_p1: set[int] = set()
    cleared_empty: set[int] = set()
    seals = {0: starting_seals, 1: starting_seals}
    swung: dict[int, int] = {}
    locked: set[int] = set()
    prev_knife: int | None = None
    suspicion: dict[int, dict[int, float]] = {0: defaultdict(float), 1: defaultdict(float)}
    trace: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()

    def opp(p: int) -> int:
        return 1 - p

    def pol_of(p: int) -> str:
        return p0_pol if p == 0 else p1_pol

    # Phase 1: Rounds 1-4 (8 -> 4)
    for r in range(4):
        active = order[r]
        other = opp(active)
        a_pol = pol_of(active)
        o_pol = pol_of(other)
        elig_k = sorted(c for c in alive if c not in used_knife_p1) or sorted(alive)
        elig_any = sorted(alive)

        if a_pol == "RANDOM":
            slate = [rng.choice(elig_k)]
            slate += rng.sample([c for c in elig_any if c not in slate], 2)
        else:
            own_a = [c for c in elig_any if c in backing[active]]
            non_a = [c for c in elig_any if c not in backing[active]]
            k_pool = [c for c in elig_k if c in non_a] or elig_k
            slate = [rng.choice(k_pool)]
            prob_own = 0.55 if a_pol == "BLUFF" else 0.75
            need = [c for c in own_a if c not in cleared_empty and c not in slate]
            if need and rng.random() < prob_own:
                slate.append(rng.choice(need))
            rem = [c for c in elig_any if c not in slate]
            rng.shuffle(rem)
            while len(slate) < 3 and rem:
                slate.append(rem.pop())

        k_cands = [c for c in slate if c in elig_k] or slate
        if o_pol == "RANDOM":
            knife = rng.choice(k_cands)
            shield = rng.choice([c for c in slate if c != knife])
        else:
            own_s = [c for c in slate if c in backing[other]]
            hide = o_pol == "BLUFF" and r < 2 and rng.random() < 0.25
            if own_s and not hide:
                shield = min(own_s, key=lambda c: (c in cleared_empty, rng.random()))
                k_rem = [c for c in k_cands if c != shield]
                if not k_rem:
                    knife = shield
                    shield = rng.choice([c for c in slate if c != knife])
                else:
                    knife = rng.choice(k_rem)
                suspicion[active][shield] += 1.5
            else:
                knife = rng.choice(k_cands)
                shield = rng.choice([c for c in slate if c != knife])

        used_knife_p1.add(knife)
        cleared_empty.add(knife)
        cleared_empty.add(shield)

        cut_cands = sorted(c for c in alive if c != knife and c != shield)
        if a_pol == "RANDOM":
            cut = rng.choice(cut_cands)
        else:
            non_o = [c for c in cut_cands if c not in backing[active]]
            if non_o:
                cut = max(
                    non_o,
                    key=lambda c: (
                        suspicion[active][c]
                        - (1.2 if c in known_vault[active] else 0.0)
                        + rng.uniform(-0.25, 0.25)
                    ),
                )
            else:
                cut = rng.choice(cut_cands)

        alive.remove(cut)
        dead_list.append(cut)
        prev_knife = knife
        trace.append({
            "round": r + 1, "phase": "gold", "active": active,
            "slate": slate, "knife": knife, "shield": shield, "cut": cut,
        })

    first_victim = dead_list[0]

    # Phase 2: Rounds 5-6 (4 -> 2)
    for r in range(4, 6):
        active = order[r]
        other = opp(active)
        a_pol = pol_of(active)
        o_pol = pol_of(other)

        bids: dict[int, tuple[int | None, int]] = {}
        for p in (0, 1):
            pol = pol_of(p)
            if seals[p] <= 0:
                bids[p] = (None, 0)
                continue
            if pol == "RANDOM":
                avail = [d for d in dead_list if d not in locked and swung.get(d) != p]
                aff = [d for d in avail if (2 if d in swung else 1) <= seals[p]]
                if aff and rng.random() < 0.7:
                    d = rng.choice(aff)
                    bids[p] = (d, 2 if d in swung else 1)
                else:
                    bids[p] = (None, 0)
            else:
                best_d: int | None = None
                best_val = -1.0
                best_bid = 0
                for d in dead_list:
                    if d in locked:
                        continue
                    is_own = d in backing[p]
                    cur = swung.get(d)
                    if cur == p:
                        continue
                    if is_own and cur is None and not use_fortify:
                        continue
                    min_cost = 2 if (cur is not None and cur != p) else 1
                    if seals[p] < min_cost:
                        continue
                    is_fv = d == first_victim
                    is_kv = d in known_vault[p]
                    if is_own and cur is None:
                        val = 2.7 if is_fv else 1.2
                        if pol == "AGGRESSIVE":
                            val *= 0.85
                    elif cur is not None and cur != p:
                        val = ((3.4 if is_fv else 2.2) + (0.3 if is_own else 0.0)) / 2.0
                    else:
                        val = (0.9 if is_kv else 1.3 + 0.45 * suspicion[p][d]) + (1.6 if is_fv else 0.0)
                    val += rng.uniform(-0.15, 0.15)
                    if val > best_val:
                        best_val = val
                        best_d = d
                        if is_fv and seals[p] >= max(min_cost, 2):
                            bid2_p = 0.75 if pol == "AGGRESSIVE" else (0.35 if pol == "CONSERVATIVE" else 0.55)
                            best_bid = 2 if rng.random() < bid2_p else min_cost
                        else:
                            best_bid = min_cost
                bids[p] = (best_d, best_bid) if best_d is not None else (None, 0)

        t0, b0 = bids[0]
        t1, b1 = bids[1]

        def apply_win(p_id: int, target: int, cost: int) -> None:
            swung[target] = p_id
            seals[p_id] -= cost
            counts["audience_swings"] += 1
            if use_fortify and target in backing[p_id]:
                locked.add(target)
                counts["fortify_locks"] += 1

        if t0 is not None and t0 == t1:
            if b0 > b1:
                apply_win(0, t0, b0)
            elif b1 > b0:
                apply_win(1, t1, b1)
            else:
                counts["bid_bounces"] += 1
        else:
            for p_id, (t, b) in ((0, (t0, b0)), (1, (t1, b1))):
                if t is None:
                    continue
                req = 2 if (t in swung and swung[t] != p_id) else 1
                if t not in locked and b >= req:
                    apply_win(p_id, t, b)

        k_cands = sorted(c for c in alive if c != prev_knife)
        if o_pol == "RANDOM":
            knife = rng.choice(k_cands)
        else:
            own_k = [c for c in k_cands if c in backing[other]]
            if own_k:
                knife = min(own_k, key=lambda c: (c in cleared_empty, rng.random()))
                suspicion[active][knife] += 2.0
            else:
                knife = rng.choice(k_cands)

        cleared_empty.add(knife)
        cut_cands = sorted(c for c in alive if c != knife)
        if a_pol == "RANDOM":
            cut = rng.choice(cut_cands)
        else:
            non_o = [c for c in cut_cands if c not in backing[active]]
            if non_o:
                cut = max(
                    non_o,
                    key=lambda c: (
                        suspicion[active][c]
                        - (1.2 if c in known_vault[active] else 0.0)
                        + rng.uniform(-0.2, 0.2)
                    ),
                )
            else:
                cut = rng.choice(cut_cands)

        alive.remove(cut)
        dead_list.append(cut)
        prev_knife = knife
        trace.append({
            "round": r + 1, "phase": "red", "active": active,
            "bids": {"p0": list(bids[0]), "p1": list(bids[1])},
            "knife": knife, "cut": cut,
        })

    # Finale
    f_list = sorted(alive)
    p0_f = [c for c in f_list if c in backing[0]]
    p1_f = [c for c in f_list if c in backing[1]]
    coup = False
    tiebreak = False
    decided_by = "votes"
    scores = {0: 0, 1: 0}

    if len(p0_f) == 2 or (len(p0_f) == 1 and len(p1_f) == 0):
        winner = 0
        coup = True
        decided_by = "coup"
    elif len(p1_f) == 2 or (len(p1_f) == 1 and len(p0_f) == 0):
        winner = 1
        coup = True
        decided_by = "coup"
    else:
        for d in dead_list:
            if d in swung:
                scores[swung[d]] += 1
            elif d in backing[0]:
                scores[0] += 1
            elif d in backing[1]:
                scores[1] += 1
        if len(p0_f) == 1 and p0_f[0] not in cleared_empty:
            scores[0] -= empty_suit_penalty
        if len(p1_f) == 1 and p1_f[0] not in cleared_empty:
            scores[1] -= empty_suit_penalty

        if scores[0] != scores[1]:
            winner = 0 if scores[0] > scores[1] else 1
        else:
            tiebreak = True
            winner = -1
            if speaker_cascade_tiebreak:
                for idx, d in enumerate(dead_list):
                    owner = swung.get(d, 0 if d in backing[0] else (1 if d in backing[1] else None))
                    if owner is not None:
                        winner = owner
                        decided_by = "first_victim" if idx == 0 else f"speaker_cascade_cut{idx + 1}"
                        break
            else:
                fv_owner = swung.get(
                    first_victim, 0 if first_victim in backing[0] else (1 if first_victim in backing[1] else None)
                )
                if fv_owner is not None:
                    winner = fv_owner
                    decided_by = "first_victim"
            if winner == -1:
                if seals[0] != seals[1]:
                    winner = 0 if seals[0] > seals[1] else 1
                    decided_by = "clean_seals"
                else:
                    winner = 1
                    decided_by = "second_player_fallback"

    return {
        "model": "shadow_duel_v3_balanced",
        "rules_version": rs.version,
        "mode": "shadow_duel",
        "seed": actual_seed,
        "p0_policy": p0_pol,
        "p1_policy": p1_pol,
        "turn_order": list(order),
        "p1_vault_peek": use_vault_peek,
        "fortify_locks": use_fortify,
        "winner": winner,
        "coup": coup,
        "tiebreak": tiebreak,
        "decided_by": decided_by,
        "scores": scores,
        "finalists": f_list,
        "first_victim": first_victim,
        "seals_remaining": seals,
        "event_counts": dict(sorted(counts.items())),
        "trace": trace,
    }


def simulate_shadow_duel(
    *,
    games: int = 20_000,
    seed: int | None = None,
    p0_policy: str = "SMART",
    p1_policy: str = "SMART",
    ruleset: Ruleset | None = None,
) -> dict[str, Any]:
    """Run a reproducible batch of 2-player Shadow Duel games."""
    if games < 1:
        raise ValueError("games must be at least 1")
    actual_seed = secrets.randbits(64) if seed is None else seed
    rng = random.Random(actual_seed)
    rs = ruleset or load_ruleset()

    p0_wins = 0
    coups = 0
    tiebreaks = 0
    decided_by: Counter[str] = Counter()
    event_counts: Counter[str] = Counter()

    for _ in range(games):
        g_seed = rng.getrandbits(64)
        res = simulate_shadow_duel_game(
            p0_policy=p0_policy, p1_policy=p1_policy, seed=g_seed, ruleset=rs
        )
        p0_wins += int(res["winner"] == 0)
        coups += int(res["coup"])
        tiebreaks += int(res["tiebreak"])
        decided_by[res["decided_by"]] += 1
        event_counts.update(res["event_counts"])

    return {
        "model": "shadow_duel_v3_balanced",
        "rules_version": rs.version,
        "mode": "shadow_duel",
        "games": games,
        "batch_seed": actual_seed,
        "p0_policy": p0_policy.upper(),
        "p1_policy": p1_policy.upper(),
        "p0_win_rate": p0_wins / games,
        "p1_win_rate": (games - p0_wins) / games,
        "coup_rate": coups / games,
        "tiebreak_rate": tiebreaks / games,
        "decided_by": dict(sorted(decided_by.items())),
        "event_counts": dict(sorted(event_counts.items())),
        "policy_and_limits": [
            "Models I Cut You Choose, Snake ABBA-AB turn order, P1 Vault Peek komi, Fortify Locks, and Speaker Cascade tiebreak.",
            "Does not model free-form human table bluffing or Dispatch card text negotiation; heuristic skill evidence only.",
        ],
    }
