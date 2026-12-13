# QUORUM

QUORUM is a fractal political game-theory system about power, bargains, betrayal,
and the Parliament formed by eliminated players. Its design target is **3–20+
players**; the 5–7 player Council is the first build and playtest slice. The project
name is **peephole**.

This repository is the design and development workspace. Its current rules are a
working v3 consolidation of the v2 playtest kit and v3 patch. The 5–7 player Council
is the flagship target; it has **not yet had a human playtest**. Historical and
new simulator outputs are mechanics evidence, not proof of human play quality.

## Start here

Requirements: Python 3.11 or newer. Runtime tools use the Python standard library.
GNU Make is optional; the commands below are shortcuts for the Python CLI.

    make help
    make validate
    make cards
    make deal ARGS="--players 5 --seed 294787"
    make deal ARGS="--players 4 --seed 294787 --player 2"
    make test
    make verify
    make simulate PLAYERS=5 ARGS="--games 1000 --seed 42"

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
they do not validate the current v3 rules. The in-repo v3 engine runs the
one-Chair Council family, as described below.

The stateful v3 simulator runs the one-Chair Council family from setup through
Finale for 5–10 players, including Dispatch, Minister, Ghost Ballot, Seal, Perjury,
receipt, and Snap Purge state effects. Choose `--policy random` for uniform legal
choices or `--policy archetype_mix` for simple diplomat, backstabber, bloc, passive,
chaos, and checked-out behaviors. Batch output includes win and finalist rates by
archetype. These policies exercise mechanics and scenarios; they do not establish
human strategy, balance, or experience. Double Life and the federated 11–20+ Republic
still need mode-specific engine adapters. See the [fractal scale roadmap](design/fractal-roadmap.md).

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
| src/quorum/ | Standard-library CLI, data loader, deal and card tools, rule helpers, and Council simulator |
| playtests/ | Human playtest protocol, generated materials, and session templates |
| research/ | Legacy-simulator audit and reproducible simulation outputs |
| archive/source/ | Read-only copies of the six supplied source files |
| tests/ | Standard-library tests for data, rules, deals, and simulations |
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

The stateful engine covers the one-Chair Council loop for 5–10 players. The
multi-Chair Double Life and multi-House Republic engines remain to be implemented.
A future digital adaptation should follow real-table evidence and can live in a
separate package.
