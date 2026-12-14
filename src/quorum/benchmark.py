"""Unified Gate-2 A/B simulation benchmark across the 2–20+ QUORUM Identity Gradient.

Runs deterministic, seeded regression and A/B ablation checks across:
  - 2p Shadow Duel (20,000 games SMART vs SMART symmetry & fallback check)
  - 3p & 4p Double Life (5,000 games each: v3.2 baseline vs v3.4 Succession > Shield,
    per_player vs per_chair Finale tiebreak rate, and FV fairness)
  - 5p, 7p, 8p, 10p Council (1,000 games each: zero dead Dispatches, Chair #1–#5
    activations, unified Black File + Censor Redact + Spymaster public flip, and
    paired-seed A/B for Knife-only Empty Suit clearance vs PASSIVE_GOAT)
  - 20p Multi-House Republic (500 games: Two 10-Seat Houses merging at 8 over 12 days)

All outputs are strictly ``sim`` evidence (heuristic policy models, never human playtests).
"""

from __future__ import annotations

import copy
from typing import Any

from quorum.data import Ruleset, load_ruleset
from quorum.double_life import simulate_double_life
from quorum.republic import simulate_republic
from quorum.shadow_duel import simulate_shadow_duel
from quorum.simulation import simulate_council


def _with_shield_clears_empty_suit(rs: Ruleset) -> Ruleset:
    """Return a shallow Ruleset copy with legacy v3.3 Shield-clears-Empty-Suit enabled for A/B."""
    params = copy.deepcopy(rs.params)
    params.setdefault("finale", {})["empty_suit_cleared_by_shield"] = True
    return Ruleset(
        version=rs.version,
        ministers=rs.ministers,
        dispatches=rs.dispatches,
        modes=rs.modes,
        params=params,
    )


def run_benchmark(
    *,
    seed: int = 20261213,
    ruleset: Ruleset | None = None,
    quick: bool = False,
) -> dict[str, Any]:
    """Execute the full Gate-2 A/B benchmark and return structured metrics + pass/fail checks."""
    rs = ruleset or load_ruleset()
    g_duel = 4_000 if quick else 20_000
    g_dl = 1_000 if quick else 5_000
    g_council = 250 if quick else 1_000
    g_rep = 150 if quick else 500

    # 1. 2p Shadow Duel regression
    duel = simulate_shadow_duel(games=g_duel, seed=seed, p0_policy="SMART", p1_policy="SMART", ruleset=rs)

    # 2. 3p & 4p Double Life A/B: v3.2 baseline vs v3.4 (per_player Finale + Succession > Shield)
    dl3_v32 = simulate_double_life(
        3, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=False, forbid_all_owned_chairs=False,
        shadow_power_seal_cost=1, parliament_vote_mode="per_chair", finale_tiebreak="clean_seals_then_fv",
    )
    dl3_per_chair = simulate_double_life(
        3, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=True, forbid_all_owned_chairs=True,
        shadow_power_seal_cost=0, parliament_vote_mode="per_chair", finale_tiebreak="activity_then_fv",
    )
    dl3_v34 = simulate_double_life(
        3, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=True, forbid_all_owned_chairs=True,
        shadow_power_seal_cost=0, parliament_vote_mode="per_player", finale_tiebreak="activity_then_fv",
    )
    dl4_v32 = simulate_double_life(
        4, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=False, forbid_all_owned_chairs=False,
        shadow_power_seal_cost=1, parliament_vote_mode="per_chair", finale_tiebreak="first_victim",
    )
    dl4_v34 = simulate_double_life(
        4, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=True, forbid_all_owned_chairs=True,
        shadow_power_seal_cost=0, parliament_vote_mode="per_player", finale_tiebreak="first_victim",
    )

    # 3. 5p, 7p, 8p, 10p Council sweep + paired-seed A/B for Knife-only Empty Suit
    council: dict[int, dict[str, Any]] = {}
    for n in (5, 7, 8, 10):
        council[n] = simulate_council(
            n, games=g_council, seed=seed, policy="archetype_mix", jury_style="mixed", ruleset=rs
        )
    council_5p_shield_es = simulate_council(
        5, games=g_council, seed=seed, policy="archetype_mix", jury_style="mixed",
        ruleset=_with_shield_clears_empty_suit(rs),
    )

    # 4. 20p Multi-House Republic regression
    rep20 = simulate_republic(20, games=g_rep, seed=seed, policy="archetype_mix", ruleset=rs)

    # Hard KPI Pass/Fail checks
    c5_events = council[5]["event_counts"]
    chair_activations_5p = {
        slug: c5_events.get(f"minister_used_{slug}", 0)
        for slug in ("whip", "spymaster", "censor", "envoy", "prosecutor")
    }
    total_dead_dispatches = (
        dl3_v34["dead_dispatch_plays"]
        + dl4_v34["dead_dispatch_plays"]
        + sum(council[n]["event_counts"].get("dead_dispatch_plays", 0) for n in (5, 7, 8, 10))
    )
    censor_redacts_5p = c5_events.get("censor_redacted_burn", 0)
    spymaster_flips_5p = c5_events.get("black_file_public_flip_by_spymaster", 0)
    flip_opens_5p = c5_events.get("black_file_opened_at_flip", 0)
    seals_expired_5p = c5_events.get("phase1_seals_expired_at_flip", 0)
    v33_ev = council_5p_shield_es["event_counts"]
    nk_win_v33 = v33_ev.get("non_knife_winners", 0) / g_council
    nk_win_v34 = c5_events.get("non_knife_winners", 0) / g_council
    nk_pen_v33 = v33_ev.get("non_knife_es_penalized", 0) / max(1, v33_ev.get("non_knife_finalists", 1))
    nk_pen_v34 = c5_events.get("non_knife_es_penalized", 0) / max(1, c5_events.get("non_knife_finalists", 1))

    checks: list[dict[str, Any]] = [
        {
            "id": "shadow_duel_symmetry",
            "ok": 0.47 <= duel["p0_win_rate"] <= 0.53 and duel["decided_by"].get("second_player_fallback", 0) == 0,
            "detail": f"2p SMART P0={duel['p0_win_rate']:.4f}, fallback={duel['decided_by'].get('second_player_fallback', 0)}",
        },
        {
            "id": "double_life_3p_zero_early_double_elims",
            "ok": dl3_v34["early_double_elim_rate"] == 0.0 and dl3_v34["succession_fallback_rate"] == 0.0 and dl3_v34["coup_rate"] == 0.0,
            "detail": (
                f"3p early_de v3.2={dl3_v32['early_double_elim_rate']:.3f} -> "
                f"v3.4={dl3_v34['early_double_elim_rate']:.3f} (coup={dl3_v34['coup_rate']:.3f})"
            ),
        },
        {
            "id": "double_life_4p_zero_early_double_elims",
            "ok": dl4_v34["early_double_elim_rate"] == 0.0 and dl4_v34["succession_fallback_rate"] == 0.0 and dl4_v34["coup_rate"] == 0.0,
            "detail": (
                f"4p early_de v3.2={dl4_v32['early_double_elim_rate']:.3f} -> "
                f"v3.4={dl4_v34['early_double_elim_rate']:.3f} (coup={dl4_v34['coup_rate']:.3f})"
            ),
        },
        {
            "id": "double_life_3p_live_per_player_finale",
            "ok": (
                dl3_v34["decided_by"].get("active_offices", 0) > 0
                and dl3_v34["tiebreak_rate"] >= 0.05
                and abs(dl3_v34["fv_owner_win_rate"] - (1.0 / 3.0)) <= 0.06
            ),
            "detail": (
                f"3p tiebreak per_chair={dl3_per_chair['tiebreak_rate']:.4f} -> per_player={dl3_v34['tiebreak_rate']:.4f} "
                f"(active_offices={dl3_v34['decided_by'].get('active_offices', 0)}), "
                f"FV win={dl3_v34['fv_owner_win_rate']:.3f} (fair=0.333)"
            ),
        },
        {
            "id": "zero_dead_dispatches",
            "ok": total_dead_dispatches == 0,
            "detail": f"dead_dispatch_plays across 3p/4p/5p/7p/8p/10p = {total_dead_dispatches}",
        },
        {
            "id": "council_5p_all_five_chairs_active",
            "ok": all(count > 0 for count in chair_activations_5p.values()),
            "detail": f"5p Chair activations ({g_council} games): {chair_activations_5p}",
        },
        {
            "id": "council_5p_black_file_and_flip_economy",
            "ok": (
                censor_redacts_5p > 0
                and spymaster_flips_5p > 0
                and flip_opens_5p == g_council
                and seals_expired_5p == g_council
                and 0.10 <= council[5]["mean_unique_black_file_exposure"] <= 0.70
            ),
            "detail": (
                f"5p Flip opens={flip_opens_5p}/{g_council}, Seals expired={seals_expired_5p}/{g_council}, "
                f"Censor redacts={censor_redacts_5p}, Spymaster flips={spymaster_flips_5p}, "
                f"mid-game unique BF exposure={council[5]['mean_unique_black_file_exposure']:.3f}"
            ),
        },
        {
            "id": "council_5p_knife_only_empty_suit_ab",
            "ok": nk_win_v34 < nk_win_v33 and nk_pen_v34 > nk_pen_v33 and nk_pen_v34 >= 0.90,
            "detail": (
                f"5p non-Knife win: shield_clears_ES={nk_win_v33:.3f} (pen={nk_pen_v33:.3f}) -> "
                f"knife_only_ES={nk_win_v34:.3f} (pen={nk_pen_v34:.3f}, delta={nk_win_v34 - nk_win_v33:+.3f})"
            ),
        },
        {
            "id": "republic_20p_12_day_topology",
            "ok": (
                rep20["mean_days_total"] == 12.0
                and rep20["mean_convergence_day"] == 6.0
                and rep20["mean_cut1_wait_days"] == 5.0
            ),
            "detail": (
                f"20p days={rep20['mean_days_total']:.1f}, conv=Day {rep20['mean_convergence_day']:.1f}, "
                f"cut1_wait={rep20['mean_cut1_wait_days']:.1f}d, cross_house={rep20['cross_house_finale_rate']:.3f}"
            ),
        },
    ]

    return {
        "rules_version": rs.version,
        "seed": seed,
        "quick": quick,
        "evidence_class": "sim",
        "all_passed": all(c["ok"] for c in checks),
        "checks": checks,
        "shadow_duel_2p": duel,
        "double_life_3p_v32_baseline": dl3_v32,
        "double_life_3p_per_chair_baseline": dl3_per_chair,
        "double_life_3p_v34": dl3_v34,
        "double_life_4p_v32_baseline": dl4_v32,
        "double_life_4p_v34": dl4_v34,
        "council": {str(n): council[n] for n in (5, 7, 8, 10)},
        "council_5p_shield_clears_es_ab": council_5p_shield_es,
        "council_5p_chair_activations": chair_activations_5p,
        "republic_20p": rep20,
    }


def render_benchmark_summary(report: dict[str, Any]) -> str:
    """Format a compact human-readable Gate-2 KPI summary."""
    lines = [
        f"QUORUM v{report['rules_version']} Gate-2 Benchmark (evidence: sim, seed={report['seed']})",
        "STATUS: " + ("PASS" if report["all_passed"] else "FAIL"),
        "",
        "KPI CHECKS:",
    ]
    for check in report["checks"]:
        mark = "PASS" if check["ok"] else "FAIL"
        lines.append(f"  [{mark}] {check['id']}: {check['detail']}")
    lines.append("")
    return "\n".join(lines)
