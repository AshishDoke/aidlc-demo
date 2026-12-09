# Notes on `.aidlc/config.json`

`config.json` must stay plain JSON, because the engine reads it with Python's `json.loads`, which doesn't allow comments. These
notes explain each setting instead. Where a key is missing, the engine uses the default shown here.

`config.json` is a protected file: an AI run must never change it, and a run that does fails its guardrail scan. Change it by
hand on `main`, commit it on its own, and make the change when no run is in progress.

## General

| Setting | Value | What it does |
|---|---|---|
| `version` | `1` | The format version of this file. |
| `project` | `"Team Leave Tracker (AIDLC demo)"` | The project's name. It is only for reading. |
| `base_branch` | `"main"` | The branch every run starts from and every merge request targets. The run records its commit as `base_sha` and checks all changes against it. Default `main`. |
| `branch_prefix` | `"aidlc/"` | Each run works on `<prefix><ID>`, for example `aidlc/LT-005`. Default `aidlc/`. |
| `requirements_dir` | `"requirements"` | The folder the requirement is read from: `<dir>/<ID>.md`. Default `requirements`. |
| `id_pattern` | `^[A-Z][A-Z0-9]+-[0-9]+$` | Requirement IDs must match this pattern: capital letters, a dash and a number, such as `LT-005`. |
| `lock_minutes` | `120` | How long a run is locked to the client working on it. Another client can't take over until the lock runs out, or a human runs `aidlc.py unlock <ID>`. Default 120. |

## Tests

| Setting | Value | What it does |
|---|---|---|
| `test_command` | `dotnet test app/LeaveTracker.sln` | The command the engine runs itself in TEST to prove the tests pass. A plan's own `test_command` overrides it. |
| `test_timeout_seconds` | `900` | If the tests take longer than this (15 minutes), the stage fails. Default 900. |

## Budgets and limits

| Setting | Value | What it does |
|---|---|---|
| `budgets.max_failed_completes_per_stage` | `5` | After this many failed `complete` attempts on one stage, the run becomes **BLOCKED** and a human has to unblock it. Default 5. |
| `limits.max_files_changed` | `30` | The most files a run may change, not counting its own record files. More is a `max-files` violation. |
| `limits.max_lines_changed` | `3000` | The most lines a run may change, measured from `base_sha`. More is a `max-lines` violation. |
| `limits.max_tasks` | `12` | The most tasks (T1, T2, …) one run's plan may have. Each task becomes its own tagged commit in IMPLEMENT. A bigger plan fails PLAN and has to be reworked, or the requirement split. Default 12. This is **not** a limit on how many requirements run at once. |

## Routes (`profiles`)

A **route** is the list of stages and human gates a run goes through. Each requirement picks one with `profile:` in
its front matter; without it, the run uses `default_profile`. List the routes with `python tools/aidlc/aidlc.py routes`.

| Setting | Default | What it does |
|---|---|---|
| `default_profile` | `"full"` | The route for requirements that don't name one (and for Jira intake). |
| `profiles.<name>.description` | | Plain-language "when to use this route". `/aidlc-requirement` shows it when suggesting a route. |
| `profiles.<name>.stages` | | The stages in lifecycle order. |
| `profiles.<name>.limits` | (top-level `limits`) | Overrides `max_files_changed`, `max_lines_changed` and `max_tasks` for runs on this route. |

The engine refuses a route that:
- drops a stage that can never be skipped: `ANALYZE`, `PLAN`, `IMPLEMENT`, `TEST`, `REVIEW`, `G3`, `MR`. The spec
  anchors the acceptance criteria, the plan is the scope fence, the engine runs the tests, and a human always sees
  the code before the merge request;
- lists `DESIGN` without `G2` or the other way round;
- changes the lifecycle order, or names an unknown stage.

So `G1`, and `DESIGN` + `G2` together, are the parts a route may leave out. The starter routes:

| Route | Stages | Limits |
|---|---|---|
| `full` | ANALYZE → G1 → DESIGN → G2 → PLAN → IMPLEMENT → TEST → REVIEW → G3 → MR | the top-level `limits` |
| `quick` | ANALYZE → PLAN → IMPLEMENT → TEST → REVIEW → G3 → MR | 5 files, 300 lines, 4 tasks |

You can add your own, for example a `standard` route with G1 but no DESIGN:
`["ANALYZE", "G1", "PLAN", "IMPLEMENT", "TEST", "REVIEW", "G3", "MR"]`.

When a route has no DESIGN, PLAN must contain an `## Affected files` section. A human moves a running requirement to
another route with `python tools/aidlc/aidlc.py reroute <ID> <route> --reason "..."` (see the README). Renaming or
removing a route that sealed records used makes their CI `verify` fail, so add new routes instead of renaming.

## Required sections

`required_sections` lists the headings that must appear in each stage's artifact. A stage can't complete while one is
missing.

**Who it's for:** the engine applies it to the AI's artifacts. It only checks that each heading exists, not what is written under
it, and each failure counts toward `max_failed_completes_per_stage`. The benefit is for the human: at G1, G2 and G3 the documents
always have the same sections, such as Risks, Security and AI disclosure, so nothing important is skipped and you know where to
look. In short, the AI fills the sections, the engine checks they're there, and the human judges the content.

| Stage | Artifact | Required headings |
|---|---|---|
| ANALYZE | `spec.md` | Overview, Requirement, Scope, Acceptance criteria, Out of scope, Open questions |
| DESIGN | `design.md` | Context, Approach, Affected files, Data, Risks, Test strategy |
| PLAN | `plan.md` | Tasks, Plan data |
| IMPLEMENT | `implementation-notes.md` | Summary, Tasks |
| TEST | `test-report.md` | Summary, Acceptance criteria evidence, Test results |
| REVIEW | `review.md` | Summary, Acceptance criteria verification, Code quality, Security, Guardrail report, Recommendation |
| MR | `mr.md` | Summary, Changes, Acceptance criteria, Testing, AI disclosure |

## Jira

| Setting | Value | What it does |
|---|---|---|
| `jira.enabled` | `false` | When `true`, the requirement is read from the Jira issue with that key instead of `requirements/<ID>.md`. |
| `jira.url_env` / `user_env` / `token_env` | `JIRA_URL`, `JIRA_USER`, `JIRA_TOKEN` | The **names** of the environment variables that hold the Jira address and login. Never put the values themselves in this file. |

## Merge request

| Setting | Value | What it does |
|---|---|---|
| `mr.ai_may_push_feature_branch` | `true` | When `true`, the final message of a run gives the push command and a `glab mr create` command, which the AI may run. When `false`, it says a human pushes the branch and opens the MR. Either way, a human always reviews and merges. |

`glab` is GitLab's tool. This repository is on GitHub, so open a pull request in the web UI instead, using
`.aidlc/records/<ID>/artifacts/mr.md` as the description.
