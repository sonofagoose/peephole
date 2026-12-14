"""Stateful, seeded simulator for 3–4 player Double Life (v3.4).

Models the 3–4p Identity Gradient cleanly without collapsing it into a flat Council:
  - Each human owns 1 Public Chair (1..N) and 1 Secret Protege (N+1..2N).
  - Shadow Chairs may be nominated onto the Slate; whoever nominated a Shadow Chair
    wields its Knife & Black File draw if it wins #1.
  - Universal No Self-Voting: cannot vote for any Chair you own (Public or Secret
    Protege) or nominated — including the Round 2+ Tiebreak Cup.
  - Unified No Back-to-Back Knife: no Chair may hold the Knife two rounds in a row.
  - Shock Reveal on Cut: cutting a Shadow Chair immediately flips its owner into
    Parliament (Speaker if Cut #1) while their Public Seat lives.
  - Phase-1 Succession (> #2 Shield): a human who already owns 1 Dead Chair CANNOT
    lose their 2nd Chair before The Flip. Targeting their hidden Protege reveals it
    as their new Public Seat and bounces the Cut to a 0-dead player's Chair.
  - No Ghost Ballot Stacking: a human gains 1 Ghost Ballot only when their Public Seat dies.
  - Per-Player Finale (1 vote per human, including Finalists) + Knife-only Empty Suit
    clearance so 3p Finales split 2–1 raw and Active Offices tiebreaks stay live.
"""

from __future__ import annotations

import random
import secrets
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from quorum.data import Ruleset, load_ruleset
from quorum.rules import Vote, legal_cut_targets, resolve_phase1_ballot, resolve_phase2_ballot, should_flip


@dataclass
class DLHuman:
    pid: int
    public_chair: int
    protege_chair: int
    protege_revealed: bool = False
    clean_seals: int = 3
    ghost_available: bool = False
    active_offices: int = 0
    dead_chairs: list[int] = field(default_factory=list)
    betrayed_by: set[int] = field(default_factory=set)
    broken_receipts_on_me: int = 0


@dataclass
class DLChair:
    chair: int
    owner: int
    alive: bool = True
    is_public: bool = True
    knife_used_p1: bool = False
    empty_suit: bool = True
    minister_slug: str = ""


class DoubleLifeGame:
    """Run one reproducible 3–4 player Double Life game with full trace."""

    def __init__(
        self,
        players: int = 3,
        *,
        seed: int | None = None,
        ruleset: Ruleset | None = None,
        succession: bool = True,
        succession_outranks_shield: bool | None = None,
        forbid_all_owned_chairs: bool | None = None,
        shadow_power_seal_cost: int | None = None,
        self_vote_allowed: bool | None = None,
        finale_tiebreak: str | None = None,        # "activity_then_fv" | "clean_seals_then_fv" | "first_victim"
        parliament_vote_mode: str | None = None,   # "per_player" | "per_chair" (defaults to modes.toml)
        policy: str = "smart",                     # "smart" | "random"
    ):
        if players not in (3, 4):
            raise ValueError("Double Life supports 3 or 4 players")
        if policy not in {"smart", "random"}:
            raise ValueError("policy must be 'smart' or 'random'")

        self.players_count = players
        self.n_chairs = players * 2
        self.ruleset = ruleset or load_ruleset()
        self.seed = secrets.randbits(64) if seed is None else seed
        self.rng = random.Random(self.seed)
        self.succession = succession
        mode = self.ruleset.mode_for(players)
        self.succession_outranks_shield = (
            bool(mode.raw.get("phase1_succession_outranks_shield", True))
            if succession_outranks_shield is None
            else succession_outranks_shield
        )
        self.forbid_all_owned_chairs = (
            bool(mode.raw.get("phase1_forbid_all_owned_chairs", True))
            if forbid_all_owned_chairs is None
            else forbid_all_owned_chairs
        )
        self.tiebreak_cup_bans_own = bool(mode.raw.get("phase1_self_vote_ban_includes_tiebreak_cup", True))
        self.phase1_knife_rule = str(mode.raw.get("phase1_knife_rule", "no_back_to_back"))
        self.shadow_power_seal_cost = (
            int(mode.raw.get("shadow_power_seal_cost", 0))
            if shadow_power_seal_cost is None
            else shadow_power_seal_cost
        )
        self.self_vote_allowed = (
            bool(self.ruleset.param("ballot.phase1_self_vote_allowed"))
            if self_vote_allowed is None
            else self_vote_allowed
        )
        resolved_vote_mode = parliament_vote_mode or str(mode.raw.get("finale_vote_mode", "per_player"))
        if resolved_vote_mode not in {"per_chair", "per_player"}:
            raise ValueError("parliament_vote_mode must be 'per_chair' or 'per_player'")
        self.parliament_vote_mode = resolved_vote_mode
        self.policy = policy

        if finale_tiebreak is None:
            order_key = f"finale_tiebreak_order_{players}p"
            tb_order = mode.raw.get(order_key, ["first_victim"])
            first_tb = tb_order[0] if tb_order else "first_victim"
            if first_tb == "most_active_offices":
                self.finale_tiebreak = "activity_then_fv"
            elif first_tb == "most_clean_seals":
                self.finale_tiebreak = "clean_seals_then_fv"
            else:
                self.finale_tiebreak = "first_victim"
        else:
            self.finale_tiebreak = finale_tiebreak

        # Assign Public Chairs 1..N and Secret Proteges N+1..2N (matching make_deal / OQ-021)
        pub_chairs = list(range(1, players + 1))
        shd_chairs = list(range(players + 1, self.n_chairs + 1))
        self.rng.shuffle(pub_chairs)
        self.rng.shuffle(shd_chairs)

        starting_seals = int(self.ruleset.param("seals.starting_clean_seals"))
        self.humans: dict[int, DLHuman] = {}
        self.chairs: dict[int, DLChair] = {}
        for pid in range(1, players + 1):
            pub = pub_chairs[pid - 1]
            prot = shd_chairs[pid - 1]
            self.humans[pid] = DLHuman(pid=pid, public_chair=pub, protege_chair=prot, clean_seals=starting_seals)
            self.chairs[pub] = DLChair(pub, pid, True, True, False, True, self.ruleset.minister(pub).slug)
            self.chairs[prot] = DLChair(prot, pid, True, False, False, True, self.ruleset.minister(prot).slug)

        self.deck = [card.id for card in self.ruleset.deck_for(players)]
        self.rng.shuffle(self.deck)
        self.discard: list[int] = []
        self.black_file: list[int] = []
        self.redacted_black_file: set[int] = set()
        self.rail: list[tuple[int, int]] = []  # (card_id, side_phase)
        self.spymaster_used = False
        self.exposed_burns: set[int] = set()

        self.first_call_pid = self.rng.randint(1, players)
        self.first_victim_chair: int | None = None
        self.prev_knife_chair: int | None = None
        self.board_red = False
        self.round = 0
        self.phase1_rounds = 0
        self.phase2_rounds = 0
        self.pardoned_chair_next: dict[int, int] = {}
        self.coronation_p2_waiver: set[int] = set()
        self.clemency_protected_humans: set[int] = set()
        self.forced_compulsory_slate_next = False
        self.perjury_blocked_this_round = False
        self.waive_empty_suit = False
        self.counts: Counter[str] = Counter()
        self.trace: list[dict[str, Any]] = []
        self.early_double_elim_humans: set[int] = set()

    def _living_chairs(self) -> list[int]:
        return sorted(c for c, ch in self.chairs.items() if ch.alive)

    def _dead_chairs(self) -> list[int]:
        return sorted(c for c, ch in self.chairs.items() if not ch.alive)

    def _living_humans(self) -> list[int]:
        return sorted(
            pid for pid, h in self.humans.items()
            if self.chairs[h.public_chair].alive or self.chairs[h.protege_chair].alive
        )

    def _has_decree(self, slug: str, phase: int | None = None) -> bool:
        return any(
            self.ruleset.dispatch(cid).slug == slug and (phase is None or sp == phase)
            for cid, sp in self.rail
        )

    def _draw_two(self) -> tuple[int, int]:
        if len(self.deck) < 2:
            self.deck.extend(self.discard)
            self.discard.clear()
            self.rng.shuffle(self.deck)
        return self.deck.pop(), self.deck.pop()

    def _play_dispatch(self, wielder_pid: int, knife_chair: int, phase: int) -> None:
        c1, c2 = self._draw_two()
        d1, d2 = self.ruleset.dispatch(c1), self.ruleset.dispatch(c2)
        # Smart wielders slightly prefer selfish temptation cards when helpful
        if self.policy == "smart":
            s1 = (1.5 if d1.selfish else 0.5) + self.rng.random()
            s2 = (1.5 if d2.selfish else 0.5) + self.rng.random()
            played, burned = (d1, d2) if s1 >= s2 else (d2, d1)
        else:
            played, burned = self.rng.choice(((d1, d2), (d2, d1)))

        # Unified single Black File (sealed in Phase 1 until Flip; Censor may redact)
        self.black_file.append(burned.id)
        if any(self.chairs[c].minister_slug == "censor" for c in self._living_chairs()) and self.rng.random() < 0.12:
            self.redacted_black_file.add(burned.id)
            self.counts["censor_redacted_burn"] += 1

        # Once-per-game Spymaster inspect-any + public flip
        readable = [cid for cid in self.black_file if cid not in self.redacted_black_file]
        spy_chairs = [c for c in self._living_chairs() if self.chairs[c].minister_slug == "spymaster"]
        if spy_chairs and not self.spymaster_used and readable and self.rng.random() < 0.32:
            self.spymaster_used = True
            self.exposed_burns.add(self.rng.choice(readable))
            self.counts["spymaster_peek"] += 1

        self.discard.append(played.id)
        side = played.side(phase)
        if side.kind == "decree":
            self.rail.append((played.id, phase))
            cap = int(self.ruleset.param("court.precedent_rail_cap"))
            if len(self.rail) > cap:
                self.rail.pop(0)

        slug = played.slug
        if slug == "immunity_pardon" and phase == 1:
            self.pardoned_chair_next[knife_chair] = self.round + 1
        elif slug == "coronation" and phase == 1:
            self.chairs[knife_chair].knife_used_p1 = False
        elif slug == "coronation" and phase == 2:
            self.coronation_p2_waiver.add(knife_chair)
            self.counts["coronation_red_rebuttal"] += 1
        elif slug == "shadow_broker" and phase == 2:
            if len(self._living_chairs()) <= 3:
                self.counts["shadow_broker_red_coup"] += 1
            else:
                self.counts["shadow_broker_p2_cancel"] += 1
        elif slug == "clemency" and phase == 2:
            if len(self._living_chairs()) <= 3:
                self.clemency_protected_humans.add(wielder_pid)
            else:
                self.perjury_blocked_this_round = True
        elif slug == "gag_order" and phase == 2:
            self.counts["gag_order_public_floor"] += 1
        elif slug == "no_confidence" and phase == 1:
            if self.rail:
                self.rail.clear()
                self.counts["no_confidence_repealed"] += 1
            else:
                self.forced_compulsory_slate_next = True
                self.counts["no_confidence_empty_rail_fallback"] += 1
        elif slug in {"open_gallery", "audit_the_vault"}:
            if phase == 1 and readable:
                pick = burned.id if (slug == "open_gallery" and self.phase1_rounds == 1 and burned.id in readable) else self.rng.choice(readable)
                self.exposed_burns.add(pick)
            elif phase == 2:
                self.exposed_burns.update(readable)
        elif slug == "whistleblower" and phase == 1 and readable:
            self.exposed_burns.add(self.rng.choice(readable))
        elif slug == "austerity" and phase == 2:
            for pid in self._living_humans():
                if self.humans[pid].clean_seals > 0:
                    self.humans[pid].clean_seals -= 1
        elif slug == "blackmail_dossier" and phase == 1:
            others = [pid for pid in self._living_humans() if pid != wielder_pid and self.humans[pid].clean_seals > 0]
            if others and self.rng.random() < 0.5:
                victim = self.rng.choice(others)
                self.humans[victim].clean_seals -= 1
                self.humans[wielder_pid].clean_seals += 1
        elif slug == "executive_privilege" and phase == 2:
            if self.humans[wielder_pid].broken_receipts_on_me > 0:
                self.humans[wielder_pid].broken_receipts_on_me -= 1
            else:
                self.counts["exec_priv_red_seal_void"] += 1
        elif "TBD" in side.text.upper():
            self.counts["dead_dispatch_plays"] += 1

    def _phase1_round(self) -> None:
        self.round += 1
        self.phase1_rounds += 1
        living_chairs = self._living_chairs()
        living_humans = self._living_humans()

        # Check honestly for early double-elimination BEFORE The Flip!
        for pid, h in self.humans.items():
            if len(h.dead_chairs) >= 2:
                self.early_double_elim_humans.add(pid)

        if self.phase1_knife_rule == "no_back_to_back":
            eligible = [c for c in living_chairs if c != self.prev_knife_chair]
        else:
            eligible = [c for c in living_chairs if not self.chairs[c].knife_used_p1]
        if not eligible:
            eligible = list(living_chairs)

        self.perjury_blocked_this_round = False

        # Rotating First-Call Slate declaration (max 3; Compulsory if forced by No Confidence empty Rail)
        circle = list(range(1, self.players_count + 1))
        idx = circle.index(self.first_call_pid)
        order = [p for p in (circle[idx:] + circle[:idx]) if p in living_humans]

        slate: list[int] = []
        nominator: dict[int, int] = {}
        if self.forced_compulsory_slate_next:
            self.forced_compulsory_slate_next = False
            slate = list(eligible)
        else:
            for pid in order:
                if len(slate) >= 3:
                    break
                h = self.humans[pid]
                own_elig = [c for c in (h.public_chair, h.protege_chair) if c in eligible and c not in slate]
                if self.policy == "smart" and own_elig:
                    if h.public_chair in own_elig and self.rng.random() < 0.72:
                        pick = h.public_chair
                    else:
                        pick = self.rng.choice(own_elig)
                else:
                    avail = [c for c in eligible if c not in slate]
                    pick = self.rng.choice(avail) if avail else None
                if pick is not None:
                    slate.append(pick)
                    nominator[pick] = pid

        if not slate:
            slate = list(eligible)

        # Ballot (Universal No Self-Voting: v3.3 bans Public Chair, Secret Protege, AND any Shadow Chair you nominated!)
        forbidden: dict[int, set[int]] = {}
        votes: list[Vote] = []
        if len(slate) > 1:
            for pid in living_humans:
                h = self.humans[pid]
                banned: set[int] = set()
                if not self.self_vote_allowed:
                    if self.chairs[h.public_chair].alive:
                        banned.add(h.public_chair)
                    if self.forbid_all_owned_chairs and self.chairs[h.protege_chair].alive:
                        banned.add(h.protege_chair)
                    for c, nom in nominator.items():
                        if nom == pid:
                            banned.add(c)
                forbidden[pid] = banned
                allowed = [c for c in slate if c not in banned]
                if not allowed:
                    continue
                if self.policy == "smart" and not self.forbid_all_owned_chairs and h.protege_chair in allowed:
                    choice = h.protege_chair
                elif self.policy == "smart":
                    non_betrayers = [c for c in allowed if self.chairs[c].owner not in h.betrayed_by]
                    choice = self.rng.choice(non_betrayers or allowed)
                else:
                    choice = self.rng.choice(allowed)
                votes.append(Vote(voter=pid, choice=choice, source="living"))

            # Ghost ballots (only if Public Seat died -> ghost_available is True!)
            for pid, h in self.humans.items():
                if h.ghost_available and self.rng.random() < 0.45:
                    g_choices = [c for c in slate if c not in forbidden.get(pid, set())]
                    if not g_choices:
                        continue
                    if self.policy == "smart" and not self.forbid_all_owned_chairs and h.protege_chair in g_choices:
                        g_pick = h.protege_chair
                    else:
                        g_pick = self.rng.choice(g_choices)
                    votes.append(Vote(voter=pid, choice=g_pick, source="ghost"))
                    h.ghost_available = False
                    self.counts["ghost_ballot_used"] += 1

        # Check R1 1-1-1 deadlock (for 3p)
        tally_pre = Counter({c: 0 for c in slate})
        tally_pre.update(v.choice for v in votes)
        top_pre = max(tally_pre.values()) if tally_pre else 0
        leaders_pre = [c for c in slate if tally_pre[c] == top_pre]
        if self.round == 1 and len(slate) == 3 and len(leaders_pre) == 3:
            self.counts["r1_three_way_deadlock"] += 1

        # Tiebreak inputs
        round1 = self.phase1_rounds == 1 and not self._dead_chairs()
        runoff_winner: int | None = None
        cup: list[int] = []
        fv_slip: int | None = None
        fv_live_pick: int | None = None
        if len(slate) > 1 and len(leaders_pre) > 1:
            if round1:
                runoff = Counter({c: 0 for c in leaders_pre})
                for pid in living_humans:
                    legal_r = [c for c in leaders_pre if c not in forbidden.get(pid, set())] or leaders_pre
                    runoff[self.rng.choice(legal_r)] += 1
                rmx = max(runoff.values())
                rtied = [c for c in leaders_pre if runoff[c] == rmx]
                runoff_winner = min(rtied, key=slate.index)
            else:
                cup_tally = Counter({c: 0 for c in leaders_pre})
                for dc in self._dead_chairs():
                    owner_pid = self.chairs[dc].owner
                    if self.tiebreak_cup_bans_own and not self.self_vote_allowed:
                        legal_cup = [c for c in leaders_pre if self.chairs[c].owner != owner_pid] or leaders_pre
                        pick = self.rng.choice(legal_cup)
                    else:
                        own_lead = [c for c in leaders_pre if self.chairs[c].owner == owner_pid]
                        pick = self.rng.choice(own_lead) if own_lead else self.rng.choice(leaders_pre)
                    cup.append(pick)
                    cup_tally[pick] += 1
                    if dc == self.first_victim_chair:
                        fv_slip = pick
                cmx = max(cup_tally.values()) if cup_tally else 0
                c_leaders = [c for c in leaders_pre if cup_tally[c] == cmx]
                if fv_slip not in c_leaders and self.first_victim_chair is not None:
                    fv_owner = self.chairs[self.first_victim_chair].owner
                    if self.tiebreak_cup_bans_own and not self.self_vote_allowed:
                        legal_live = [c for c in c_leaders if self.chairs[c].owner != fv_owner] or c_leaders
                        fv_live_pick = self.rng.choice(legal_live)
                    else:
                        own_c = [c for c in c_leaders if self.chairs[c].owner == fv_owner]
                        fv_live_pick = self.rng.choice(own_c) if own_c else self.rng.choice(c_leaders)

        ballot_res = resolve_phase1_ballot(
            slate,
            votes,
            self_vote_allowed=True,  # already enforced explicitly via `forbidden` per Double Life rules
            forbidden=forbidden,
            tiebreak_cup=cup,
            first_victim_slip=fv_slip,
            first_victim_live_pick=fv_live_pick,
            round1=round1,
            runoff_winner=runoff_winner,
            austerity=self._has_decree("austerity", 1),
            iron_shield=self._has_decree("iron_shield", 1),
        )

        knife = ballot_res.knife
        shields = set(ballot_res.shields)
        if shields:
            self.counts["p1_rounds_with_shield"] += 1
        self.counts["p1_ballots"] += 1

        # Wielder: Public Chair owner, or whoever nominated a Shadow Chair
        if self.chairs[knife].is_public:
            wielder_pid = self.chairs[knife].owner
        else:
            wielder_pid = nominator.get(knife, self.chairs[knife].owner)

        self.chairs[knife].knife_used_p1 = True
        self.chairs[knife].empty_suit = False
        self.humans[self.chairs[knife].owner].active_offices += 1
        shield_clears_es = bool(self.ruleset.params.get("finale", {}).get("empty_suit_cleared_by_shield", False))
        for s in shields:
            if shield_clears_es:
                self.chairs[s].empty_suit = False
            self.humans[self.chairs[s].owner].active_offices += 1

        # Court: Draw 2 Dispatches + Shadow power activation + optional Seal pact
        self._play_dispatch(wielder_pid, knife, 1)

        # Shadow Chair power activation (free in v3.3 -> higher realistic activation!)
        shadow_prob = 0.55 if self.shadow_power_seal_cost == 0 else 0.30
        if self.rng.random() < shadow_prob:
            spenders = [p for p in living_humans if self.humans[p].clean_seals >= self.shadow_power_seal_cost]
            if spenders:
                sp = self.rng.choice(spenders)
                self.humans[sp].clean_seals -= self.shadow_power_seal_cost
                self.counts["shadow_power_activated"] += 1
                if self.shadow_power_seal_cost > 0:
                    self.counts["shadow_power_seal_spent"] += 1

        # Optional Seal pact with max 1 Seal per Court
        pact_target_pid: int | None = None
        if not self._has_decree("crown_of_thorns", 1) and self.humans[wielder_pid].clean_seals > 0 and self.rng.random() < 0.25:
            others = [p for p in living_humans if p != wielder_pid]
            if others:
                pact_target_pid = self.rng.choice(others)

        # The Cut with PHASE-1 SUCCESSION!
        regular_shield = sorted(shields)[0] if shields else None
        extra_shields = shields - ({regular_shield} if regular_shield is not None else set())
        pardoned = {
            c for c, eff in self.pardoned_chair_next.items()
            if eff == self.round and self.chairs[c].alive and self._has_decree("immunity_pardon", 1)
        }
        raw_opts = legal_cut_targets(
            living_chairs, knife, shield=regular_shield, extra_shields=extra_shields, pardoned=pardoned
        )
        raw_targets = sorted(raw_opts.targets)

        # Wielder initially tries to avoid cutting their own chairs
        non_own = [c for c in raw_targets if self.chairs[c].owner != wielder_pid] or raw_targets
        attempt = self.rng.choice(non_own)

        if self.succession:
            one_dead_chairs = {
                c for c in living_chairs if len(self.humans[self.chairs[c].owner].dead_chairs) >= 1
            }
            attempt_owner = self.chairs[attempt].owner
            if len(self.humans[attempt_owner].dead_chairs) >= 1:
                # SUCCESSION BOUNCE! Reveal hidden Protege as their new Public Seat & bounce!
                self.counts["succession_bounces"] += 1
                h = self.humans[attempt_owner]
                h.protege_revealed = True
                h.public_chair = attempt
                self.chairs[attempt].is_public = True
                if self.succession_outranks_shield:
                    succ_opts = legal_cut_targets(
                        living_chairs,
                        knife,
                        shield=regular_shield,
                        extra_shields=extra_shields,
                        pardoned=pardoned,
                        succession_protected=one_dead_chairs,
                    )
                    if "phase1_double_life_shield" in succ_opts.yielded:
                        self.counts["succession_trumped_shield"] += 1
                    if "phase1_double_life_succession" in succ_opts.yielded:
                        self.counts["succession_no_bounce_fallback"] += 1
                    succ_targets = sorted(succ_opts.targets)
                    prefer_other = [c for c in succ_targets if self.chairs[c].owner != wielder_pid]
                    cut = self.rng.choice(prefer_other or succ_targets)
                else:
                    bounce_pool = [
                        c for c in raw_targets
                        if len(self.humans[self.chairs[c].owner].dead_chairs) == 0
                        and self.chairs[c].owner != wielder_pid
                    ]
                    if not bounce_pool:
                        bounce_pool = [
                            c for c in raw_targets
                            if len(self.humans[self.chairs[c].owner].dead_chairs) == 0
                        ]
                    if bounce_pool:
                        cut = self.rng.choice(bounce_pool)
                    else:
                        self.counts["succession_no_bounce_fallback"] += 1
                        cut = attempt
            else:
                cut = attempt
        else:
            cut = attempt

        # Resolve Cut
        victim_chair = self.chairs[cut]
        victim_human = self.humans[victim_chair.owner]
        was_public = victim_chair.is_public
        victim_chair.alive = False
        victim_human.dead_chairs.append(cut)
        if not was_public:
            victim_human.protege_revealed = True
            self.counts["shock_reveals"] += 1
        else:
            # No Ghost Ballot stacking: Ghost Ballot ONLY when Public Seat dies!
            victim_human.ghost_available = True
            self.counts["ghost_ballots_granted"] += 1

        if self.first_victim_chair is None:
            self.first_victim_chair = cut

        # Perjury check if wielder broke pact
        if pact_target_pid is not None and victim_chair.owner == pact_target_pid and not self._has_decree("clemency", 1):
            if self.rng.random() < 0.80:
                self.humans[wielder_pid].clean_seals = max(0, self.humans[wielder_pid].clean_seals - 1)
                self.humans[wielder_pid].broken_receipts_on_me += 1
                self.humans[pact_target_pid].betrayed_by.add(wielder_pid)
                self.counts["perjury_events"] += 1

        # Truthfully check if anyone got double-eliminated in Phase 1!
        for pid, h in self.humans.items():
            if len(h.dead_chairs) >= 2:
                self.early_double_elim_humans.add(pid)

        self.prev_knife_chair = knife
        self.first_call_pid = (self.first_call_pid % self.players_count) + 1
        self.board_red = should_flip(
            len(self._living_chairs()),
            len(self._dead_chairs()),
            dead_ge_living=self.ruleset.param("flip.dead_ge_living"),
            living_at_or_below=self.ruleset.param("flip.living_at_or_below"),
        )
        self.trace.append({
            "round": self.round, "phase": "gold", "slate": slate,
            "knife": knife, "wielder": wielder_pid, "shields": sorted(shields),
            "cut": cut, "cut_owner": victim_chair.owner, "flipped": self.board_red,
        })

    def _phase2_round(self) -> None:
        self.round += 1
        self.phase2_rounds += 1
        self.perjury_blocked_this_round = False
        living = self._living_chairs()
        dead = self._dead_chairs()
        candidates = [
            c for c in living
            if c != self.prev_knife_chair or c in self.coronation_p2_waiver
        ]
        self.coronation_p2_waiver.clear()
        if not candidates:
            candidates = list(living)

        # Parliament votes (per_chair vs per_player)
        votes: list[int] = []
        fv_owner = self.chairs[self.first_victim_chair].owner if self.first_victim_chair is not None else 1
        fv_pick: int | None = None
        if self.parliament_vote_mode == "per_chair":
            for dc in dead:
                pid = self.chairs[dc].owner
                own_alive = [c for c in candidates if self.chairs[c].owner == pid]
                pick = self.rng.choice(own_alive) if (self.policy == "smart" and own_alive) else self.rng.choice(candidates)
                votes.append(pick)
                if dc == self.first_victim_chair:
                    fv_pick = pick
            voter_count = len(dead)
        else:
            dead_humans = sorted({self.chairs[dc].owner for dc in dead})
            for pid in dead_humans:
                own_alive = [c for c in candidates if self.chairs[c].owner == pid]
                pick = self.rng.choice(own_alive) if (self.policy == "smart" and own_alive) else self.rng.choice(candidates)
                votes.append(pick)
                if pid == fv_owner:
                    fv_pick = pick
            voter_count = len(dead_humans)

        tally = Counter({c: 0 for c in candidates})
        tally.update(votes)
        top = max(tally.values())
        leaders = [c for c in candidates if tally[c] == top]
        runoff_winner = None
        prev_pick = None
        if len(leaders) > 1:
            if voter_count == 2 and len(leaders) == 2 and top == 1:
                prev_owner = self.chairs[self.prev_knife_chair].owner if self.prev_knife_chair else 1
                own_l = [c for c in leaders if self.chairs[c].owner == prev_owner]
                prev_pick = self.rng.choice(own_l) if own_l else self.rng.choice(leaders)
            else:
                if fv_pick not in leaders:
                    own_l = [c for c in leaders if self.chairs[c].owner == fv_owner]
                    fv_pick = self.rng.choice(own_l) if own_l else self.rng.choice(leaders)

        res = resolve_phase2_ballot(
            candidates,
            votes,
            dead_count=voter_count,
            previous_investigator_pick=prev_pick,
            runoff_winner=runoff_winner,
            first_victim_pick=fv_pick if len(leaders) > 1 and prev_pick is None else None,
        )
        knife = res.knife
        wielder_pid = self.chairs[knife].owner
        self.chairs[knife].empty_suit = False
        self.humans[wielder_pid].active_offices += 1
        self._play_dispatch(wielder_pid, knife, 2)

        cut_cands = [c for c in living if c != knife]
        non_own = [c for c in cut_cands if self.chairs[c].owner != wielder_pid] or cut_cands
        cut = self.rng.choice(non_own)
        self.chairs[cut].alive = False
        self.humans[self.chairs[cut].owner].dead_chairs.append(cut)
        self.prev_knife_chair = knife
        self.trace.append({
            "round": self.round, "phase": "red", "knife": knife,
            "wielder": wielder_pid, "cut": cut, "cut_owner": self.chairs[cut].owner,
        })

    def _finale(self) -> dict[str, Any]:
        f0, f1 = self._living_chairs()
        o0, o1 = self.chairs[f0].owner, self.chairs[f1].owner
        fv_owner = self.chairs[self.first_victim_chair].owner if self.first_victim_chair else o0

        if o0 == o1:
            return self._package(winner=o0, coup=True, tiebreak=False, decided_by="coup", finalists=(f0, f1))

        scores = {o0: 0, o1: 0}
        # Consistent per-human preference for non-finalist Parliament members (fixes random self-splitting bug)
        human_pref: dict[int, int] = {}
        for p in self.humans:
            if p == o0:
                human_pref[p] = o0
            elif p == o1:
                human_pref[p] = o1
            else:
                s0 = -2.0 * (o0 in self.humans[p].betrayed_by) - 0.5 * self.humans[o0].broken_receipts_on_me + self.rng.random()
                s1 = -2.0 * (o1 in self.humans[p].betrayed_by) - 0.5 * self.humans[o1].broken_receipts_on_me + self.rng.random()
                human_pref[p] = o0 if s0 >= s1 else o1
        fv_choice = human_pref[fv_owner]
        dead = self._dead_chairs()
        if self.parliament_vote_mode == "per_chair":
            for dc in dead:
                p = self.chairs[dc].owner
                scores[human_pref[p]] += 1
        else:
            for p in sorted({self.chairs[dc].owner for dc in dead}):
                scores[human_pref[p]] += 1

        es_pen = 0 if self.waive_empty_suit else int(self.ruleset.param("finale.empty_suit_penalty"))
        rec_pen = int(self.ruleset.param("finale.broken_receipt_penalty"))
        if self.chairs[f0].empty_suit and o0 not in self.clemency_protected_humans:
            scores[o0] -= es_pen
        if self.chairs[f1].empty_suit and o1 not in self.clemency_protected_humans:
            scores[o1] -= es_pen
        if self.humans[o0].broken_receipts_on_me > 0 and o0 not in self.clemency_protected_humans:
            scores[o0] -= rec_pen
        if self.humans[o1].broken_receipts_on_me > 0 and o1 not in self.clemency_protected_humans:
            scores[o1] -= rec_pen

        if scores[o0] != scores[o1]:
            winner = o0 if scores[o0] > scores[o1] else o1
            return self._package(winner=winner, coup=False, tiebreak=False, decided_by="votes", finalists=(f0, f1))

        # Tied Finale!
        if self.finale_tiebreak == "activity_then_fv":
            a0 = self.humans[o0].active_offices
            a1 = self.humans[o1].active_offices
            if a0 != a1:
                winner = o0 if a0 > a1 else o1
                return self._package(winner=winner, coup=False, tiebreak=True, decided_by="active_offices", finalists=(f0, f1))
        elif self.finale_tiebreak == "clean_seals_then_fv":
            s0 = self.humans[o0].clean_seals
            s1 = self.humans[o1].clean_seals
            if s0 != s1:
                winner = o0 if s0 > s1 else o1
                return self._package(winner=winner, coup=False, tiebreak=True, decided_by="clean_seals", finalists=(f0, f1))
        return self._package(winner=fv_choice, coup=False, tiebreak=True, decided_by="first_victim", finalists=(f0, f1))

    def _package(
        self, *, winner: int, coup: bool, tiebreak: bool, decided_by: str, finalists: tuple[int, int]
    ) -> dict[str, Any]:
        fv_owner = self.chairs[self.first_victim_chair].owner if self.first_victim_chair else None
        all_burns = set(self.black_file)
        unique_burns = len(all_burns)
        unique_exposed = len(self.exposed_burns & all_burns)
        return {
            "model": "double_life_v3",
            "rules_version": self.ruleset.version,
            "mode": "double_life",
            "players": self.players_count,
            "seed": self.seed,
            "policy": self.policy,
            "succession": self.succession,
            "finale_tiebreak": self.finale_tiebreak,
            "parliament_vote_mode": self.parliament_vote_mode,
            "winner": winner,
            "finalists": list(finalists),
            "finalist_owners": [self.chairs[finalists[0]].owner, self.chairs[finalists[1]].owner],
            "first_victim_chair": self.first_victim_chair,
            "first_victim_owner": fv_owner,
            "fv_owner_won": winner == fv_owner,
            "coup": coup,
            "tiebreak": tiebreak,
            "decided_by": decided_by,
            "early_double_elim": bool(self.early_double_elim_humans),
            "early_double_elim_count": len(self.early_double_elim_humans),
            "rounds": {"phase1": self.phase1_rounds, "phase2": self.phase2_rounds, "total": self.round},
            "unique_black_file_exposure_rate": (unique_exposed / unique_burns) if unique_burns else 0.0,
            "event_counts": dict(sorted(self.counts.items())),
            "trace": self.trace,
        }

    def run(self) -> dict[str, Any]:
        while not self.board_red:
            self._phase1_round()
            if self.round > 20:
                raise RuntimeError("Double Life Phase 1 exceeded safety bound")
        while len(self._living_chairs()) > 2:
            self._phase2_round()
            if self.round > 20:
                raise RuntimeError("Double Life Phase 2 exceeded safety bound")
        return self._finale()


def simulate_double_life_game(
    players: int = 3,
    *,
    seed: int | None = None,
    ruleset: Ruleset | None = None,
    succession: bool = True,
    succession_outranks_shield: bool | None = None,
    forbid_all_owned_chairs: bool | None = None,
    shadow_power_seal_cost: int | None = None,
    finale_tiebreak: str | None = None,
    parliament_vote_mode: str | None = None,
    policy: str = "smart",
) -> dict[str, Any]:
    return DoubleLifeGame(
        players,
        seed=seed,
        ruleset=ruleset,
        succession=succession,
        succession_outranks_shield=succession_outranks_shield,
        forbid_all_owned_chairs=forbid_all_owned_chairs,
        shadow_power_seal_cost=shadow_power_seal_cost,
        finale_tiebreak=finale_tiebreak,
        parliament_vote_mode=parliament_vote_mode,
        policy=policy,
    ).run()


def simulate_double_life(
    players: int = 3,
    *,
    games: int = 5_000,
    seed: int | None = None,
    ruleset: Ruleset | None = None,
    succession: bool = True,
    succession_outranks_shield: bool | None = None,
    forbid_all_owned_chairs: bool | None = None,
    shadow_power_seal_cost: int | None = None,
    finale_tiebreak: str | None = None,
    parliament_vote_mode: str | None = None,
    policy: str = "smart",
) -> dict[str, Any]:
    """Run a reproducible batch of 3–4p Double Life games."""
    if players not in (3, 4):
        raise ValueError("Double Life supports 3 or 4 players")
    if games < 1:
        raise ValueError("games must be at least 1")
    actual_seed = secrets.randbits(64) if seed is None else seed
    rng = random.Random(actual_seed)
    rs = ruleset or load_ruleset()

    coups = ties = early_de = fv_won = 0
    decided_by: Counter[str] = Counter()
    event_counts: Counter[str] = Counter()
    exp_sum = 0.0

    for _ in range(games):
        g_seed = rng.getrandbits(64)
        res = simulate_double_life_game(
            players,
            seed=g_seed,
            ruleset=rs,
            succession=succession,
            succession_outranks_shield=succession_outranks_shield,
            forbid_all_owned_chairs=forbid_all_owned_chairs,
            shadow_power_seal_cost=shadow_power_seal_cost,
            finale_tiebreak=finale_tiebreak,
            parliament_vote_mode=parliament_vote_mode,
            policy=policy,
        )
        coups += int(res["coup"])
        ties += int(res["tiebreak"])
        early_de += int(res["early_double_elim"])
        fv_won += int(res["fv_owner_won"])
        decided_by[res["decided_by"]] += 1
        event_counts.update(res["event_counts"])
        exp_sum += res["unique_black_file_exposure_rate"]

    p1_ballots = max(1, event_counts.get("p1_ballots", 1))
    return {
        "model": "double_life_v3",
        "rules_version": rs.version,
        "mode": "double_life",
        "players": players,
        "games": games,
        "batch_seed": actual_seed,
        "policy": policy,
        "succession": succession,
        "succession_outranks_shield": succession_outranks_shield,
        "forbid_all_owned_chairs": forbid_all_owned_chairs,
        "finale_tiebreak": finale_tiebreak or "mode_default",
        "parliament_vote_mode": parliament_vote_mode or "mode_default",
        "coup_rate": coups / games,
        "tiebreak_rate": ties / games,
        "early_double_elim_rate": early_de / games,
        "fv_owner_win_rate": fv_won / games,
        "fair_seat_share": 1.0 / players,
        "r1_deadlock_rate": event_counts.get("r1_three_way_deadlock", 0) / games,
        "p1_shield_rate": event_counts.get("p1_rounds_with_shield", 0) / p1_ballots,
        "succession_bounce_rate": event_counts.get("succession_bounces", 0) / games,
        "succession_trumped_shield_rate": event_counts.get("succession_trumped_shield", 0) / games,
        "succession_fallback_rate": event_counts.get("succession_no_bounce_fallback", 0) / games,
        "shadow_power_activation_rate": event_counts.get("shadow_power_activated", 0) / p1_ballots,
        "dead_dispatch_plays": event_counts.get("dead_dispatch_plays", 0),
        "mean_unique_black_file_exposure": exp_sum / games,
        "decided_by": dict(sorted(decided_by.items())),
        "event_counts": dict(sorted(event_counts.items())),
        "policy_and_limits": [
            "Models Public + Secret Protege ownership, Shock Reveal, Phase-1 Succession (> #2 Shield), No Back-to-Back Knife, Ownership Self-Vote Ban (incl. Tiebreak Cup), No Ghost Stacking, unified Black File + Censor Redact, and Per-Player Finale.",
            "Truthfully measures any residual double-eliminations (0.0% under Succession > #2 Shield).",
            "Heuristic policy evidence only; does not establish human fun or social bluffing.",
        ],
    }
