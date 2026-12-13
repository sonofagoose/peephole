# v3.1 Council Policy Sweep

**Purpose:** exercise the stateful Council loop across the supported one-Chair
headcounts and check the known passive-player risk. This is a policy stress
test, not human-play evidence.

## Method

- Engine/data: v3.1, with a shuffled Dispatch deck and the v3.1 election
  lockout rules.
- Policy: `archetype_mix`, 1,000 seeded games per player count.
- The mix assigns exactly one `PASSIVE_GOAT` in every game. That profile runs
  rarely (15% while Empty Suit, 8% after holding Knife or Shield), votes
  randomly, and is less attractive to the other cut policies.
- Each batch seed reproduces the complete set of game seeds and outcomes.

## Results

| Players | Batch seed | Mean Phase 1 / Phase 2 rounds | Passive Goat reached Final Two | Passive Goat won | Snap Purge cuts / skipped |
|---:|---:|---:|---:|---:|---:|
| 5 | 5101 | 2.000 / 1.000 | 72.8% | 36.3% | 0 / 0 |
| 7 | 7101 | 4.000 / 1.000 | 71.7% | 33.6% | 0 / 0 |
| 8 | 8101 | 3.700 / 1.878 | 69.5% | 33.4% | 422 / 1 |
| 10 | 10101 | 4.606 / 2.909 | 67.6% | 33.7% | 485 / 1 |

With one passive seat, a uniform winner would win 20%, 14.3%, 12.5%, and 10%
respectively. A uniformly selected Final Two would include that seat 40%,
28.6%, 25%, and 20% of the time. The modeled passive policy exceeds those
baselines by a wide margin at every size. The strongest signal is survival:
roughly seven in ten games end with the passive profile in the Final Two.

The engine also supports in-memory ruleset variants. Holding the same batch
seeds and changing only `finale.empty_suit_penalty` from 0 to 4 left Final Two
rates unchanged (72.8% at 5p; 67.6% at 10p). The passive profile's win rate fell
from 40.3% to 29.4% at 5p, but only from 33.9% to 31.5% at 10p. Raising the
penalty alone does not remove the survival advantage, especially at 10p.

## Interpretation and next experiment

The engine encodes avoidance of the passive role as a policy choice, so these
rates do not prove that human groups will spare a quiet player. They do show
that the current `Empty Suit -1` finale penalty does not offset the survival
advantage under this plausible policy. Keep OQ-010 open and compare targeted
policy variants before changing the rule: stronger Empty Suit penalties,
alternative Knife/Shield clearing conditions, and cut policies that value
strategic threat rather than activity alone. The penalty sweep is mechanics
sensitivity only; it does not identify a fair or fun setting. Human sessions remain necessary
to decide whether passivity is actually a problem at the table.

The earlier unshuffled simulator runs for 8–10 players are invalid: the opening
draw always contained both Snap Purge cards. These results use the fixed seeded
shuffle.

## Reproduce

```sh
make simulate PLAYERS=5 ARGS="--games 1000 --seed 5101 --policy archetype_mix"
make simulate PLAYERS=7 ARGS="--games 1000 --seed 7101 --policy archetype_mix"
make simulate PLAYERS=8 ARGS="--games 1000 --seed 8101 --policy archetype_mix"
make simulate PLAYERS=10 ARGS="--games 1000 --seed 10101 --policy archetype_mix"
```
