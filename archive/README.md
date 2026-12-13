# Archive — Source Documents (Read-Only)

Verbatim copies of the documents this project was bootstrapped from (imported 2026-12-13
from `~/Downloads`). **Never edit these files.** They are the historical record. The
current, canonical design lives in [`design/`](../design/) and [`data/`](../data/).

| File | What it is | Rules version | Status |
|---|---|---|---|
| [QUORUM_The_Mole_Master_Design_Document.md](source/QUORUM_The_Mole_Master_Design_Document.md) | Original master design doc: manifesto, pillars, 10 Ministers, 24 Dispatches, 12 Black Mandates, five roleplayed playthroughs (2/3/5/10/20p), product/box spec | **v1** | Superseded rules. Still the best source for **tone, lore, flavor, and the playthrough scripts**. |
| [QUORUM_v2_Playtest_Kit.md](source/QUORUM_v2_Playtest_Kit.md) | Stripped-down table-ready kit: 7 Ministers, 16 Dispatches, Gavel Call perjury, capped modifiers, honest time scaling | **v2** | Base layer of the current rules (v3 patches on top of it). |
| [QUORUM_Empirical_Playtest_Report_v3.md](source/QUORUM_Empirical_Playtest_Report_v3.md) | Monte Carlo + blind multi-agent (LLM) playtest report and the v3.0 patch | **v3 patch** | Patch content adopted as canonical. **Several numeric claims don't reproduce**; see [the 2026-12-13 sim audit](../research/audits/2026-12-13-legacy-sim-audit.md). |
| [quorum_sim.py](source/quorum_sim.py) | v2 Monte Carlo/fuzz simulator (seed `20261213`) | v2 | Reproduces its reported numbers. Rules are hard-coded inline. |
| [quorum_v3_verify.py](source/quorum_v3_verify.py) | v3 "verification" simulator | v3 | Partly toy models; see the audit. |
| [live_rng.py](source/live_rng.py) | Seeded deck/deal generator for the blind agent playtests (`seed = 294787`) | v2 deck | Superseded by `make deal` (reads the working data files). |

Run the legacy sims unchanged with make legacy; their output is printed to the
terminal. Captured baseline output is in
[research/legacy-sim-output/](../research/legacy-sim-output/).

## Integrity (sha256 at import)

```
2431d4db809f78a494ac131ec664581f451b15c512b55f8a3cb4f677c7c803b1  live_rng.py
aecfdc60e6375eb892619cf9f7339dfdd3bf5432ba072bede4ed2137664206c6  QUORUM_Empirical_Playtest_Report_v3.md
bbb4cc2304845880689b05eda52c2eed40b7c8a876d199527db09d605d4dd720  quorum_sim.py
e3e897ed3cc409396c95bfeefe6cc4d17a85c724267be8297e322af29a085466  QUORUM_The_Mole_Master_Design_Document.md
2813bc9aab9312c908e62431c228c9d5d208e35520d1557cbc9f3718239ac0fc  QUORUM_v2_Playtest_Kit.md
916c72c5b641788df80d71d296223d947720b25c380334e87fb9dcee287a74ea  quorum_v3_verify.py
```

> Internal links inside these docs (e.g. `file:///home/antigravity/...The_Mole_handoff.md`)
> point to a previous machine and are dead. `The_Mole_handoff.md` (Morgan Espitia's
> original design) was **not** among the imported files. Add it here if you still have it.
