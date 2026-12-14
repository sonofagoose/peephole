"""Unified Gate-2 A/B simulation benchmark across the 2–20+ QUORUM Identity Gradient.

Runs deterministic, seeded regression and A/B ablation checks across:
  - 2p Shadow Duel (20,000 games SMART vs SMART symmetry & fallback check)
  - 3p & 4p Double Life (5,000 games each: v3.2 baseline vs v3.3 Succession > Shield
    + 3p Finale tiebreak A/B comparison across first_victim / clean_seals / active_offices)
  - 5p, 7p, 8p, 10p Council (1,000 games each: dead-dispatch rate, Chair #1-#5 activations,
    ★ Cover-Up burn/exposure rates, bounded unique Black File exposure)
  - 20p Multi-House Republic (500 games: Two 10-Seat Houses merging at 8 over 12 days)

All outputs are strictly ``sim`` evidence (heuristic policy models, never human playtests).
"""

from __future__ import annotations

from typing import Any

from quorum.data import Ruleset, load_ruleset
from quorum.double_life import simulate_double_life
from quorum.republic import simulate_republic
from quorum.shadow_duel import simulate_shadow_duel
from quorum.simulation import simulate_council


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

    # 2. 3p & 4p Double Life A/B: v3.2 (Shield > Succession) vs v3.3 (Succession > Shield) + Tiebreaks
    dl3_v32 = simulate_double_life(
        3, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=False, forbid_all_owned_chairs=False,
        shadow_power_seal_cost=1, finale_tiebreak="clean_seals_then_fv",
    )
    dl3_fv = simulate_double_life(
        3, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=True, forbid_all_owned_chairs=True,
        shadow_power_seal_cost=0, finale_tiebreak="first_victim",
    )
    dl3_seals = simulate_double_life(
        3, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=True, forbid_all_owned_chairs=True,
        shadow_power_seal_cost=0, finale_tiebreak="clean_seals_then_fv",
    )
    dl3_v33 = simulate_double_life(
        3, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=True, forbid_all_owned_chairs=True,
        shadow_power_seal_cost=0, finale_tiebreak="activity_then_fv",
    )
    dl4_v32 = simulate_double_life(
        4, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=False, forbid_all_owned_chairs=False,
        shadow_power_seal_cost=1, finale_tiebreak="first_victim",
    )
    dl4_v33 = simulate_double_life(
        4, games=g_dl, seed=seed, ruleset=rs,
        succession=True, succession_outranks_shield=True, forbid_all_owned_chairs=True,
        shadow_power_seal_cost=0, finale_tiebreak="first_victim",
    )

    # 3. 5p, 7p, 8p, 10p Council sweep
    council: dict[int, dict[str, Any]] = {}
    for n in (5, 7, 8, 10):
        council[n] = simulate_council(
            n, games=g_council, seed=seed, policy="archetype_mix", jury_style="mixed", ruleset=rs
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
        dl3_v33["dead_dispatch_plays"]
        + dl4_v33["dead_dispatch_plays"]
        + sum(council[n]["event_counts"].get("dead_dispatch_plays", 0) for n in (5, 7, 8, 10))
    )
    cover_up_burned_5p = c5_events.get("cover_up_burned", 0)
    cover_up_exposed_5p = c5_events.get("cover_up_exposed", 0)

    checks: list[dict[str, Any]] = [
        {
            "id": "shadow_duel_symmetry",
            "ok": 0.47 <= duel["p0_win_rate"] <= 0.53 and duel["decided_by"].get("second_player_fallback", 0) == 0,
            "detail": f"2p SMART P0={duel['p0_win_rate']:.4f}, fallback={duel['decided_by'].get('second_player_fallback', 0)}",
        },
        {
            "id": "double_life_3p_zero_early_double_elims",
            "ok": dl3_v33["early_double_elim_rate"] == 0.0 and dl3_v33["succession_fallback_rate"] == 0.0,
            "detail": (
                f"3p early_de v3.2={dl3_v32['early_double_elim_rate']:.3f} -> "
                f"v3.3={dl3_v33['early_double_elim_rate']:.3f} (coup={dl3_v33['coup_rate']:.3f})"
            ),
        },
        {
            "id": "double_life_4p_zero_early_double_elims",
            "ok": dl4_v33["early_double_elim_rate"] == 0.0 and dl4_v33["succession_fallback_rate"] == 0.0,
            "detail": (
                f"4p early_de v3.2={dl4_v32['early_double_elim_rate']:.3f} -> "
                f"v3.3={dl4_v33['early_double_elim_rate']:.3f} (coup={dl4_v33['coup_rate']:.3f})"
            ),
        },
        {
            "id": "double_life_3p_fv_fairness",
            "ok": abs(dl3_v33["fv_owner_win_rate"] - (1.0 / 3.0)) <= 0.06,
            "detail": (
                f"3p FV win: first_victim={dl3_fv['fv_owner_win_rate']:.3f}, "
                f"clean_seals={dl3_seals['fv_owner_win_rate']:.3f}, "
                f"active_offices={dl3_v33['fv_owner_win_rate']:.3f} (fair=0.333)"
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
            "id": "council_5p_cover_up_active_and_crackable",
            "ok": (
                cover_up_burned_5p > 0
                and cover_up_exposed_5p > 0
                and 0.15 <= council[5]["mean_unique_black_file_exposure"] <= 0.65
            ),
            "detail": (
                f"5p Cover-Up burns={cover_up_burned_5p}, cracked={cover_up_exposed_5p}, "
                f"unique BF exposure={council[5]['mean_unique_black_file_exposure']:.3f}"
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
        "double_life_3p_tiebreak_ab": {
            "first_victim": dl3_fv,
            "clean_seals_then_fv": dl3_seals,
            "activity_then_fv": dl3_v33,
        },
        "double_life_4p_v32_baseline": dl4_v32,
        "double_life_4p_v33": dl4_v33,
        "council": {str(n): council[n] for n in (5, 7, 8, 10)},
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
