# Project instructions

## Project intent

Help design, document, and develop QUORUM, a tabletop social strategy game. Keep
human playtests as the main evidence for fun, pacing, teachability, and player
engagement. The rules engine and simulations support those sessions; they do not
replace them.

## Grounding and uncertainty

- Read the relevant source documents and current rulebook section before changing
  game rules or card text.
- Treat archive/source/ as immutable historical input.
- Treat design/rules/quorum-v3.md and data/v3/*.toml as the current working
  ruleset, while recognizing that design/open-questions.md contains unsettled
  items and temporary rulings.
- If the source documents disagree or leave a rule unclear, preserve the ambiguity
  as an open question. Do not turn a convenient assumption into an unmarked rule.
- Identify evidence as human, LLM-agent, or simulated. Do not describe agent games
  or simulations as human playtests.
- Keep seeds and raw inputs with simulation results so findings can be reproduced.

## Rules changes

For a rules or card change:

1. Review the source text and affected open questions.
2. Change data/v3/*.toml and design/rules/quorum-v3.md together. Record a decision
   and rationale when choosing among alternatives, then add a changelog entry.
3. Close an open question only after recording the decision and its rationale.
4. Regenerate the playtest card sheet with make cards when card data changes.
5. Use design/workflows/rules-change.md for the full checklist.

Do not add dependencies without a clear need. Keep card text and tunable values in
data rather than duplicating them in Python.

## Useful commands

- make help shows project commands.
- make validate loads and structurally validates the TOML files.
- make cards regenerates the default 5-player card sheet.
- make deal ARGS="--players 5 --seed 294787" creates a reproducible facilitator deal.
- make legacy runs the archived v2 and v3 scripts without editing them.

When the user requests tests or verification, use the checks appropriate to the
change and report exactly what ran. Do not infer that legacy simulation output
validates new rules.
