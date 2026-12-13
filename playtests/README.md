# Playtests

The critical path for QUORUM is **human** playtests (OQ-020). Agent and Monte Carlo runs are
supporting evidence only. Label every session with its type.

| Type | Label | Evidence weight | How |
|---|---|---|---|
| Human table | `human` | **High** | Print kit → play → fill in the session log within 24h |
| Blind LLM-agent game | `agent` | Low/medium: finds exploits and rules holes, not fun | [Workflow](workflows/blind-agent-playtest.md) |
| Monte Carlo / fuzz | `sim` | Useful for exercising the coded rules; weak for psychology | `make simulate` runs the v3 Council engine for 5–10 players with random legal actions. Historical scripts run with `make legacy`; see research/. |

The simulator executes the one-Chair Council game loop and state-changing card,
Minister, Ghost Ballot, Seal, Perjury, receipt, and Snap Purge effects. It samples
actions randomly and does not model negotiation, deception, strategic play, timing,
or table behavior. Its event rates do not establish balance, fun, or human play.
Double Life and the multi-House Republic still need mode-specific engines. See
[the fractal scale roadmap](../design/fractal-roadmap.md) for coverage across
3–20+ players.

## Running a human session

1. `make deal ARGS="--players 5 --seed <n>"` → seeded seat/deck deal (the seed makes the session reproducible).
2. `make cards` → print [`kit/cards-v3.md`](kit/cards-v3.md) (or copy onto index cards).
3. Teach with §0 of [the rulebook](../design/rules/quorum-v3.md) and time the teach.
4. Copy [`templates/session-log.md`](templates/session-log.md) to `sessions/YYYY-MM-DD-<mode>-<n>p.md`, keep notes during play, and finish it right after.
5. Turn findings into OQ rows or decisions (see [the playtest-debrief workflow](workflows/playtest-debrief.md)).

## Current priorities
1. **5p Council, Game 1 + Game 2 back-to-back** (Game 1 optionally with Protocol 0).
2. **3p Double Life** re-test (Succession, no self-vote).
3. Only then: 8–10p, Slow Burn, 2p.

## The signals that decide everything
- **Teach time:** about 5 minutes to Round 1?
- **Court pulse:** do people beg for 15 more seconds?
- **Trade-Only spark:** powers traded per round, and which Ministers are never traded.
- **Perjury pop:** does the Gavel Call light up the room?
- **Dead pulse:** are the Dead engaged, or on their phones?
- **Passive drift:** did anyone reach Final Two by hiding (OQ-010)?
- **"Run it back":** did the table reset for Game 2 without being asked?

Complete the [scorecard template](templates/scorecard.md) alongside each session
log. Keep observed behavior, player feedback, and your interpretation distinct.
