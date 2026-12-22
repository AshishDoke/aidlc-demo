# Notes on `.aidlc/config.json`

`config.json` must stay plain JSON, because the engine reads it with Python's `json.loads`, which doesn't allow comments. These
notes explain each setting instead. Where a key is missing, the engine uses the default shown here.

`config.json` is a protected file: an AI run must never change it, and a run that does fails its guardrail scan. Change it by
hand on `main`, commit it on its own, and make the change when no run is in progress.

## General

| Setting | Value | What it does |
|---|---|---|
| `version` | `1` | The format version of this file. |
| `enforce_plan_scope` | `false` | When `true` (the engine's default), the AI may only change files listed in the approved plan's `allowed_files`: the guard blocks other files live, and they fail `complete`, `check` and CI. When `false` (advisory scope, as in this demo), the AI may change any non-protected file in IMPLEMENT and TEST; files outside the plan are reported as **warnings** at REVIEW, `check` and the G3 summary instead. Protected paths, secrets, test integrity and size limits are enforced either way. |
| `project` | `"Team Leave Tracker (AIDLC demo)"` | The project's name. It is only for reading. |
| `base_branch` | `"main"` | The branch every run starts from and every merge request targets. The run records its commit as `base_sha` and checks all changes against it. Default `main`. |
| `branch_prefix` | `"aidlc/"` | Each run works on `<prefix><ID>`, for example `aidlc/LT-005`. Default `aidlc/`. Used only when `branch_template` and `branch_example` are not set. |
| `branch_template` | (not set) | Optional. The run's branch name, with `{req}` for the requirement ID and `{slug}` for its title in kebab-case, for example `feature/{req}/{slug}`. Wins over `branch_example` and `branch_prefix`. |
| `branch_example` | (not set) | Optional. A real branch name such as `feature/ABC-00027/add_tab`. The engine turns it into a template (`feature/{req}/{slug}`). Used when `branch_template` is not set. |
| `branch_pattern` | (not set) | Optional regular expression that every run's branch name must fully match, for example your Git host's branch rules. A name that doesn't match stops the run before it starts. |
| `branch_slug_max_length` | `40` | The longest `{slug}` part, in characters. |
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
| `budgets.max_revisions_per_run` | `3` | How many times the AI may run `aidlc.py revise` in one run to reopen an earlier stage (for example IMPLEMENT finds the plan missed a file). One more makes the run **BLOCKED**; `unblock` resets the count. Reopening a stage behind an approved gate removes that approval, so a human approves it again. Not set in this demo, so the default applies. |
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

## Token usage (`usage`)

The engine records how many AI tokens each run used, per stage. It reads the token counts the AI clients already keep on this machine: Claude Code (`~/.claude/projects/`), Gemini CLI (`~/.gemini/tmp/`), Copilot CLI (`~/.copilot/session-store.db`) and, optionally, a VS Code Copilot Chat OpenTelemetry file. Calls made while a run waits at a gate or is BLOCKED are not counted. No prompt, response or file content is copied. The totals are sealed into `.aidlc/records/<ID>/usage.json`. Usage tracking is reporting only: it never fails a stage.

| Setting | Value | What it does |
|---|---|---|
| `usage.enabled` | `true` | `false` turns usage tracking off. |
| `usage.currency` | `"USD"` | The currency of the fees below, for display. |
| `usage.clients.<client>.plan` / `monthly_fee` | Claude Pro 20, Gemini free 0, Copilot Pro 10 | Your plan for each AI client. A run's spend is its share of the monthly fee: its weighted tokens divided by all weighted tokens used with that client on this machine that month. Spend is never stored; it is worked out when you ask. |
| `usage.clients.copilot.premium_allowance` / `premium_overage_price` | `null` | Optional: the Copilot premium requests included each month, and the price of each extra one. |
| `usage.share_weights` | input 1, cache_write 1.25, cache_read 0.1, output 5 | How much each kind of token counts when the fee is shared. |
| `usage.copilot_otel_file` | `null` | Optional path to a VS Code Copilot Chat OpenTelemetry export, for Copilot Chat token counts. |

See it with `python tools/aidlc/aidlc.py usage <ID>` (one run), `usage --all` (every run, live and sealed), `--refresh` (re-read an open run first), `--no-spend` (tokens only) or `--json`.
