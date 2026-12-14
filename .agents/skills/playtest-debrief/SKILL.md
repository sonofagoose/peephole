---
name: playtest-debrief
description: >-
  Use this skill after any QUORUM human, blind LLM-agent, or simulation playtest
  session to log transcripts/observations, separate evidence classes, score key
  signals, and convert rules friction or exploits into open questions.
---

# QUORUM Playtest Debrief Workflow

## Evidence Discipline

Label every session explicitly as `human`, `agent`, or `sim`. Never claim an
agent session or Monte Carlo run establishes human fun, teachability, or social
comfort. Report failures and broken mechanics at the same volume as wins.

## Steps

1. **Create session record:** Copy `playtests/templates/session-log.md` into
   `playtests/sessions/YYYY-MM-DD-<type>-<mode>-<n>p[-tag].md`. Record date,
   evidence type, mode, player count, rules version, exact `make deal` seed,
   and outcome.
2. **Preserve verbatim evidence:** For `agent` sessions, include verbatim
   ballots, Court offers, Dispatches played/burned, lies vs truths, and
   unfiltered post-game debriefs—never replace transcripts with narrated spin.
3. **Score the signals:** Complete the scorecard signals (teach time, Court
   pulse, Trade-Only power usage, Perjury pop, Dead-player engagement, passive
   drift, and unprompted "run it back").
4. **Log friction & exploits:** Add new ambiguities, rules holes, or balance
   risks to `design/open-questions.md` with session links and observed rates.
5. **Propose—don't silently mutate—rules:** Only change rules via the
   `rules-change` skill after recording an explicit decision.
