---
name: rules-change
description: >-
  Use this skill whenever modifying QUORUM game rules, Minister powers, Dispatch
  cards, mode definitions, or numeric parameters in data/v3/*.toml or
  design/rules/quorum-v3.md. Ensures data, rulebook, decisions, open questions,
  changelog, generated card sheets, and tests stay strictly synchronized.
---

# QUORUM Rules Change Workflow

Follow this procedure for every change to a rule, Minister, Dispatch, mode, or
numeric parameter. Never edit `archive/source/`.

## Steps

1. **Ground in source & open questions:** Read the affected section of
   `design/rules/quorum-v3.md`, the relevant passage in `archive/source/`, and
   check `design/open-questions.md` for linked `OQ-xxx` entries.
2. **Edit data and rulebook together:**
   - Update `data/v3/*.toml` first (card text, mode rules, numeric constants).
   - Update `design/rules/quorum-v3.md` to match. Keep `⚠ OQ-xxx` markers for
     any remaining ambiguity.
   - Bump `version` consistently across all four `data/v3/*.toml` files if the
     change alters gameplay.
3. **Record decision & changelog:**
   - Append a `DL-NNNN` entry to `design/decisions.md` documenting context,
     decision, rationale, trade-offs, and evidence class (`human`, `agent`,
     `sim`, `source`, or `design judgment`).
   - Add a dated entry in `design/changelog.md` citing that `DL-NNNN`.
   - Only move an `OQ-xxx` to **Resolved** after its `DL-NNNN` rationale exists.
4. **Regenerate artifacts & verify:**
   - Run `make cards` to regenerate `playtests/kit/cards-v3.md` (checked by tests).
   - Run `make validate && make test && make verify`.
   - Run targeted `make simulate` checks when changing mechanics, and explicitly
     label simulation results as `sim` (never human playtest evidence).
