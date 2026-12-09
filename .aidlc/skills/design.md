# Stage DESIGN: specification → technical design

**Goal:** decide *how* to satisfy the approved spec, for a tech lead to approve at G2.
This stage is only on routes that include it (the `full` route). On other routes PLAN carries the affected files.
**Output:** `design.md`. Follow `.aidlc/templates/design.md`.
**Do not** change any repository file in this stage.

## Steps
1. Read the approved `spec.md`, which is bound to G1. Do not edit it: editing revokes G1.
2. Read `.aidlc/context/project.md`, `.aidlc/context/principles.md` (if it exists), and explore the existing
   code under `app/`.
3. Write `design.md`:
   - **Context**: what exists today that this change touches.
   - **Principles check**: for each principle in `principles.md`, `pass` or `exception` with the reason.
     An exception must also appear under Risks, so the human sees it at G2. Write "No principles file" if there is none.
   - **Approach**: the chosen solution, plus 1–2 alternatives you rejected and why.
   - **Decisions**: each technical unknown you resolved, as *Decision / Rationale / Alternatives considered*
     (what Spec Kit calls research). Only real decisions, not restatements of project.md.
   - **Affected files**: an exact list of files to create or modify (paths relative to the repo root).
     This becomes the scope fence in PLAN.
   - **Data**: entities, fields, constraints, state changes, migrations and seed data (the data model).
     Write "None" if not applicable.
   - **API**: endpoints, request/response shapes and status codes (the contracts). Write "None" if not applicable.
   - **Risks**: technical, security and data risks, each with a mitigation.
   - **Test strategy**: which tests prove which ACs (unit / integration / manual UI check).
   - **Quickstart**: 3–6 steps a reviewer can follow to see the feature working by hand.
4. If `feedback.md` exists, address every point.

## Quality bar
- Follow the conventions in project.md. Do not introduce new frameworks or packages unless the spec
  needs them. If you must add one, list it under Risks as **"New dependency: <name> <version>, reason"**
  so the human sees it at G2.
- Keep the change as small as possible. Do not refactor unrelated code.
- Every AC appears in the Test strategy table.
