# QUORUM

QUORUM is a tabletop social strategy game about power, bargains, betrayal, and the
Parliament formed by eliminated players. The project name is **peephole**.

This repository is the design and development workspace. Its current rules are a
working v3 consolidation of the v2 playtest kit and v3 patch. The 5–7 player Council
is the flagship target; it has **not yet had a human playtest**. The existing
simulation reports are useful leads, not proof of human play quality.

## Start here

Requirements: Python 3.11 or newer. Runtime tools use the Python standard library.
GNU Make is optional; the commands below are shortcuts for the Python CLI.

    make help
    make validate
    make cards
    make deal ARGS="--players 5 --seed 294787"
    make deal ARGS="--players 4 --seed 294787 --player 2"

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
they do not validate the current v3 rules. No new v3 game-loop simulator exists yet.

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
and [the human playtest guide](playtests/README.md) before making a rules change.

## Project map

| Path | Purpose |
|---|---|
| design/ | Vision, working rulebook, decisions, questions, and change history |
| data/v3/ | Editable card, mode, and ruleset data |
| src/quorum/ | Standard-library CLI, deal generator, card renderer, and pure rules functions |
| playtests/ | Human playtest protocol, generated materials, and session templates |
| research/ | Simulator audit and historical outputs |
| archive/source/ | Read-only copies of the six supplied source files |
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

The existing rule primitives are not yet a complete game engine. A future digital
adaptation should follow real-table evidence and can live in a separate package.
