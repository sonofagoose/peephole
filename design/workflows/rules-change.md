# Rules change workflow

Use this workflow for any change to a rule, Minister, Dispatch, mode, or numeric
parameter.

1. Read the current rulebook section and the related source passage in
   archive/source/. Note which version each source describes.
2. Search design/open-questions.md for an existing question. If the source is
   ambiguous or contradictory, add or update a question before making a working
   choice.
3. Change data/v3/*.toml and design/rules/quorum-v3.md together. Keep card text,
   rules procedure, and numeric parameters aligned.
4. Record a meaningful choice and its trade-off in design/decisions.md. Add a
   dated entry to design/changelog.md.
5. If card data changed, regenerate the sheet with make cards and review the
   generated file.
6. Report the evidence class behind the change: human table, LLM-agent session,
   simulation, source proposal, or design judgment. Never upgrade a finding from
   one class to another by wording.
7. When the user requests verification, run the relevant project checks and state
   exactly what they establish and what they do not.

Do not edit archive/source/. Do not mark a question resolved without documenting
the decision and rationale.
