"""Stateful, seeded simulator for the v3 one-Chair-per-player game loop.

Rules are enforced by this module and the pure helpers in ``quorum.rules``;
random policy choices live in ``RandomCouncilGame``. The engine keeps a full
event trace so a run can be replayed and inspected. It currently supports the
5–10 player Council family; multi-Chair Double Life and federated Republic
state are separate mode adapters, not approximated as a flat Council.
"""

from __future__ import annotations

import random
import secrets
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from quorum.data import Dispatch, Ruleset, load_ruleset
from quorum.rules import Vote, legal_cut_targets, resolve_phase1_ballot, resolve_phase2_ballot, score_finale, should_flip

SIMULATED_DISPATCH_SLUGS = frozenset({
    "executive_privilege", "immunity_pardon", "blackmail_dossier", "coronation",
    "shadow_broker", "clemency", "iron_shield", "open_gallery", "sunshine_act",
    "gag_order", "austerity", "crown_of_thorns", "silent_knife", "whistleblower",
    "audit_the_vault", "no_confidence", "snap_purge_1", "snap_purge_2",
})


@dataclass
class SimPlayer:
    chair: int
    minister_slug: str
    minister_name: str
    archetype: str = "RANDOM"
    clean_seals: int = 3
    ghost_available: bool = False
    empty_suit: bool = True
    used_power_round: bool = False
    used_power_game: bool = False
    knife_used_phase1: bool = False
    bonus_knife_uses: int = 0
    banned_from_slate_round: int | None = None
    gavel_bonus_votes: int = 0
    allies: set[int] = field(default_factory=set)
    betrayed_by: set[int] = field(default_factory=set)
    trust: dict[int, float] = field(default_factory=dict)
    killed_by: int | None = None


@dataclass
class Pact:
    owner: int
    holder: int
    protected_chair: int
    round_made: int
    expires_round: int = 0
    state: str = "clean"              # clean | broken | returned


@dataclass
class Receipt:
    id: int
    holder: int
    betrayer: int
    burned: bool = False


@dataclass
class ActiveDecree:
    card_id: int
    side_phase: int


class RandomCouncilGame:
    """Run one reproducible 5–10 player Council-family game.

    ``random`` uniformly samples legal choices. ``archetype_mix`` adds simple
    voter, bargaining, and cut heuristics for adversarial scenario exploration.
    Both policies are explicit approximations, not human-strategy models.
    """

    ARCHETYPES = frozenset({"RANDOM", "DIPLOMAT", "BACKSTABBER", "PASSIVE_GOAT", "CHAOS", "BLOC_ALLY", "CHECKED_OUT"})
    JURY_STYLES = frozenset({"mixed", "strategic", "bitter"})

    def __init__(
        self,
        players: int,
        *,
        seed: int | None = None,
        ruleset: Ruleset | None = None,
        policy: str = "random",
        archetypes: list[str] | None = None,
        jury_style: str = "mixed",
    ):
        if not 5 <= players <= 10:
            raise ValueError("The stateful Council simulator supports 5–10 players")
        if jury_style not in self.JURY_STYLES:
            raise ValueError(f"jury_style must be one of {sorted(self.JURY_STYLES)}")
        self.jury_style = jury_style
        self.ruleset = ruleset or load_ruleset()
        mode = self.ruleset.mode_for(players)
        if mode.id not in {"council", "full_council"}:
            raise ValueError(f"{mode.name} does not use the one-Chair Council simulator")
        self.players_count = players
        self.seed = secrets.randbits(64) if seed is None else seed
        self.rng = random.Random(self.seed)
        if policy not in {"random", "archetype_mix", "custom"}:
            raise ValueError("policy must be 'random', 'archetype_mix', or 'custom'")
        if archetypes is not None:
            if policy != "custom":
                raise ValueError("Pass archetypes only with policy='custom'")
            if len(archetypes) != players or any(a not in self.ARCHETYPES for a in archetypes):
                raise ValueError("custom archetypes must name one supported profile per player")
            chosen_archetypes = list(archetypes)
        elif policy == "archetype_mix":
            chosen_archetypes = ["DIPLOMAT", "BACKSTABBER", "PASSIVE_GOAT", "CHAOS", "CHECKED_OUT"]
            if players == 6:
                chosen_archetypes.append("CHECKED_OUT")
            else:
                chosen_archetypes.extend(("BLOC_ALLY", "BLOC_ALLY"))
                while len(chosen_archetypes) < players:
                    chosen_archetypes.append(self.rng.choice(("DIPLOMAT", "BACKSTABBER", "CHAOS")))
            chosen_archetypes = chosen_archetypes[:players]
            self.rng.shuffle(chosen_archetypes)
        else:
            chosen_archetypes = ["RANDOM"] * players
        self.policy = policy
        self.players: dict[int, SimPlayer] = {
            chair: SimPlayer(
                chair,
                self.ruleset.minister(chair).slug,
                self.ruleset.minister(chair).name,
                archetype=chosen_archetypes[chair - 1],
                trust={other: 0.0 for other in range(1, players + 1) if other != chair},
            )
            for chair in range(1, players + 1)
        }
        blocs = [chair for chair, player in self.players.items() if player.archetype == "BLOC_ALLY"]
        for chair in blocs:
            for ally in blocs:
                if ally != chair:
                    self.players[chair].allies.add(ally)
                    self.players[chair].trust[ally] = 5.0
        self.living = set(self.players)
        self.dead: list[int] = []
        self.first_victim: int | None = None
        self.speaker: int | None = None
        self.first_call = self.rng.choice(sorted(self.living))
        self.previous_investigator: int | None = None
        self.board_red = False
        self.round = 0
        self.phase1_round = 0
        self.phase2_round = 0
        self.deck = [card.id for card in self.ruleset.deck_for(players)]
        self.rng.shuffle(self.deck)
        self.discard: list[int] = []
        self.black_file: list[int] = []
        self.sealed_black_file: list[int] = []
        self.public_black_file: set[int] = set()
        self.peeked_black_file: set[int] = set()
        self.last_peeked_top2: set[int] = set()
        self.last_burned_card: int | None = None
        self.last_burn_was_cover_up = False
        self.rail: list[ActiveDecree] = []
        self.pacts: list[Pact] = []
        self.receipts: list[Receipt] = []
        self.next_receipt_id = 1
        self.whip_votes_next: dict[int, int] = {}
        self.pardons_next_round: dict[int, int] = {}
        self.phase2_veto_next: set[int] = set()
        self.coronation_p2_waiver: set[int] = set()
        self.clemency_protected_chairs: set[int] = set()
        self.cancel_parliament_vote_next = False
        self.tie_breaker_override: int | None = None
        self.finale_tie_favor: int | None = None
        self.waive_empty_suit = False
        self.open_finale_votes = False
        self.public_audiences = False
        self.skip_finale_speeches = False
        self.finale_qa_halved = False
        self.silent_court = False
        self.block_seal_this_court = False
        self.perjury_blocked_this_round = False
        self.forced_compulsory_slate_next = False
        self.next_first_call_override: int | None = None
        self.decrees_suspended_this_round: set[int] = set()
        self.prosecutor_targets: set[int] = set()
        self.prosecutor_lock_owner: int | None = None
        self.envoy_favors: int | None = None
        self.last_draw: tuple[int, int] | None = None
        self.last_shields: set[int] = set()
        self.events: list[dict[str, Any]] = []
        self.counts: Counter[str] = Counter()
        self.snap_pending = False
        self.snap_red_pending = False
        self.last_investigator: int | None = None
        self.finale_result = None

    def _event(self, name: str, **details: Any) -> None:
        self.events.append({"round": self.round, "phase": "red" if self.board_red else "gold", "event": name, **details})
        self.counts[name] += 1

    def _vote_preference(self, voter: int, candidate: int) -> float:
        player = self.players[voter]
        if player.archetype == "CHECKED_OUT":
            return self.rng.uniform(0.0, 3.0)
        if player.archetype in {"RANDOM", "PASSIVE_GOAT"}:
            return self.rng.random()
        if candidate in player.allies:
            return 5.0 + self.rng.random()
        if candidate in player.betrayed_by:
            return -5.0 + self.rng.random()
        receipts = sum(1 for r in self.receipts if r.betrayer == candidate and not r.burned)
        score = player.trust.get(candidate, 0.0) - receipts * 0.8
        if self.players[candidate].killed_by == voter:
            score -= 2.0
        if player.archetype == "CHAOS":
            score += self.rng.uniform(-3.0, 3.0)
        else:
            score += self.rng.uniform(-0.8, 0.8)
        return score

    def _preferred_vote(self, voter: int, candidates: list[int]) -> int:
        if not candidates:
            raise RuntimeError("No legal vote choices")
        if self.players[voter].archetype in {"RANDOM", "PASSIVE_GOAT", "CHECKED_OUT"}:
            return self.rng.choice(candidates)
        return max(candidates, key=lambda candidate: self._vote_preference(voter, candidate))

    def _card(self, card_id: int) -> Dispatch:
        return self.ruleset.dispatch(card_id)

    def _has_decree(self, slug: str, phase: int | None = None) -> bool:
        return any(
            self._card(active.card_id).slug == slug
            and (phase is None or active.side_phase == phase)
            and active.card_id not in self.decrees_suspended_this_round
            for active in self.rail
        )

    def _decree_effect(self, card_id: int) -> int:
        for active in reversed(self.rail):
            if active.card_id == card_id:
                return active.side_phase
        return 1

    def _draw_two(self) -> tuple[Dispatch, Dispatch]:
        if len(self.deck) < 2 and self.discard:
            self.deck.extend(self.discard)
            self.discard.clear()
            self.rng.shuffle(self.deck)
            self._event("dispatch_deck_reshuffled", deck_size=len(self.deck))
        if len(self.deck) < 2:
            raise RuntimeError("Dispatch deck cannot supply two cards")
        ids = (self.deck.pop(), self.deck.pop())
        self.last_draw = ids
        self._event("dispatch_draw", cards=list(ids))
        return self._card(ids[0]), self._card(ids[1])

    def _return_pact(self, pact: Pact) -> None:
        if pact.state == "clean":
            self.players[pact.owner].clean_seals += 1
            pact.state = "returned"

    def _receipt_for(self, holder: int, betrayer: int) -> Receipt | None:
        return next((r for r in self.receipts if r.holder == holder and r.betrayer == betrayer and not r.burned), None)

    def _create_receipt(self, holder: int, betrayer: int) -> None:
        receipt = Receipt(self.next_receipt_id, holder, betrayer)
        self.next_receipt_id += 1
        self.receipts.append(receipt)
        self._event("broken_receipt_created", receipt=receipt.id, holder=holder, betrayer=betrayer)

    def _break_pact(self, pact: Pact) -> None:
        if pact.state != "clean":
            return
        pact.state = "broken"
        self.players[pact.holder].betrayed_by.add(pact.owner)
        for player in self.players.values():
            if player.chair != pact.owner and pact.owner not in player.allies:
                player.trust[pact.owner] = player.trust.get(pact.owner, 0.0) - 1.5
        self._create_receipt(pact.holder, pact.owner)

    def _use_receipt(self, receipt: Receipt, option: str) -> None:
        receipt.burned = True
        self._event("broken_receipt_burned", receipt=receipt.id, option=option, betrayer=receipt.betrayer)
        if option == "shield" and self.last_shields:
            self.last_shields.discard(receipt.betrayer)
            self._event("receipt_stripped_shield", betrayer=receipt.betrayer)
        elif option == "veto":
            self.phase2_veto_next.add(receipt.betrayer)
        elif option == "reveal" and self.last_draw is not None:
            self.public_black_file.update(self.last_draw)
            if self.last_burn_was_cover_up and self.last_burned_card in self.last_draw:
                self._event("cover_up_exposed", source="broken_receipt", card_id=self.last_burned_card)
            self._event("receipt_revealed_draw", cards=list(self.last_draw))

    def _score_dispatch(self, investigator: int, card: Dispatch, phase: int) -> float:
        player = self.players[investigator]
        if player.archetype == "RANDOM":
            return self.rng.random()
        val = 0.5 + self.rng.uniform(0.0, 0.8)
        slug = card.slug
        my_receipts = sum(1 for r in self.receipts if r.betrayer == investigator and not r.burned)
        my_clean_pacts = sum(1 for p in self.pacts if p.owner == investigator and p.state == "clean")
        if card.selfish:
            if slug == "executive_privilege" and ((phase == 1 and my_clean_pacts) or (phase == 2 and my_receipts)):
                val += 2.5
            elif slug == "immunity_pardon" and phase == 1:
                val += 1.8
            elif slug == "clemency" and ((phase == 1 and my_clean_pacts) or (phase == 2 and player.empty_suit)):
                val += 1.6
            elif slug in {"blackmail_dossier", "coronation", "shadow_broker"}:
                val += 1.4 if player.archetype in {"BACKSTABBER", "CHAOS"} else 0.7
        elif slug in {"open_gallery", "audit_the_vault"} and self.black_file:
            val += 0.9 if player.archetype == "DIPLOMAT" else 0.2
        return val

    def _play_or_repeal(self, investigator: int, phase: int) -> None:
        first, second = self._draw_two()
        if self.rng.random() < 0.04 and self.rail:
            self.black_file.extend((first.id, second.id))
            if self.last_peeked_top2:
                self.peeked_black_file.update(cid for cid in (first.id, second.id) if cid in self.last_peeked_top2)
                self.last_peeked_top2.clear()
            repealed = self.rng.choice(self.rail)
            self.rail.remove(repealed)
            self._event("both_dispatches_burned_repeal", repealed=self._card(repealed.card_id).slug)
            return
        if self.players[investigator].archetype == "RANDOM":
            played, burned = self.rng.choice(((first, second), (second, first)))
        else:
            s1 = self._score_dispatch(investigator, first, phase)
            s2 = self._score_dispatch(investigator, second, phase)
            played, burned = (first, second) if s1 >= s2 else (second, first)
        cover_up_enabled = bool(self.ruleset.params.get("court", {}).get("selfish_cover_up_sealed_burn", False))
        self.last_burned_card = burned.id
        self.last_burn_was_cover_up = cover_up_enabled and played.selfish
        if self.last_burn_was_cover_up:
            self.sealed_black_file.append(burned.id)
            self._event("cover_up_burned", card=self._card(burned.id).slug, card_id=burned.id, played=played.slug)
        else:
            self.black_file.append(burned.id)
        if burned.id in self.last_peeked_top2:
            self.peeked_black_file.add(burned.id)
        self.last_peeked_top2.clear()
        self.discard.append(played.id)
        self._event("dispatch_burned", card=self._card(burned.id).slug, card_id=burned.id, sealed=self.last_burn_was_cover_up)

        # A receipt can expose both cards after the Investigator draws them.
        if any(r.betrayer == investigator and not r.burned and self.rng.random() < 0.20 for r in self.receipts):
            receipt = next(r for r in self.receipts if r.betrayer == investigator and not r.burned)
            self._use_receipt(receipt, "reveal")

        side = played.side(phase)
        self._event("dispatch_played", card=played.slug, card_id=played.id, kind=side.kind, phase_side=phase)
        if side.kind == "decree":
            self.rail.append(ActiveDecree(played.id, phase))
            if len(self.rail) > int(self.ruleset.param("court.precedent_rail_cap")):
                removed = self.rng.choice(self.rail)
                self.rail.remove(removed)
                self._event("decree_repealed_for_rail_cap", card=self._card(removed.card_id).slug)
        self._apply_card_effect(investigator, played, phase)
        # v3.3 (DL-0013): Spymaster audits post-draw during The Court (even cracking ★ Cover-Up burns!)
        self._maybe_spymaster_post_draw(investigator)

    def _apply_card_effect(self, investigator: int, card: Dispatch, phase: int) -> None:
        slug = card.slug
        if slug == "executive_privilege":
            if phase == 1:
                owned = [p for p in self.pacts if p.owner == investigator and p.state == "clean"]
                if owned:
                    pact = self.rng.choice(owned)
                    self._return_pact(pact)
                    self._event("seal_reclaimed", owner=investigator, holder=pact.holder)
            else:
                available = [r for r in self.receipts if r.betrayer == investigator and not r.burned]
                if available:
                    available[0].burned = True
                    self._event("receipt_erased", betrayer=investigator, receipt=available[0].id)
                else:
                    rivals = [c for c in self.living if c != investigator and self.players[c].clean_seals > 0]
                    if rivals:
                        victim = self.rng.choice(rivals)
                        self.players[victim].clean_seals -= 1
                        self.players[investigator].clean_seals += 1
                        self._event("executive_privilege_seal_stolen", investigator=investigator, target=victim)
        elif slug == "immunity_pardon":
            if phase == 1:
                if self._has_decree("immunity_pardon", phase=1):
                    self.pardons_next_round[investigator] = self.round + 1
            else:
                self.open_finale_votes = True
        elif slug == "blackmail_dossier":
            targets = list(self.living - {investigator})
            if phase == 1 and targets:
                target = self.rng.choice(targets)
                if self.players[target].clean_seals and self.rng.random() < 0.75:
                    self.players[target].clean_seals -= 1
                    self.players[investigator].clean_seals += 1
                    self._event("blackmail_seal_taken", target=target, investigator=investigator)
                else:
                    self.players[target].banned_from_slate_round = self.round + 1
                    self._event("blackmail_slate_ban", target=target)
            elif phase == 2:
                receipts = [r for r in self.receipts if r.betrayer == investigator and not r.burned]
                if receipts and self.rng.random() < 0.5:
                    receipts[0].burned = True
                    self._event("blackmail_receipt_stripped", betrayer=investigator, receipt=receipts[0].id)
                else:
                    parliament = sorted(self.dead)
                    if parliament:
                        target = self.rng.choice(parliament)
                        lean = self._preferred_vote(target, sorted(self.living)) if self.living else None
                        self._event("blackmail_finale_lean_peeked", target=target, investigator=investigator, lean=lean)
        elif slug == "coronation":
            if phase == 1:
                self.players[investigator].bonus_knife_uses += 1
            else:
                self.coronation_p2_waiver.add(investigator)
                self._event("coronation_royal_prerogative", investigator=investigator)
        elif slug == "shadow_broker":
            if phase == 1:
                possible = [
                    chair for chair in self.living
                    if chair != investigator
                    and not self.players[chair].used_power_round
                    and self.players[chair].minister_slug != "envoy"
                    and not (self.players[chair].minister_slug == "spymaster" and self.players[chair].used_power_game)
                ]
                if possible:
                    owner = self.rng.choice(possible)
                    self.players[owner].used_power_round = True
                    self._use_minister_power(owner, phase, broker_actor=investigator)
            else:
                if len(self.living) <= 3:
                    all_burns = self.black_file + self.sealed_black_file
                    if all_burns:
                        shred = self.rng.choice(all_burns)
                        if shred in self.sealed_black_file:
                            self.sealed_black_file.remove(shred)
                        elif shred in self.black_file:
                            self.black_file.remove(shred)
                        self._event("black_file_card_shredded", investigator=investigator, card_id=shred)
                else:
                    self.cancel_parliament_vote_next = True
        elif slug == "clemency":
            if phase == 2:
                if len(self.living) <= 3:
                    self.clemency_protected_chairs.add(investigator)
                    self._event("clemency_self_clean_slate", investigator=investigator)
                else:
                    self.perjury_blocked_this_round = True
                    self._event("clemency_perjury_blocked_round", investigator=investigator)
        elif slug == "iron_shield" and phase == 2:
            self.finale_tie_favor = self.rng.choice(sorted(self.living))
            self._event("finale_tiebreak_priority_granted", investigator=investigator, finalist=self.finale_tie_favor)
        elif slug == "sunshine_act":
            if phase == 1:
                self._event("living_ballots_opened")
            else:
                self._event("parliament_ballots_opened")
        elif slug == "gag_order":
            if phase == 1:
                self._event("whispers_disabled")
            else:
                self.public_audiences = True
                self.skip_finale_speeches = True
                self._event("audiences_public", skip_finale_speeches=True)
        elif slug == "silent_knife":
            self.silent_court = True
            self._event("silent_court_cut")
        elif slug == "open_gallery":
            all_burns = self.black_file + self.sealed_black_file
            if phase == 1 and all_burns:
                card_id = self.last_burned_card if (self.phase1_round == 1 and self.last_burned_card in all_burns) else self.rng.choice(all_burns)
                self.public_black_file.add(card_id)
                if card_id in self.sealed_black_file:
                    self._event("cover_up_exposed", source="open_gallery", card_id=card_id)
                self._event("black_file_card_revealed", card_id=card_id)
            elif phase == 2:
                for cid in self.sealed_black_file:
                    if cid not in self.public_black_file:
                        self._event("cover_up_exposed", source="open_gallery", card_id=cid)
                self.public_black_file.update(all_burns)
                self._event("black_file_revealed", cards=list(all_burns))
        elif slug == "austerity" and phase == 2:
            for chair in self.living:
                if self.players[chair].clean_seals:
                    self.players[chair].clean_seals -= 1
            self._event("austerity_seals_discarded", chairs=sorted(self.living))
        elif slug == "crown_of_thorns" and phase == 2:
            for pact in self.pacts:
                self._return_pact(pact)
            self._event("clean_pacts_voided")
        elif slug == "whistleblower":
            self._event("seal_holdings_revealed")
        elif slug == "audit_the_vault":
            all_burns = self.black_file + self.sealed_black_file
            if phase == 1 and all_burns:
                card_id = self.rng.choice(all_burns)
                self.public_black_file.add(card_id)
                if card_id in self.sealed_black_file:
                    self._event("cover_up_exposed", source="audit_the_vault", card_id=card_id)
                self._event("black_file_card_read", reader=self.speaker, card_id=card_id)
            elif phase == 2:
                for cid in self.sealed_black_file:
                    if cid not in self.public_black_file:
                        self._event("cover_up_exposed", source="audit_the_vault", card_id=cid)
                self.public_black_file.update(all_burns)
                self._event("black_file_read", reader=self.speaker, cards=list(all_burns))
        elif slug == "no_confidence" and phase == 1:
            if self.rail:
                self.rail.clear()
                self._event("all_decrees_repealed")
            else:
                self.forced_compulsory_slate_next = True
                self.next_first_call_override = self.rng.choice(sorted(self.living))
                self._event("no_confidence_empty_rail_compulsory_slate", next_first_call=self.next_first_call_override)
        elif slug == "no_confidence" and phase == 2:
            self._event("forced_collective_qa")
        elif slug in {"snap_purge_1", "snap_purge_2"} and phase == 1:
            if self.players_count >= 8:
                self.snap_pending = True
        elif slug in {"snap_purge_1", "snap_purge_2"} and phase == 2:
            if len(self.living) >= 4:
                self.snap_red_pending = True
                self._event("snap_purge_red_tribunal_scheduled", investigator=investigator)
            else:
                self.finale_qa_halved = True
                self._event("snap_purge_red_halved_qa", investigator=investigator)
        elif "TBD" in card.side(phase).text.upper():
            self._event("dead_dispatch_plays", card=slug, side=phase)
            self._event("unresolved_card_side_noop", card=slug, side=phase)

    def _begin_round(self, phase: int) -> None:
        self.round += 1
        if phase == 1:
            self.phase1_round += 1
        else:
            self.phase2_round += 1
        self.decrees_suspended_this_round.clear()
        self.prosecutor_targets.clear()
        self.prosecutor_lock_owner = None
        self.envoy_favors = None
        self.silent_court = False
        self.block_seal_this_court = False
        self.perjury_blocked_this_round = False
        self.last_burned_card = None
        self.last_burn_was_cover_up = False
        for player in self.players.values():
            player.used_power_round = False
        self._event("round_started", living=len(self.living), dead=len(self.dead))

    def _rotated(self, people: set[int], first: int) -> list[int]:
        circle = list(range(1, self.players_count + 1))
        start = circle.index(first)
        order = circle[start:] + circle[:start]
        return [chair for chair in order if chair in people]

    def _pick_next_first_call(self, after: int) -> int:
        circle = list(range(1, self.players_count + 1))
        start = circle.index(after)
        for offset in range(1, len(circle) + 1):
            chair = circle[(start + offset) % len(circle)]
            if chair in self.living:
                return chair
        raise RuntimeError("No Living chair remains for First-Call")

    def _eligible_phase1(self) -> set[int]:
        knife_eligible = {
            chair for chair in self.living
            if not self.players[chair].knife_used_phase1
            or self.players[chair].bonus_knife_uses > 0
        }
        eligible = {
            chair for chair in knife_eligible
            if self.players[chair].banned_from_slate_round != self.round
        }
        if knife_eligible and not eligible:
            # Blackmail's next-Slate ban must not lock the Phase-1 loop when
            # the target is the only remaining Knife-eligible chair.
            for chair in knife_eligible:
                self.players[chair].banned_from_slate_round = None
            eligible = knife_eligible
            self._event("blackmail_ban_expired_no_eligible_candidate", chairs=sorted(eligible))
        return eligible

    def _envoy_preballot(self, candidates: list[int], eligible: set[int]) -> list[int]:
        envoys = [c for c in self.living if self.players[c].minister_slug == "envoy" and not self.players[c].used_power_round]
        for owner in envoys:
            if self.rng.random() >= 0.15:
                continue
            self.players[owner].used_power_round = True
            replacements = eligible - set(candidates)
            replaceable = [c for c in candidates if c != owner]
            if len(candidates) == 3 and replacements and replaceable and self.rng.random() < 0.5:
                beneficiary = self.rng.choice(sorted(replacements))
                old = self.rng.choice(replaceable)
                candidates[candidates.index(old)] = beneficiary
                self._event("envoy_slate_swap", envoy=owner, beneficiary=beneficiary, removed=old, added=beneficiary)
                continue
            beneficiaries = sorted(set(candidates) - {owner})
            if not beneficiaries:
                other_living = sorted(self.living - {owner})
                if other_living:
                    beneficiary = self.rng.choice(other_living)
                    self.next_first_call_override = beneficiary
                    self._event("envoy_first_call_granted", envoy=owner, beneficiary=beneficiary)
                    self._event("minister_used_envoy", owner=owner)
                continue
            beneficiary = self.rng.choice(beneficiaries)
            if self.rng.random() < 0.45:
                self.next_first_call_override = beneficiary
                self._event("envoy_first_call_granted", envoy=owner, beneficiary=beneficiary)
            else:
                self.envoy_favors = beneficiary
                self._event("envoy_shield_tiebreak", envoy=owner, beneficiary=beneficiary, favored=self.envoy_favors)
            self._event("minister_used_envoy", owner=owner)
        return candidates

    def _choose_slate(self, eligible: set[int], *, forced: bool = False) -> list[int]:
        order = [c for c in self._rotated(self.living, self.first_call) if c in eligible]
        if forced:
            self._event("compulsory_slate", candidates=order)
            return order
        volunteers: list[int] = []
        for chair in order:
            player = self.players[chair]
            probability = {
                "RANDOM": 0.50,
                "PASSIVE_GOAT": 0.15 if player.empty_suit else 0.08,
                "CHECKED_OUT": 0.15,
                "BACKSTABBER": 0.80,
                "BLOC_ALLY": 0.70,
                "DIPLOMAT": 0.35 if not player.empty_suit else 0.65,
                "CHAOS": 0.55,
            }[player.archetype]
            if self.rng.random() < probability:
                volunteers.append(chair)
        if not volunteers:
            self._event("compulsory_slate", candidates=order)
            return order
        picked = volunteers[:3]
        if len(picked) == 1:
            self._event("unopposed_slate", candidate=picked[0])
        else:
            self._event("slate_declared", candidates=picked)
        return picked

    def _ballot_votes(self, candidates: list[int], *, phase1: bool) -> list[Vote]:
        pending_whip = list(self.whip_votes_next.items()) if phase1 else []
        if phase1:
            self.whip_votes_next.clear()
        if len(candidates) == 1:
            return []
        votes: list[Vote] = []
        for voter in sorted(self.living):
            legal = [c for c in candidates if c != voter]
            if legal:
                votes.append(Vote(voter, self._preferred_vote(voter, legal)))
        if phase1:
            for target, bonus in pending_whip:
                if target in self.living:
                    for _ in range(bonus):
                        legal = [c for c in candidates if c != target]
                        if legal:
                            votes.append(Vote(target, self._preferred_vote(target, legal), "whip"))
            for dead_chair in self.dead:
                player = self.players[dead_chair]
                ghost_probability = 0.0 if player.archetype == "CHECKED_OUT" else 0.38
                if player.ghost_available and self.rng.random() < ghost_probability:
                    votes.append(Vote(dead_chair, self._preferred_vote(dead_chair, candidates), "ghost"))
                    player.ghost_available = False
                    self._event("ghost_ballot_used", chair=dead_chair)
        return votes

    def _resolve_phase1(self, candidates: list[int], votes: list[Vote]):
        tally = Counter({c: 0 for c in candidates})
        tally.update(v.choice for v in votes)
        leaders = [c for c in candidates if tally[c] == max(tally.values())]
        cup: list[int] = []
        first_victim_slip = None
        first_victim_live_pick = None
        runoff_winner = None
        round1 = self.phase1_round == 1 and not self.dead
        if len(leaders) > 1:
            if round1:
                runoff = Counter({c: 0 for c in leaders})
                for voter in self.living:
                    legal = [c for c in leaders if c != voter]
                    if legal:
                        runoff[self._preferred_vote(voter, legal)] += 1
                top = max(runoff.values())
                tied = [c for c in leaders if runoff[c] == top]
                runoff_winner = min(tied, key=candidates.index)
                self._event("phase1_runoff", tied=leaders, winner=runoff_winner)
            else:
                cup = [self._preferred_vote(chair, leaders) for chair in self.dead]
                cup_tally = Counter({c: 0 for c in leaders})
                cup_tally.update(cup)
                cmx = max(cup_tally.values()) if cup_tally else 0
                c_leaders = [c for c in leaders if cup_tally[c] == cmx]
                if self.first_victim is not None:
                    first_victim_slip = cup[self.dead.index(self.first_victim)]
                    if first_victim_slip not in c_leaders:
                        first_victim_live_pick = self._preferred_vote(self.first_victim, c_leaders)
                        self._event("first_victim_live_tiebreak_pick", tied=c_leaders, pick=first_victim_live_pick)
        return resolve_phase1_ballot(
            candidates,
            votes,
            self_vote_allowed=self.ruleset.param("ballot.phase1_self_vote_allowed"),
            tiebreak_cup=cup,
            first_victim_slip=first_victim_slip,
            first_victim_live_pick=first_victim_live_pick,
            round1=round1,
            runoff_winner=runoff_winner,
            austerity=self._has_decree("austerity"),
            iron_shield=self._has_decree("iron_shield"),
            envoy_favors=self.envoy_favors,
        )

    def _use_minister_power(self, owner: int, phase: int, *, broker_actor: int | None = None) -> None:
        player = self.players[owner]
        actor = owner if broker_actor is None else broker_actor
        if broker_actor is None and (player.used_power_round or owner not in self.living):
            return
        possible_beneficiaries = sorted(
            (self.living - {owner}) | {broker_actor}
            if broker_actor is not None
            else self.living - {owner}
        )
        if not possible_beneficiaries:
            return
        beneficiary = self.rng.choice(possible_beneficiaries)
        slug = player.minister_slug
        if slug == "whip":
            if phase == 1:
                self.whip_votes_next[beneficiary] = self.whip_votes_next.get(beneficiary, 0) + 1
            else:
                self._event("whip_phase2_audience_extended", owner=owner, beneficiary=beneficiary)
        elif slug == "spymaster":
            if player.used_power_game:
                return
            player.used_power_game = True
            if self.last_burned_card is not None:
                self.peeked_black_file.add(self.last_burned_card)
                if self.last_burn_was_cover_up:
                    self._event("cover_up_exposed", source="spymaster", owner=owner, beneficiary=beneficiary, card_id=self.last_burned_card)
                self._event("spymaster_peek", owner=owner, beneficiary=beneficiary, cards=[self.last_burned_card])
            else:
                peek = list(reversed(self.deck[-2:])) if len(self.deck) >= 2 else list(reversed(self.deck))
                self.last_peeked_top2.update(peek)
                self._event("spymaster_peek", owner=owner, beneficiary=beneficiary, cards=peek)
        elif slug == "censor":
            active = [d for d in self.rail]
            if active and self.rng.random() < 0.40:
                suspended = self.rng.choice(active)
                self.decrees_suspended_this_round.add(suspended.card_id)
                self._event("decree_suspended", owner=owner, beneficiary=beneficiary, card=self._card(suspended.card_id).slug)
            elif self.rng.random() < 0.55:
                self.block_seal_this_court = True
                self._event("censor_seal_blocked", owner=owner, beneficiary=beneficiary)
            else:
                self._event("player_muted", owner=owner, beneficiary=beneficiary)
        elif slug == "envoy":
            if phase == 1:
                self.next_first_call_override = beneficiary
                self._event("envoy_first_call_granted", envoy=owner, beneficiary=beneficiary)
            else:
                self._event("envoy_last_audience_granted", envoy=owner, beneficiary=beneficiary)
        elif slug == "prosecutor":
            if broker_actor is not None:
                beneficiary = broker_actor
                self.prosecutor_lock_owner = owner
            self._event("prosecutor_binding_lock", owner=owner, beneficiary=beneficiary)
        elif slug == "chancellor":
            if self.rail:
                decree = self.rng.choice(self.rail)
                self.rail.remove(decree)
                self._event("decree_repealed", owner=owner, beneficiary=beneficiary, card=self._card(decree.card_id).slug)
        elif slug == "herald":
            self._event("court_timer_changed", owner=owner, beneficiary=beneficiary, change=self.rng.choice(("plus_60", "end_early")))
        elif slug == "treasurer":
            self.players[beneficiary].clean_seals += 1
            self._event("seal_minted", owner=owner, beneficiary=beneficiary)
        elif slug == "arbitrator":
            self.players[beneficiary].gavel_bonus_votes += 1
            self._event("gavel_vote_bonus_granted", owner=owner, beneficiary=beneficiary)
        elif slug == "steward":
            self._event("provisional_steward_power_unmodeled", owner=owner, beneficiary=beneficiary)
        player.used_power_round = True
        self._event(f"minister_used_{slug}", owner=owner, actor=actor, beneficiary=beneficiary)
        self._event("minister_power_used", owner=owner, actor=actor, minister=slug, beneficiary=beneficiary)

    def _maybe_use_powers(self, phase: int) -> None:
        for owner in sorted(self.living):
            if self.players[owner].used_power_round or self.rng.random() >= 0.16:
                continue
            slug = self.players[owner].minister_slug
            if slug == "spymaster":
                continue
            if slug == "envoy" and phase == 1:
                continue
            if slug == "prosecutor":
                continue
            self._use_minister_power(owner, phase)

    def _maybe_spymaster_post_draw(self, investigator: int) -> None:
        for owner in sorted(self.living):
            player = self.players[owner]
            if player.minister_slug != "spymaster" or player.used_power_round or player.used_power_game:
                continue
            if self.last_burned_card is None:
                continue
            prob = 0.45 if self.last_burn_was_cover_up else 0.22
            if self.rng.random() >= prob:
                continue
            beneficiaries = sorted(self.living - {owner})
            if not beneficiaries:
                continue
            beneficiary = self.rng.choice(beneficiaries)
            player.used_power_round = True
            player.used_power_game = True
            self.peeked_black_file.add(self.last_burned_card)
            if self.last_burn_was_cover_up:
                self._event("cover_up_exposed", source="spymaster", owner=owner, beneficiary=beneficiary, card_id=self.last_burned_card)
            self._event("spymaster_peek", owner=owner, beneficiary=beneficiary, cards=[self.last_burned_card])
            self._event("minister_used_spymaster", owner=owner, actor=owner, beneficiary=beneficiary)
            self._event("minister_power_used", owner=owner, actor=owner, minister="spymaster", beneficiary=beneficiary)

    def _maybe_make_pact(self, investigator: int, phase: int) -> None:
        if self.block_seal_this_court:
            return
        # Negotiation remains live in the Red Court; promises are made less
        # often there because fewer future Cuts remain before the Finale.
        phase_scale = 1.0 if phase == 1 else 0.55
        pact_probability = {
            "RANDOM": 0.12,
            "DIPLOMAT": 0.35,
            "BACKSTABBER": 0.55,
            "PASSIVE_GOAT": 0.04,
            "CHECKED_OUT": 0.0,
            "BLOC_ALLY": 0.25,
            "CHAOS": 0.30,
        }[self.players[investigator].archetype]
        if self.rng.random() >= pact_probability * phase_scale:
            return
        others = sorted(self.living - {investigator})
        if not others:
            return
        can_give = self.players[investigator].clean_seals > 0
        can_receive = not self._has_decree("crown_of_thorns") and any(self.players[c].clean_seals for c in others)
        if not can_give and not can_receive:
            return
        receive = can_receive and (not can_give or self.rng.random() < 0.5)
        if receive:
            owner = self.rng.choice([c for c in others if self.players[c].clean_seals])
            holder = investigator
            protected = self.rng.choice([c for c in self.living if c != owner])
        else:
            owner = investigator
            holder = self.rng.choice(others)
            protected = holder
        self.players[owner].clean_seals -= 1
        # Half of pacts bind through next round so multi-round promises & Executive Privilege are live.
        expires = self.round + (1 if (phase == 1 and self.rng.random() < 0.50) else 0)
        self.pacts.append(Pact(owner, holder, protected, self.round, expires_round=expires))
        self._event("pact_seal_given", owner=owner, holder=holder, protected=protected, expires_round=expires)

    def _gavel_call(self, cut: int) -> None:
        active_pacts = [p for p in self.pacts if p.state == "clean"]
        for pact in active_pacts:
            broken = cut == pact.protected_chair and self.last_investigator == pact.owner
            expired = pact.expires_round <= self.round
            if not broken:
                if expired:
                    self._return_pact(pact)
                continue
            if self._has_decree("clemency") or self.perjury_blocked_this_round:
                self._return_pact(pact)
                continue
            holder = self.players[pact.holder]
            accusation_probability = {
                "RANDOM": 0.75,
                "DIPLOMAT": 0.80,
                "BACKSTABBER": 0.85,
                "PASSIVE_GOAT": 0.60,
                "CHECKED_OUT": 0.10,
                "BLOC_ALLY": 0.80,
                "CHAOS": 0.70,
            }[holder.archetype]
            if self.rng.random() >= accusation_probability:
                self._event("perjury_not_accused", betrayer=pact.owner, holder=pact.holder)
                continue
            jurors = [c for c in self.players if c not in {pact.owner, pact.holder}]
            guilty = 0
            total = 0
            for juror in jurors:
                jurer = self.players[juror]
                conviction_probability = 0.75
                if pact.owner in jurer.allies:
                    conviction_probability = 0.35
                if pact.owner in jurer.betrayed_by:
                    conviction_probability = 0.95
                ballot = self.rng.random() < conviction_probability
                votes = 1 + self.players[juror].gavel_bonus_votes
                guilty += votes if ballot else 0
                total += votes
                self.players[juror].gavel_bonus_votes = 0
            conviction = guilty * 2 > total or (guilty * 2 == total and self.speaker is not None and self.rng.random() < 0.5)
            self._event("perjury_trial", betrayer=pact.owner, holder=pact.holder, guilty=conviction)
            if conviction:
                self._break_pact(pact)
                self.counts["perjury_events"] += 1
            else:
                self._return_pact(pact)

    def _cut_threat(self, investigator: int, target: int) -> float:
        actor = self.players[investigator]
        victim = self.players[target]
        if target in actor.allies:
            return -100.0
        value = 0.0
        if target in actor.betrayed_by:
            value += 3.0
        spared = any(
            pact.owner == investigator and pact.protected_chair == target and pact.state == "clean"
            for pact in self.pacts
        )
        if spared:
            value += {"BACKSTABBER": -0.4, "DIPLOMAT": -50.0}.get(actor.archetype, -2.5)
        if not victim.empty_suit:
            value += 0.8
        if victim.archetype == "PASSIVE_GOAT":
            value -= 1.2
        if actor.archetype == "CHAOS":
            value += self.rng.uniform(-3.0, 3.0)
        elif actor.archetype != "RANDOM":
            value -= actor.trust.get(target, 0.0) * 0.5
            value += self.rng.uniform(-0.8, 0.8)
        else:
            value += self.rng.random()
        return value

    def _cut(self, investigator: int, ballot_shields: set[int] | None = None) -> int:
        shields = set(ballot_shields or ())
        self.last_shields = shields
        shield_receipts = [r for r in self.receipts if not r.burned and r.betrayer in shields]
        if shield_receipts and self.rng.random() < 0.12:
            self._use_receipt(self.rng.choice(shield_receipts), "shield")
        for receipt in list(self.receipts):
            if receipt.burned or receipt.betrayer != investigator or receipt in shield_receipts:
                continue
            if self.rng.random() < 0.12:
                option = "shield" if investigator in shields else self.rng.choice(("veto", "reveal"))
                self._use_receipt(receipt, option)
                break
        regular = self.rng.choice(sorted(shields)) if shields else None
        extras = shields - ({regular} if regular is not None else set())
        pardoned = {
            chair for chair, effective_round in self.pardons_next_round.items()
            if effective_round == self.round and self._has_decree("immunity_pardon", phase=1)
        }
        cut_options = legal_cut_targets(
            self.living,
            investigator,
            shield=regular,
            extra_shields=extras,
            pardoned=pardoned,
        )
        targets = sorted(cut_options.targets)
        prosecutors = [
            c for c in self.living
            if self.players[c].minister_slug == "prosecutor" and not self.players[c].used_power_round
        ]
        prosecutor = self.prosecutor_lock_owner
        if prosecutor is None and prosecutors and len(targets) >= 2 and self.rng.random() < 0.22:
            eligible_prosecutors = [chair for chair in prosecutors if chair != investigator]
            if eligible_prosecutors:
                prosecutor = self.rng.choice(eligible_prosecutors)
        if prosecutor is not None:
            self.prosecutor_lock_owner = None
            if len(targets) > 2:
                self.players[prosecutor].used_power_round = True
                self.prosecutor_targets = set(self.rng.sample(targets, 2))
                self._event(
                    "prosecutor_targets_named", owner=prosecutor,
                    beneficiary=investigator, targets=sorted(self.prosecutor_targets),
                )
                self._event("minister_used_prosecutor", owner=prosecutor, actor=prosecutor, beneficiary=investigator)
                self._event(
                    "minister_power_used", owner=prosecutor, actor=prosecutor,
                    minister="prosecutor", beneficiary=investigator,
                )
                targets = sorted(self.prosecutor_targets)
            elif len(targets) == 2:
                # v3.3 (DL-0012): 2-target fallback — Investigator must reveal burned card OR lock final target at 60s left!
                self.players[prosecutor].used_power_round = True
                if self.last_burned_card is not None and self.rng.random() < 0.50:
                    self.public_black_file.add(self.last_burned_card)
                    if self.last_burn_was_cover_up:
                        self._event("cover_up_exposed", source="prosecutor_fallback", owner=prosecutor, card_id=self.last_burned_card)
                    self._event("prosecutor_forced_burn_reveal", owner=prosecutor, investigator=investigator, card_id=self.last_burned_card)
                else:
                    locked = self.rng.choice(targets)
                    targets = [locked]
                    self._event("prosecutor_forced_early_lock", owner=prosecutor, investigator=investigator, target=locked)
                self._event("minister_used_prosecutor", owner=prosecutor, actor=prosecutor, beneficiary=investigator)
                self._event(
                    "minister_power_used", owner=prosecutor, actor=prosecutor,
                    minister="prosecutor", beneficiary=investigator,
                )
            else:
                self._event("prosecutor_lock_unavailable", owner=prosecutor, investigator=investigator)
        if self.players[investigator].archetype in {"RANDOM", "PASSIVE_GOAT", "CHECKED_OUT"}:
            target = self.rng.choice(targets)
        else:
            target = max(targets, key=lambda chair: self._cut_threat(investigator, chair))
        self.living.remove(target)
        self.dead.append(target)
        self.players[target].ghost_available = True
        self.players[target].killed_by = investigator
        self.players[investigator].empty_suit = False
        for shield_holder in shields:
            self.players[shield_holder].empty_suit = False
        self._event("cut", investigator=investigator, target=target, shields=sorted(shields), yielded=list(cut_options.yielded))
        self._event("black_file_read_by_cut", reader=target, cards=list(self.black_file))
        if self.first_victim is None:
            self.first_victim = target
            self.speaker = target
            self._event("speaker_named", chair=target)
        self.last_investigator = investigator
        self._gavel_call(target)
        for chair in pardoned:
            self.pardons_next_round.pop(chair, None)
        return target

    def _forced_snap_purge(self) -> int | None:
        if not self.snap_pending:
            return None
        self.snap_pending = False
        if len(self.living) < 3:
            self._event("snap_purge_skipped_after_flip")
            return None
        eligible = self._eligible_phase1()
        if not eligible:
            # A Snap Purge can land on the same Cut that triggers The Flip,
            # after all remaining chairs have already held the Phase-1 Knife.
            # Preserve the once-per-chair cap and skip its impossible ballot.
            self._event("snap_purge_skipped_no_knife_candidate")
            return None
        candidates = self._choose_slate(eligible, forced=True)
        votes = self._ballot_votes(candidates, phase1=True)
        result = self._resolve_phase1(candidates, votes)
        investigator = result.knife
        ballot_event: dict[str, Any] = {
            "knife": investigator, "shields": sorted(result.shields),
            "tally": dict(result.tally), "decided_by": result.decided_by,
            "open": self._has_decree("sunshine_act", phase=1), "snap_purge": True,
        }
        if ballot_event["open"]:
            ballot_event["votes"] = [
                {"voter": vote.voter, "choice": vote.choice, "source": vote.source}
                for vote in votes
            ]
        self._event("phase1_ballot", **ballot_event)
        self.players[investigator].knife_used_phase1 = True
        self.players[investigator].bonus_knife_uses = max(0, self.players[investigator].bonus_knife_uses - 1)
        target = self._cut(investigator, set(result.shields))
        self.previous_investigator = investigator
        self._event("snap_purge_cut", investigator=investigator, target=target)
        return target

    def _phase1_turn(self) -> None:
        self._begin_round(1)
        eligible = self._eligible_phase1()
        if not eligible:
            raise RuntimeError("No Phase-1 Knife-eligible Living Chair")
        forced = self.forced_compulsory_slate_next
        self.forced_compulsory_slate_next = False
        candidates = self._choose_slate(eligible, forced=forced)
        candidates = self._envoy_preballot(candidates, eligible)
        votes = self._ballot_votes(candidates, phase1=True)
        result = self._resolve_phase1(candidates, votes)
        investigator = result.knife
        self.players[investigator].knife_used_phase1 = True
        self.players[investigator].bonus_knife_uses = max(0, self.players[investigator].bonus_knife_uses - 1)
        self.players[investigator].empty_suit = False
        ballot_event: dict[str, Any] = {
            "knife": investigator, "shields": sorted(result.shields),
            "tally": dict(result.tally), "decided_by": result.decided_by,
            "open": self._has_decree("sunshine_act", phase=1),
        }
        if ballot_event["open"]:
            ballot_event["votes"] = [
                {"voter": vote.voter, "choice": vote.choice, "source": vote.source}
                for vote in votes
            ]
        self._event("phase1_ballot", **ballot_event)
        self._play_or_repeal(investigator, 1)
        if not self.silent_court:
            self._maybe_use_powers(1)
            self._maybe_make_pact(investigator, 1)
        self._cut(investigator, set(result.shields))
        self.previous_investigator = investigator
        self._forced_snap_purge()
        if self.next_first_call_override in self.living:
            self.first_call = self.next_first_call_override
        else:
            self.first_call = self._pick_next_first_call(self.first_call)
        self.next_first_call_override = None
        self.board_red = should_flip(
            len(self.living), len(self.dead),
            dead_ge_living=self.ruleset.param("flip.dead_ge_living"),
            living_at_or_below=self.ruleset.param("flip.living_at_or_below"),
        )
        if self.board_red:
            self._event("board_flipped", living=len(self.living), dead=len(self.dead))

    def _receipt_veto(self, candidates: list[int]) -> None:
        for chair in self.phase2_veto_next:
            if chair in candidates:
                if len(candidates) > 1:
                    candidates.remove(chair)
                    self._event("phase2_knife_veto", betrayer=chair)
                else:
                    self._event("phase2_veto_blocked_no_alternative", betrayer=chair)
        self.phase2_veto_next.clear()
        for receipt in self.receipts:
            if receipt.burned or receipt.betrayer not in candidates or len(candidates) <= 1:
                continue
            if self.rng.random() < 0.10:
                receipt.burned = True
                candidates.remove(receipt.betrayer)
                self._event("broken_receipt_burned", receipt=receipt.id, option="veto", betrayer=receipt.betrayer)
                self._event("phase2_knife_veto", betrayer=receipt.betrayer)
                break

    def _phase2_turn(self, *, emergency: bool = False) -> None:
        self._begin_round(2)
        excluded = (
            {self.previous_investigator}
            if self.previous_investigator in self.living and self.previous_investigator not in self.coronation_p2_waiver
            else set()
        )
        self.coronation_p2_waiver.clear()
        candidates = sorted(self.living - excluded)
        self._receipt_veto(candidates)
        if not candidates:
            raise RuntimeError("Phase 2 has no candidate after the previous-Investigator rule")
        voters = list(self.dead)
        cancelled = 0
        if self.cancel_parliament_vote_next and voters:
            cancelled_voter = voters.pop(self.rng.randrange(len(voters)))
            cancelled = 1
            self.cancel_parliament_vote_next = False
            self._event("parliament_vote_cancelled", voter=cancelled_voter)
        votes = [self._preferred_vote(voter, candidates) for voter in voters]
        tally = Counter({c: 0 for c in candidates})
        tally.update(votes)
        leaders = [c for c in candidates if tally[c] == max(tally.values())]
        previous_pick = None
        runoff = None
        first_pick = None
        if len(leaders) > 1:
            self._event("phase2_tie", tied=leaders)
            if len(self.dead) == 2 and len(leaders) == 2 and max(tally.values()) == 1 and cancelled == 0:
                previous_pick = self._preferred_vote(self.previous_investigator, leaders)
            else:
                runoff_tally = Counter({c: 0 for c in leaders})
                runoff_tally.update(self._preferred_vote(voter, leaders) for voter in voters)
                runoff_leaders = [c for c in leaders if runoff_tally[c] == max(runoff_tally.values())]
                if len(runoff_leaders) == 1:
                    runoff = runoff_leaders[0]
                else:
                    if self.tie_breaker_override is not None:
                        first_pick = self._preferred_vote(self.tie_breaker_override, runoff_leaders)
                        self._event("coronation_tiebreaker_used", appointed=self.tie_breaker_override, pick=first_pick)
                    elif self.first_victim is not None:
                        first_pick = self._preferred_vote(self.first_victim, runoff_leaders)
                    else:
                        first_pick = self.rng.choice(runoff_leaders)
        result = resolve_phase2_ballot(
            candidates,
            votes,
            dead_count=len(self.dead),
            cancelled_votes=cancelled,
            previous_investigator_pick=previous_pick,
            runoff_winner=runoff,
            first_victim_pick=first_pick,
        )
        # Coronation appoints a breaker for the next Phase-2 tie only. It
        # expires when that election resolves, whether or not a tie occurred.
        self.tie_breaker_override = None
        investigator = result.knife
        self.players[investigator].empty_suit = False
        self.public_audiences = self._has_decree("gag_order", phase=2)
        ballot_event: dict[str, Any] = {
            "knife": investigator, "tally": dict(result.tally),
            "decided_by": result.decided_by,
            "open": self._has_decree("sunshine_act", phase=2),
        }
        if ballot_event["open"]:
            ballot_event["votes"] = [
                {"voter": voter, "choice": choice}
                for voter, choice in zip(voters, votes)
            ]
        self._event("phase2_ballot", **ballot_event)
        if not emergency:
            self._play_or_repeal(investigator, 2)
            if not self.silent_court:
                self._maybe_use_powers(2)
                self._maybe_make_pact(investigator, 2)
        cut = self._cut(investigator)
        self.previous_investigator = investigator
        self._event("phase2_cut_complete", target=cut, emergency=emergency)
        if self.snap_red_pending:
            self.snap_red_pending = False
            if len(self.living) > 2:
                self._phase2_turn(emergency=True)

    def _finale(self) -> dict[str, Any]:
        finalists = sorted(self.living)
        if len(finalists) != 2:
            raise RuntimeError(f"Finale needs two Living Chairs, found {finalists}")
        def finale_vote(voter: int) -> int:
            player = self.players[voter]
            if player.archetype in {"RANDOM", "PASSIVE_GOAT", "CHECKED_OUT", "CHAOS"}:
                return self.rng.choice(finalists)

            def score(finalist: int) -> float:
                value = player.trust.get(finalist, 0.0)
                if finalist in player.allies:
                    value += 5.0
                if finalist in player.betrayed_by:
                    value -= 5.0
                j_style = self.jury_style
                if j_style == "mixed":
                    j_style = "strategic" if ((voter * 37) % 100) < 50 else "bitter"
                receipts_on_finalist = sum(
                    1 for receipt in self.receipts
                    if receipt.betrayer == finalist and not receipt.burned
                )
                if j_style == "strategic":
                    if not self.players[finalist].empty_suit:
                        value += 1.6
                    if self.players[finalist].archetype == "PASSIVE_GOAT":
                        value -= 1.8
                    if player.killed_by == finalist:
                        value -= 0.4
                    value -= receipts_on_finalist * 0.8
                else:
                    if player.killed_by == finalist:
                        value -= 5.0
                    if self.players[finalist].archetype == "PASSIVE_GOAT":
                        value += 0.5
                    value -= receipts_on_finalist * (3.5 if player.archetype == "BACKSTABBER" else 1.5)
                return value + self.rng.uniform(-0.8, 0.8)

            return max(finalists, key=score)

        votes: list[int] = []
        fv_actual_vote: int | None = None
        for chair in self.dead:
            choice = finale_vote(chair)
            votes.append(choice)
            if chair == self.first_victim:
                fv_actual_vote = choice
        receipts: Counter[int] = Counter(
            r.betrayer for r in self.receipts
            if not r.burned and r.betrayer in finalists and r.betrayer not in self.clemency_protected_chairs
        )
        empty = set() if self.waive_empty_suit else {
            chair for chair in finalists
            if self.players[chair].empty_suit and chair not in self.clemency_protected_chairs
        }
        if self.finale_tie_favor in finalists:
            fv_pick = self.finale_tie_favor
        elif fv_actual_vote in finalists:
            fv_pick = fv_actual_vote
        else:
            fv_pick = self.rng.choice(finalists)
        self.finale_result = score_finale(
            finalists,
            votes,
            empty_suit=empty,
            broken_receipts=receipts,
            first_victim_pick=fv_pick,
            empty_suit_penalty=self.ruleset.param("finale.empty_suit_penalty"),
            broken_receipt_penalty=self.ruleset.param("finale.broken_receipt_penalty"),
            broken_receipt_penalty_stacks=self.ruleset.param("finale.broken_receipt_penalty_stacks"),
        )
        if self.finale_result.decided_by == "first_victim" and self.finale_tie_favor in finalists:
            self._event("finale_tiebreak_priority_used", finalist=self.finale_tie_favor)
        finale_event: dict[str, Any] = {
            "finalists": finalists, "winner": self.finale_result.winner,
            "raw": dict(self.finale_result.raw), "adjusted": dict(self.finale_result.adjusted),
            "open": self._has_decree("sunshine_act", phase=2) or self.open_finale_votes,
        }
        if finale_event["open"]:
            finale_event["votes"] = [
                {"voter": voter, "choice": choice}
                for voter, choice in zip(self.dead, votes)
            ]
        self._event("finale", **finale_event)
        unique_burns = set(self.black_file) | set(self.sealed_black_file)
        unique_exposed = (self.public_black_file | self.peeked_black_file) & unique_burns
        return {
            "model": "policy_v3_council",
            "rules_version": self.ruleset.version,
            "mode": self.ruleset.mode_for(self.players_count).id,
            "players": self.players_count,
            "seed": self.seed,
            "policy": self.policy,
            "jury_style": self.jury_style,
            "archetypes": {chair: player.archetype for chair, player in self.players.items()},
            "winner": self.finale_result.winner,
            "finalists": finalists,
            "first_victim": self.first_victim,
            "rounds": {"phase1": self.phase1_round, "phase2": self.phase2_round, "total": self.round},
            "black_file_unique_burns": len(unique_burns),
            "black_file_unique_exposed": len(unique_exposed),
            "black_file_unique_exposure_rate": (len(unique_exposed) / len(unique_burns)) if unique_burns else 0.0,
            "event_counts": dict(sorted(self.counts.items())),
            "receipts_created": sum(1 for r in self.receipts),
            "receipts_unburned": sum(1 for r in self.receipts if not r.burned),
            "trace": self.events,
            "policy_limits": [
                "random uses uniform legal choices; archetype_mix uses hand-tuned heuristics inspired by the archived simulator.",
                "Optional powers, card choices, pacts, accusations, and receipt uses are policy-driven approximations.",
                "Neither policy establishes human strategy, balance, fun, or teachability.",
            ],
        }

    def run(self) -> dict[str, Any]:
        while not self.board_red:
            self._phase1_turn()
            if self.round > self.players_count * 3:
                raise RuntimeError("Phase 1 exceeded the safety bound")
        while len(self.living) > 2:
            self._phase2_turn()
            if self.round > self.players_count * 3:
                raise RuntimeError("Phase 2 exceeded the safety bound")
        return self._finale()


def simulate_council_game(
    players: int,
    *,
    seed: int | None = None,
    ruleset: Ruleset | None = None,
    policy: str = "random",
    archetypes: list[str] | None = None,
    jury_style: str = "mixed",
) -> dict[str, Any]:
    return RandomCouncilGame(
        players,
        seed=seed,
        ruleset=ruleset,
        policy=policy,
        archetypes=archetypes,
        jury_style=jury_style,
    ).run()
