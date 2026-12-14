# QUORUM

QUORUM is a fractal political game-theory system about power, bargains, betrayal,
and the Parliament formed by eliminated players. Its design target is **3–20+
players**; the 5–7 player Council is the first build and playtest slice. The project
name is **peephole**.

This repository is the design and development workspace. Its current rules are **v3.2**
(v2 playtest kit + v3 patch + v3.1 election lockouts + v3.2 designer locks & balanced 2p
Shadow Duel symmetry). The 5–7 player Council is the flagship target; it has **not yet
had a human playtest**. Simulation and blind LLM-agent sessions are mechanics/incentive
stress tests, not proof of human play quality.

## Start here

Requirements: Python 3.11 or newer. Runtime tools use the Python standard library.
GNU Make is optional; the commands below are shortcuts for the Python CLI.

    make help
    make validate
    make cards
    make deal ARGS="--players 5 --seed 294787"
    make deal ARGS="--players 20 --seed 42"
    make deal ARGS="--players 4 --seed 294787 --player 2"
    make test
    make verify
    make simulate PLAYERS=2 ARGS="--games 20000 --seed 20261213 --p0-policy SMART --p1-policy SMART"
    make simulate PLAYERS=3 ARGS="--games 5000 --seed 20261213"
    make simulate PLAYERS=5 ARGS="--games 1000 --seed 42 --policy archetype_mix --jury-style mixed"
    make simulate PLAYERS=20 ARGS="--games 1000 --seed 20261213"

The default card sheet is for a 5-player Council and is generated at
playtests/kit/cards-v3.md. Set PLAYERS=8 to generate the 8-player set:

    make cards PLAYERS=8

Deal output includes facilitator-only information. Keep it private, then distribute
each secret handout separately. Use the --player option to generate an individual
handout without exposing the rest of the private deal. A supplied seed reproduces
the same deal; without a seed the CLI generates one and prints it.

To run the historical simulators unchanged:

    make legacy

Those scripts encode old rules and assumptions. They are retained for comparison;
they do not validate the current v3.2 rules.

The stateful in-repo v3.2 engine covers the **entire 2–20+ Identity Gradient** from setup
through Finale:
- **2p Shadow Duel (`src/quorum/shadow_duel.py`):** Snake `ABBA-AB` turn order, P1 Opening
  Vault Peek komi, Fortify Locks, Speaker Succession Cascade (`49.95%–51.25%` P0 across
  20,000 games/policy).
- **3–4p Double Life (`src/quorum/double_life.py`):** Public + Secret Protege ownership,
  Shock Reveal, Phase-1 Succession with truthful residual double-elimination tracking,
  No Ghost Ballot stacking, and Clean-Seal vs. First-Victim tiebreak comparison.
- **5–10p Council & Full Council (`src/quorum/gameplay.py`):** Full Dispatch, Minister,
  Ghost Ballot, multi-round Pact Seal, Perjury, Receipt, Snap Purge, configurable
  `--jury-style` (`strategic`/`mixed`/`bitter`), and bounded unique-card Black File exposure.
- **11–20+p Multi-House Republic (`src/quorum/republic.py`):** Parallel Houses running the
  shared rules kernel with a joint Parliament from Day 1, merging at 8 survivors (20p = 12
  days, Day 6 Convergence), with same-House vs. split-House voting bloc analysis.

All policies are explicit heuristic approximations; they test mechanics and incentives, not
human fun or teachability. See the [fractal scale roadmap](design/fractal-roadmap.md) and
the [2026-12-13 rematch & fractal verification report](research/audits/2026-12-13-v3-rematch-and-fractal-verification.md).

## Source of truth

- design/rules/quorum-v3.md describes the working rules for play.
- data/v3/*.toml stores card text, mode metadata, and numeric parameters used by
  tools. If it conflicts with the rulebook, record the conflict in
  design/open-questions.md instead of silently choosing one.
- Open-question “working rulings” are temporary assumptions for discussion and
  playtest setup. They are not proof that the rule is settled.
- archive/source/ preserves the imported documents and scripts. Do not edit them.
- research/ holds analysis and captured legacy output. Simulation or LLM-agent
  results must never be labeled as human playtest evidence.

See [the vision and design pillars](design/vision.md), [the open questions](design/open-questions.md),
the [fractal scale roadmap](design/fractal-roadmap.md), and [the human playtest guide](playtests/README.md)
before making a rules change. The roadmap treats 5–7 players as the first slice of
the 3–20+ target and tracks the missing Double Life and multi-House implementation.

## Project map

| Path | Purpose |
|---|---|
| design/ | Vision, working rulebook, decisions, questions, and change history |
| data/v3/ | Editable card, mode, and ruleset data |
| src/quorum/ | Standard-library CLI, data loader, 2–20+ deal/card tools, pure rule kernel, and full 2–20+ mode simulators |
| playtests/ | Human playtest protocol, generated materials, session templates, and verbatim blind-agent transcripts |
| research/ | Legacy-simulator audit, policy sweeps, and reproducible v3.2 verification reports |
| archive/source/ | Read-only copies of the six supplied source files |
| tests/ | Standard-library tests covering data, rules, deals, and all 2–24+ mode engines |
| .agents/skills/ | Workspace agent skills (`rules-change`, `playtest-debrief`, `blind-agent-playtest`) |
| design/workflows/ | Rules-change checklist |
| playtests/workflows/ | Playtest and blind-agent workflows |

## Working on the game

Before changing a rule, read the source section and linked open question. Keep game
design decisions visible: update the rulebook and data together, record the decision
and rationale, and add a changelog entry. Use
[the rules-change workflow](design/workflows/rules-change.md).

After a human session, label the session human, complete the log and scorecard, and
turn unclear rules or design risks into open questions. See
[the playtest debrief workflow](playtests/workflows/playtest-debrief.md).

All four Identity Gradient mode engines (Shadow Duel, Double Life, Council/Full Council,
and Multi-House Republic) are implemented and tested with zero external dependencies.
A future digital companion (for 6-Day Slow Burn and 12-Day Republic seasons) can reuse
`data/v3/` and `src/quorum/rules/` directly once real human playtests validate the rules.
