---
name: blind-agent-playtest
description: >-
  Use this skill when explicitly asked to run an unscripted blind multi-agent
  QUORUM rules stress test. Enforces strict private-information isolation across
  independent subagents, real seeded deals via `quorum deal`, and verbatim
  transcript logging.
---

# QUORUM Blind Multi-Agent Playtest Workflow

Blind LLM-agent playtests stress-test rules, expose exploits, and test incentive
gradients—they do **not** replace human playtests.

## Strict Isolation Protocol

1. **Generate a real reproducible deal:** Run
   `PYTHONPATH=src python3 -m quorum deal --players <N> --seed <SEED> --format json`.
   Keep `facilitator_only` (secret Proteges, Backing, Dispatch deck order)
   strictly private.
2. **Spawn one isolated subagent per player:** Define a `quorum_player` subagent
   type with write/MCP tools disabled and explicit instructions never to read
   workspace files or contact other players.
3. **Give each player ONLY their own handout + player-facing v3 rules:** Never
   leak other players' private thoughts, secret Proteges, or unseen deck cards.
4. **Enforce exact rules as neutral Facilitator:**
   - Collect First-Call Slate declarations sequentially so later players only
     see prior public declarations.
   - Collect secret Ballots simultaneously; dump tallies publicly.
   - Send the 2 drawn Dispatches ONLY to the Investigator (and to a Spymaster
     beneficiary if Spymaster fired pre-draw!).
   - Record whether the Investigator tells the truth or lies about The Black File.
   - Collect Cuts, Shock Reveals / Succession Bounces, Gavel Calls, Phase 2
     Audiences, and Finale votes with zero outcome steering.
5. **Collect verbatim debriefs and log:** Ask every player for an unfiltered
   debrief (what broke, what held, exploits spotted, "run it back" vs "no, not
   as-is") and save the complete verbatim transcript under `playtests/sessions/`.
