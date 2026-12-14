"""Stateful, seeded simulator for the 11–20+ Multi-House Fractal Republic.

Unlike the archived script's hard-coded day-count stub, this engine runs actual
parallel instances of the shared QUORUM ballot/cut rules kernel inside each House,
shares a joint Parliament from Day 1, converges survivors into a single Supreme House,
and resolves the Grand Finale with multi-First-Victim tiebreak.

Default 20-player topology matches the designer's locked decision:
  - Two 10-seat Houses (North & South), 1 round = 1 real day.
  - Shared Parliament from Day 1 (all exiled Chairs join the joint Gallery).
  - Houses run simultaneously until reaching 4 survivors each (Day 6 -> 8 Living / 12 Dead),
    then converge into one 8-seat Supreme House (Days 7–12 -> Final Two).
  - Generalizes cleanly to 11–20 (2 Houses) and 21+ (ceil(N/10) Houses).
"""

from __future__ import annotations

import math
import random
import secrets
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from quorum.data import Ruleset, load_ruleset
from quorum.rules import Vote, legal_cut_targets, resolve_phase1_ballot, resolve_phase2_ballot, score_finale


@dataclass
class RepPlayer:
    pid: int
    home_house: int
    archetype: str = "DIPLOMAT"
    alive: bool = True
    knife_used_p1: bool = False
    empty_suit: bool = True
    ghost_available: bool = False
    clean_seals: int = 3
    broken_receipts_on_me: int = 0
    killed_by: int | None = None
    cut_day: int | None = None
    allies: set[int] = field(default_factory=set)
    betrayed_by: set[int] = field(default_factory=set)
    trust: dict[int, float] = field(default_factory=dict)


def partition_houses(players: int, houses: int | None = None) -> list[list[int]]:
    """Split players 1..N evenly across parallel Houses."""
    if players < 11:
        raise ValueError("Multi-House Republic requires at least 11 players")
    n_houses = houses if houses is not None else max(2, math.ceil(players / 10))
    if n_houses < 1 or n_houses > players // 4:
        raise ValueError(f"Invalid house count {n_houses} for {players} players")
    buckets: list[list[int]] = [[] for _ in range(n_houses)]
    for idx, pid in enumerate(range(1, players + 1)):
        buckets[idx % n_houses].append(pid)
    return buckets


class RepublicGame:
    """Run one reproducible 11–20+ Multi-House Fractal Republic season."""

    def __init__(
        self,
        players: int = 20,
        *,
        houses: int | None = None,
        merge_per_house: int | None = None,
        seed: int | None = None,
        ruleset: Ruleset | None = None,
        policy: str = "archetype_mix",      # "random" | "archetype_mix" | "bloc_test"
        bloc_placement: str = "same_house", # "same_house" | "split_houses"
        co_investigators_above: int = 0,    # 0 = 1 cut/day in Supreme House; e.g. 4 = 2 cuts/day while >4 living
    ):
        if players < 11:
            raise ValueError("Republic requires at least 11 players")
        if policy not in {"random", "archetype_mix", "bloc_test"}:
            raise ValueError("policy must be 'random', 'archetype_mix', or 'bloc_test'")
        if bloc_placement not in {"same_house", "split_houses"}:
            raise ValueError("bloc_placement must be 'same_house' or 'split_houses'")

        self.players_count = players
        self.ruleset = ruleset or load_ruleset()
        self.seed = secrets.randbits(64) if seed is None else seed
        self.rng = random.Random(self.seed)
        self.policy = policy
        self.bloc_placement = bloc_placement
        self.co_investigators_above = co_investigators_above

        house_rosters = partition_houses(players, houses)
        self.houses_count = len(house_rosters)
        self.merge_per_house = merge_per_house if merge_per_house is not None else (
            4 if self.houses_count == 2 else 3
        )
        # Ensure every house starts above merge_per_house (for 11p: sizes 6 & 5 -> target 4 is valid)
        min_house = min(len(r) for r in house_rosters)
        if self.merge_per_house >= min_house:
            self.merge_per_house = max(2, min_house - 1)

        # Build player profiles
        self.players: dict[int, RepPlayer] = {}
        self.house_living: dict[int, set[int]] = {}
        self.house_first_victim: dict[int, int | None] = {}
        self.house_first_call: dict[int, int] = {}
        self.house_prev_knife: dict[int, int | None] = {}

        bloc_pids: set[int] = set()
        if policy == "bloc_test":
            if bloc_placement == "same_house":
                bloc_pids = {house_rosters[0][0], house_rosters[0][1]}
            else:
                bloc_pids = {house_rosters[0][0], house_rosters[1 % self.houses_count][0]}

        for h_idx, roster in enumerate(house_rosters):
            self.house_living[h_idx] = set(roster)
            self.house_first_victim[h_idx] = None
            self.house_first_call[h_idx] = self.rng.choice(roster)
            self.house_prev_knife[h_idx] = None
            for pid in roster:
                if policy == "random":
                    arch = "RANDOM"
                elif pid in bloc_pids:
                    arch = "BLOC_ALLY"
                elif policy == "bloc_test":
                    # Apples-to-apples bloc benchmark against active non-bloc players (no goats skewing threat).
                    arch = self.rng.choice(("DIPLOMAT", "BACKSTABBER", "CHAOS"))
                else:
                    arch = self.rng.choice(("DIPLOMAT", "BACKSTABBER", "PASSIVE_GOAT", "CHAOS"))
                self.players[pid] = RepPlayer(
                    pid=pid,
                    home_house=h_idx,
                    archetype=arch,
                    clean_seals=int(self.ruleset.param("seals.starting_clean_seals")),
                )

        if len(bloc_pids) == 2:
            b1, b2 = sorted(bloc_pids)
            self.players[b1].allies.add(b2)
            self.players[b2].allies.add(b1)
            self.players[b1].trust[b2] = 5.0
            self.players[b2].trust[b1] = 5.0

        self.bloc_pids = sorted(bloc_pids)
        self.grand_parliament: list[int] = []  # Shared Parliament from Day 1!
        self.day = 0
        self.convergence_day: int | None = None
        self.supreme_living: set[int] = set()
        self.supreme_prev_knives: set[int] = set()
        self.counts: Counter[str] = Counter()
        self.trace: list[dict[str, Any]] = []

    def _vote_score(self, voter_pid: int, cand_pid: int) -> float:
        v = self.players[voter_pid]
        if v.archetype == "RANDOM":
            return self.rng.random()
        if cand_pid in v.allies:
            return 5.0 + self.rng.random()
        if cand_pid in v.betrayed_by or v.killed_by == cand_pid:
            return -5.0 + self.rng.random()
        s = v.trust.get(cand_pid, 0.0) - 0.8 * self.players[cand_pid].broken_receipts_on_me
        if v.archetype == "CHAOS":
            s += self.rng.uniform(-3.0, 3.0)
        else:
            s += self.rng.uniform(-0.8, 0.8)
        return s

    def _pick_vote(self, voter_pid: int, cands: list[int]) -> int:
        if self.players[voter_pid].archetype == "RANDOM":
            return self.rng.choice(cands)
        return max(cands, key=lambda c: self._vote_score(voter_pid, c))

    def _pick_cut(self, inv_pid: int, targets: list[int]) -> int:
        inv = self.players[inv_pid]
        if inv.archetype == "RANDOM":
            return self.rng.choice(targets)

        def threat(tid: int) -> float:
            if tid in inv.allies:
                return -100.0
            t = self.players[tid]
            val = 0.0
            if tid in inv.betrayed_by:
                val += 3.0
            if not t.empty_suit:
                val += 0.8
            if t.archetype == "PASSIVE_GOAT":
                val -= 1.2
            val -= inv.trust.get(tid, 0.0) * 0.5
            return val + self.rng.uniform(-0.8, 0.8)

        return max(targets, key=threat)

    def _house_day(self, h_idx: int) -> None:
        """Execute one full 4-beat Council day inside House h_idx."""
        living = sorted(self.house_living[h_idx])
        eligible = [p for p in living if not self.players[p].knife_used_p1]
        if not eligible:
            eligible = list(living)

        # Rotating First-Call Slate (max 3)
        start = self.house_first_call[h_idx]
        if start not in living:
            start = living[0]
        idx = living.index(start)
        order = [p for p in (living[idx:] + living[:idx]) if p in eligible]

        volunteers: list[int] = []
        for pid in order:
            p = self.players[pid]
            prob = {
                "RANDOM": 0.50,
                "PASSIVE_GOAT": 0.15 if p.empty_suit else 0.08,
                "BACKSTABBER": 0.78,
                "BLOC_ALLY": 0.70,
                "DIPLOMAT": 0.60 if p.empty_suit else 0.35,
                "CHAOS": 0.55,
            }[p.archetype]
            if self.rng.random() < prob:
                volunteers.append(pid)
        slate = volunteers[:3] if volunteers else order

        # Ballot (No Self-Voting + Ghost Ballots from this House's exiled members!)
        votes: list[Vote] = []
        if len(slate) > 1:
            for voter in living:
                legal = [c for c in slate if c != voter]
                if legal:
                    votes.append(Vote(voter, self._pick_vote(voter, legal), "living"))
            # Exiled members of this house may fire Ghost Ballot in Phase 1
            for dead_pid in self.grand_parliament:
                dp = self.players[dead_pid]
                if dp.home_house == h_idx and dp.ghost_available and self.rng.random() < 0.35:
                    votes.append(Vote(dead_pid, self._pick_vote(dead_pid, slate), "ghost"))
                    dp.ghost_available = False
                    self.counts["ghost_ballot_used"] += 1

        # Tiebreak inputs
        tally_pre = Counter({c: 0 for c in slate})
        tally_pre.update(v.choice for v in votes)
        mx = max(tally_pre.values()) if tally_pre else 0
        leaders = [c for c in slate if tally_pre[c] == mx]
        house_dead = [p for p in self.grand_parliament if self.players[p].home_house == h_idx]
        round1 = not house_dead
        runoff_winner = None
        cup: list[int] = []
        fv_slip = None
        fv_live_pick = None
        if len(slate) > 1 and len(leaders) > 1:
            if round1:
                runoff = Counter({c: 0 for c in leaders})
                for voter in living:
                    legal_r = [c for c in leaders if c != voter]
                    if legal_r:
                        runoff[self._pick_vote(voter, legal_r)] += 1
                rmx = max(runoff.values())
                rtied = [c for c in leaders if runoff[c] == rmx]
                runoff_winner = min(rtied, key=slate.index)
            else:
                cup_tally = Counter({c: 0 for c in leaders})
                for dp in house_dead:
                    pick = self._pick_vote(dp, leaders)
                    cup.append(pick)
                    cup_tally[pick] += 1
                    if dp == self.house_first_victim[h_idx]:
                        fv_slip = pick
                cmx = max(cup_tally.values()) if cup_tally else 0
                c_leaders = [c for c in leaders if cup_tally[c] == cmx]
                if fv_slip not in c_leaders and self.house_first_victim[h_idx] is not None:
                    # First Victim's pre-cast slip named a candidate eliminated by the Tiebreak Cup;
                    # First Victim chooses directly among the remaining tied leaders.
                    fv_live_pick = self._pick_vote(self.house_first_victim[h_idx], c_leaders)
                    self.counts["first_victim_live_tiebreak_pick"] += 1

        res = resolve_phase1_ballot(
            slate,
            votes,
            self_vote_allowed=self.ruleset.param("ballot.phase1_self_vote_allowed"),
            tiebreak_cup=cup,
            first_victim_slip=fv_slip,
            first_victim_live_pick=fv_live_pick,
            round1=round1,
            runoff_winner=runoff_winner,
        )
        inv = res.knife
        shields = set(res.shields)
        self.players[inv].knife_used_p1 = True
        self.players[inv].empty_suit = False
        if bool(self.ruleset.params.get("finale", {}).get("empty_suit_cleared_by_shield", False)):
            for s in shields:
                self.players[s].empty_suit = False

        # Pact & betrayal approximation (max 1 Seal per Court)
        pact_target: int | None = None
        if self.players[inv].clean_seals > 0 and self.rng.random() < 0.25:
            others = [p for p in living if p != inv and p not in shields]
            if others:
                pact_target = self.rng.choice(others)

        reg_shield = sorted(shields)[0] if shields else None
        extra_shields = shields - ({reg_shield} if reg_shield is not None else set())
        cut_opts = legal_cut_targets(living, inv, shield=reg_shield, extra_shields=extra_shields)
        victim = self._pick_cut(inv, sorted(cut_opts.targets))

        # Perjury check
        if pact_target == victim and self.rng.random() < 0.80:
            self.players[inv].clean_seals = max(0, self.players[inv].clean_seals - 1)
            self.players[inv].broken_receipts_on_me += 1
            self.players[victim].betrayed_by.add(inv)
            self.counts["perjury_events"] += 1

        # Remove to Shared Grand Parliament
        self.house_living[h_idx].remove(victim)
        self.players[victim].alive = False
        self.players[victim].killed_by = inv
        self.players[victim].cut_day = self.day
        self.players[victim].ghost_available = True
        self.grand_parliament.append(victim)
        if self.house_first_victim[h_idx] is None:
            self.house_first_victim[h_idx] = victim
        self.house_prev_knife[h_idx] = inv

        rem_living = sorted(self.house_living[h_idx])
        if rem_living:
            next_cands = [p for p in rem_living if p > start] or rem_living
            self.house_first_call[h_idx] = next_cands[0]

        self.counts["house_cuts"] += 1
        self.trace.append({
            "day": self.day, "stage": "parallel_house", "house": h_idx,
            "knife": inv, "shields": sorted(shields), "cut": victim,
            "house_remaining": len(self.house_living[h_idx]),
        })

    def _supreme_day(self) -> None:
        """Execute one day in the converged Supreme House (Grand Parliament elects Living)."""
        self.day += 1
        living = sorted(self.supreme_living)
        candidates = [p for p in living if p not in self.supreme_prev_knives]
        if not candidates:
            candidates = list(living)

        voters = list(self.grand_parliament)
        votes = [self._pick_vote(dp, candidates) for dp in voters]

        # Decide whether single Investigator or Co-Investigators (when configured & > threshold)
        use_co = self.co_investigators_above > 0 and len(living) > self.co_investigators_above and len(candidates) >= 2
        if use_co:
            tally = Counter({c: 0 for c in candidates})
            tally.update(votes)
            ranked = sorted(candidates, key=lambda c: (tally[c], self.rng.random()), reverse=True)
            knives = ranked[:2]
        else:
            tally = Counter({c: 0 for c in candidates})
            tally.update(votes)
            mx = max(tally.values())
            leaders = [c for c in candidates if tally[c] == mx]
            runoff = None
            fv_pick = None
            if len(leaders) > 1:
                r_tally = Counter({c: 0 for c in leaders})
                for dp in voters:
                    r_tally[self._pick_vote(dp, leaders)] += 1
                rmx = max(r_tally.values())
                r_lead = [c for c in leaders if r_tally[c] == rmx]
                if len(r_lead) == 1:
                    runoff = r_lead[0]
                else:
                    # Multi-First-Victim tiebreak!
                    fvs = [fv for fv in self.house_first_victim.values() if fv is not None]
                    fv_tally = Counter(self._pick_vote(fv, r_lead) for fv in fvs)
                    fmx = max(fv_tally.values())
                    f_lead = [c for c in r_lead if fv_tally[c] == fmx]
                    fv_pick = self.rng.choice(f_lead)
            res = resolve_phase2_ballot(
                candidates,
                votes,
                dead_count=len(voters),
                runoff_winner=runoff,
                first_victim_pick=fv_pick,
            )
            knives = [res.knife]

        cuts_today: list[int] = []
        for inv in knives:
            if len(self.supreme_living) <= 2:
                break
            if inv not in self.supreme_living:
                continue
            self.players[inv].empty_suit = False
            protected = set(knives)
            targets = sorted(p for p in self.supreme_living if p not in protected)
            if not targets:
                targets = sorted(p for p in self.supreme_living if p != inv)
            victim = self._pick_cut(inv, targets)
            self.supreme_living.remove(victim)
            self.players[victim].alive = False
            self.players[victim].killed_by = inv
            self.players[victim].cut_day = self.day
            self.grand_parliament.append(victim)
            cuts_today.append(victim)
            self.counts["supreme_cuts"] += 1

        self.supreme_prev_knives = set(knives)
        self.trace.append({
            "day": self.day, "stage": "supreme_house",
            "knives": knives, "cuts": cuts_today,
            "living_remaining": len(self.supreme_living),
            "parliament_size": len(self.grand_parliament),
        })

    def _finale(self) -> dict[str, Any]:
        finalists = sorted(self.supreme_living)
        votes: list[int] = []
        fv_votes: dict[int, int] = {}
        fvs = {fv for fv in self.house_first_victim.values() if fv is not None}

        for dp in self.grand_parliament:
            p = self.players[dp]
            if p.archetype == "RANDOM":
                choice = self.rng.choice(finalists)
            else:
                def j_score(fid: int) -> float:
                    val = p.trust.get(fid, 0.0)
                    if fid in p.allies:
                        val += 8.0
                    if fid in p.betrayed_by:
                        val -= 4.5
                    if p.killed_by == fid:
                        val -= 3.0
                    if not self.players[fid].empty_suit:
                        val += 0.8
                    return val + self.rng.uniform(-1.0, 1.0)
                choice = max(finalists, key=j_score)
            votes.append(choice)
            if dp in fvs:
                fv_votes[dp] = choice

        # Dual/Multi-First-Victim Finale Tiebreak (if First Victims split, random Speaker of the Dead breaks it)
        fv_tally = Counter(fv_votes.values())
        if fv_tally:
            fmx = max(fv_tally.values())
            f_lead = [f for f in finalists if fv_tally[f] == fmx]
            fv_pick = f_lead[0] if len(f_lead) == 1 else self.rng.choice(f_lead)
        else:
            fv_pick = self.rng.choice(finalists)

        receipts = {f: self.players[f].broken_receipts_on_me for f in finalists if self.players[f].broken_receipts_on_me > 0}
        empty = {f for f in finalists if self.players[f].empty_suit}
        fin = score_finale(
            finalists,
            votes,
            empty_suit=empty,
            broken_receipts=receipts,
            first_victim_pick=fv_pick,
            empty_suit_penalty=self.ruleset.param("finale.empty_suit_penalty"),
            broken_receipt_penalty=self.ruleset.param("finale.broken_receipt_penalty"),
            broken_receipt_penalty_stacks=self.ruleset.param("finale.broken_receipt_penalty_stacks"),
        )
        return {
            "model": "republic_v3",
            "rules_version": self.ruleset.version,
            "mode": "republic",
            "players": self.players_count,
            "houses": self.houses_count,
            "merge_per_house": self.merge_per_house,
            "seed": self.seed,
            "policy": self.policy,
            "bloc_placement": self.bloc_placement,
            "days_total": self.day,
            "convergence_day": self.convergence_day,
            "cut1_wait_for_convergence": (self.convergence_day - 1) if self.convergence_day else 0,
            "winner": fin.winner,
            "winner_archetype": self.players[fin.winner].archetype,
            "winner_in_bloc": fin.winner in self.bloc_pids,
            "finalists": finalists,
            "finalist_houses": [self.players[f].home_house for f in finalists],
            "house_first_victims": dict(self.house_first_victim),
            "finale_raw": dict(fin.raw),
            "finale_adjusted": dict(fin.adjusted),
            "decided_by": fin.decided_by,
            "event_counts": dict(sorted(self.counts.items())),
            "trace": self.trace,
        }

    def run(self) -> dict[str, Any]:
        # Phase 1: Parallel Houses run simultaneously (1 day = 1 cut per active House)
        while any(len(members) > self.merge_per_house for members in self.house_living.values()):
            self.day += 1
            for h_idx in range(self.houses_count):
                if len(self.house_living[h_idx]) > self.merge_per_house:
                    self._house_day(h_idx)
            if self.day > 40:
                raise RuntimeError("Republic Phase 1 exceeded safety bound")

        # Convergence into Supreme House!
        self.convergence_day = self.day
        for members in self.house_living.values():
            self.supreme_living.update(members)
        # Retire Phase-1 Ghost Ballots at Convergence
        for p in self.players.values():
            p.ghost_available = False
        # Previous Knives from final parallel day cannot go back-to-back on Convergence Day + 1
        self.supreme_prev_knives = {
            pk for pk in self.house_prev_knife.values() if pk is not None and pk in self.supreme_living
        }
        self.trace.append({
            "day": self.day, "stage": "convergence",
            "survivors": sorted(self.supreme_living),
            "parliament_size": len(self.grand_parliament),
        })

        # Phase 2: Supreme House -> Final Two
        while len(self.supreme_living) > 2:
            self._supreme_day()
            if self.day > 60:
                raise RuntimeError("Republic Supreme Phase 2 exceeded safety bound")

        return self._finale()


def simulate_republic_game(
    players: int = 20,
    *,
    houses: int | None = None,
    merge_per_house: int | None = None,
    seed: int | None = None,
    ruleset: Ruleset | None = None,
    policy: str = "archetype_mix",
    bloc_placement: str = "same_house",
    co_investigators_above: int = 0,
) -> dict[str, Any]:
    return RepublicGame(
        players,
        houses=houses,
        merge_per_house=merge_per_house,
        seed=seed,
        ruleset=ruleset,
        policy=policy,
        bloc_placement=bloc_placement,
        co_investigators_above=co_investigators_above,
    ).run()


def simulate_republic(
    players: int = 20,
    *,
    games: int = 1_000,
    houses: int | None = None,
    merge_per_house: int | None = None,
    seed: int | None = None,
    ruleset: Ruleset | None = None,
    policy: str = "archetype_mix",
    bloc_placement: str = "same_house",
    co_investigators_above: int = 0,
) -> dict[str, Any]:
    """Run a reproducible batch of Multi-House Republic seasons."""
    if players < 11:
        raise ValueError("Republic requires at least 11 players")
    if games < 1:
        raise ValueError("games must be at least 1")
    actual_seed = secrets.randbits(64) if seed is None else seed
    rng = random.Random(actual_seed)
    rs = ruleset or load_ruleset()

    days_sum = 0
    conv_sum = 0
    wait_sum = 0
    bloc_wins = 0
    cross_house_finales = 0
    arch_wins: Counter[str] = Counter()
    decided_by: Counter[str] = Counter()
    event_counts: Counter[str] = Counter()
    houses_used = 0

    for _ in range(games):
        g_seed = rng.getrandbits(64)
        res = simulate_republic_game(
            players,
            houses=houses,
            merge_per_house=merge_per_house,
            seed=g_seed,
            ruleset=rs,
            policy=policy,
            bloc_placement=bloc_placement,
            co_investigators_above=co_investigators_above,
        )
        houses_used = res["houses"]
        days_sum += res["days_total"]
        conv_sum += res["convergence_day"] or 0
        wait_sum += res["cut1_wait_for_convergence"]
        bloc_wins += int(res["winner_in_bloc"])
        cross_house_finales += int(len(set(res["finalist_houses"])) > 1)
        arch_wins[res["winner_archetype"]] += 1
        decided_by[res["decided_by"]] += 1
        event_counts.update(res["event_counts"])

    return {
        "model": "republic_v3",
        "rules_version": rs.version,
        "mode": "republic",
        "players": players,
        "houses": houses_used,
        "games": games,
        "batch_seed": actual_seed,
        "policy": policy,
        "bloc_placement": bloc_placement if policy == "bloc_test" else None,
        "mean_days_total": days_sum / games,
        "mean_convergence_day": conv_sum / games,
        "mean_cut1_wait_days": wait_sum / games,
        "cross_house_finale_rate": cross_house_finales / games,
        "bloc_win_rate": (bloc_wins / games) if policy == "bloc_test" else None,
        "bloc_fair_share": (2.0 / players) if policy == "bloc_test" else None,
        "archetype_wins": dict(sorted(arch_wins.items())),
        "decided_by": dict(sorted(decided_by.items())),
        "event_counts": dict(sorted(event_counts.items())),
        "policy_and_limits": [
            "Runs real parallel instances of the shared ballot/cut rules kernel in each House, merging survivors into a Supreme House with a joint Parliament.",
            "Does not model cross-House Gallery federal powers (Subpoena/Reshuffle) or human group-chat diplomacy.",
        ],
    }
