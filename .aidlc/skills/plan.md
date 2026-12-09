# Stage PLAN: design → executable task plan

**Goal:** break the work into small, ordered tasks, and declare the exact files the AI may touch.
**Output:** `plan.md`. Follow `.aidlc/templates/plan.md`.
**Do not** change any repository file in this stage.

## Steps
1. Read `spec.md` and, if it exists, `design.md`. Read `.aidlc/context/project.md` and `principles.md`.
2. **If the route has no DESIGN** (`route_notes` says so, and there is no `design.md`): explore the code yourself,
   then write an **Affected files** section (a table: path, create/modify, why). The engine fails PLAN without it.
   Keep the change small; if it needs new data structures, new endpoints, a new dependency or more files than the
   route's limits, stop and tell the user the route is too small (see the orchestrator's Routes section).
3. Write a **Tasks** section in human-readable form: T1, T2, ... Each task is one commit's worth of work
   (roughly 30–200 lines) and states which ACs it covers.
   - Order: shared groundwork first, then one or more tasks per user story in priority order (P1 first), so the
     P1 story works end to end as early as possible.
   - Under each task, list its steps as a checklist (Spec Kit's fine-grained tasks live here, not as separate
     commits), including the tests to write: `- [ ] add test for AC2 boundary (exactly 10 days)`.
4. Write a **Plan data** section containing exactly one fenced block tagged `aidlc-plan` with valid JSON:

```aidlc-plan
{
  "tasks": [
    {"id": "T1", "title": "Create solution and API project", "covers": ["AC1"]},
    {"id": "T2", "title": "Add entities and DbContext", "covers": ["AC2", "AC3"]}
  ],
  "allowed_files": [
    "app/LeaveTracker.sln",
    "app/src/LeaveTracker.Api/**",
    "app/tests/LeaveTracker.Tests/**"
  ],
  "test_command": "dotnet test app/LeaveTracker.sln"
}
```

5. Self-check before `complete`: run `python tools/aidlc/aidlc.py trace <ID>` and fix every item in `issues`.

## Rules checked by the engine
- Task ids are `T1`, `T2`, ...
- Every `ACn` in spec.md is covered by at least one task, and tasks cover no AC that is not in spec.md.
- `allowed_files` is the **scope fence**. Edits outside it are blocked or rejected. It must match the
  "Affected files" (design.md, or plan.md on routes without DESIGN), plus test files. It must not be `**`, must
  not use `..`, and must not include protected paths such as `.aidlc/`, `tools/`, `.github/`, `.claude/` or
  `requirements/`. Prefer exact paths or narrow folders over broad globs.
- `test_command` is optional. When given, it overrides the default in `.aidlc/config.json`.
- At most `max_tasks` tasks for the run's route (12 on `full`, 4 on `quick`). If you need more, the requirement
  is too big for the route: say so and stop.
