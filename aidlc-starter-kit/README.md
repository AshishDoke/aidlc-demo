# AIDLC starter kit

**AIDLC (AI-Driven Life Cycle)** takes a requirement all the way to a merge request:
requirement → spec → design → plan → code → tests → review → merge request.
**AI does the work, humans approve the gates, and a deterministic engine enforces the rules.**
It works with **Claude Code**, **GitHub Copilot** (agent mode) and **Gemini CLI**, on any tech stack.

This folder contains only the framework. Copy it into your own repository, fill in a few project-specific files, and you
are ready to run your first requirement.

```
You ──/aidlc-run ABC-001──► AI assistant (Claude, Copilot, Gemini) ──next / complete──► aidlc.py engine ──► .aidlc/runs/ABC-001/
 ▲                              │ does stage work                                   │ state, gates,        (state, audit log,
 └──── approve in YOUR terminal ┴────────────── STOP at G1 / G2 / G3 ◄──────────────┘ checks, audit         approvals, artifacts)
```

## Lifecycle
```
INTAKE → ANALYZE ─[G1 spec]→ DESIGN ─[G2 design]→ PLAN → IMPLEMENT → TEST → REVIEW ─[G3 raise MR]→ MR → DONE (sealed)
```
| Gate | The human reviews | Approving means |
|---|---|---|
| **G1** | `spec.md`: what will be built, acceptance criteria, open questions | "Yes, this is the right thing to build." |
| **G2** | `design.md`: how it will be built, affected files, risks | "Yes, build it this way." |
| **G3** | `review.md` (plus the code and `test-report.md`) | "Yes, raise the merge request." |

### Routes: not every requirement needs every gate
Each requirement picks a **route** with `profile:` in its front matter. The route says which stages and gates its run has.
```
full  (default)  ANALYZE ─[G1]→ DESIGN ─[G2]→ PLAN → IMPLEMENT → TEST → REVIEW ─[G3]→ MR
quick            ANALYZE ──────────────────→ PLAN → IMPLEMENT → TEST → REVIEW ─[G3]→ MR   (≤ 5 files, 300 lines, 4 tasks)
```
- **Use `quick` only for small, low-risk changes**: wording, one rule tweak, a small addition to one screen, a bug fix.
  Never for new roles or permissions, money, personal data, security, or changes to existing rules or stored data.
- **Some stages are never skipped**, on any route: ANALYZE (the acceptance criteria), PLAN (the scope fence), TEST (the
  engine runs the tests), REVIEW, and G3 (a human sees the code before the MR). The engine refuses a route without them.
- **Without G1, the AI must clarify first.** Before finishing the spec it asks you the open questions that change behaviour.
- **A human picks the route, never the AI.** `/aidlc-requirement` suggests one with a reason; whoever commits the
  requirement decides. To change a running requirement's route, run in your own terminal:
  `python tools/aidlc/aidlc.py reroute ABC-001 full --reason "touches how balances are counted"`.
  Moving to a heavier route takes the run back to the first gate or stage it hasn't been through.
- **A `quick` run that grows too big fails its checks** until a human reroutes it.
- Define your own routes in `.aidlc/config.json` (see `.aidlc/config.notes.md`). List them with `python tools/aidlc/aidlc.py routes`.

### Going back to an earlier stage
If a later stage shows an earlier document was wrong (for example IMPLEMENT finds the plan missed a file), the AI does
not start a new requirement and does not edit the old document in place. It reopens that stage of the **same run**:
```
python tools/aidlc/aidlc.py revise ABC-001 --stage PLAN --reason "plan missed src/orders/OrderMapper.cs" --client <you>
```
- The run goes back to that stage in REWORK, with the reason in `feedback.md`. Every later stage runs again; task commits
  already made still count.
- It can reopen any earlier stage that writes a document (ANALYZE, DESIGN, PLAN, IMPLEMENT, TEST, REVIEW), never a gate.
- **If it goes back past a gate you approved, that approval is removed** and you approve it again. Going back to PLAN or
  later before G3 needs no human step.
- It can't go back while a gate waits for you, while the run is BLOCKED or halted, after it is DONE, or with uncommitted
  edits. After `budgets.max_revisions_per_run` (default 3) the run is BLOCKED; `unblock` resets the count.

### Plan scope: hard fence or warnings
`enforce_plan_scope` in `.aidlc/config.json` decides what happens when the AI changes a file the plan doesn't list.
- `true` (default): the guard blocks it live and it fails `complete`, `check` and CI. If the plan really missed a file,
  the AI reopens PLAN with `revise`.
- `false`: in IMPLEMENT and TEST the AI may change any non-protected file. Files outside the plan show as **warnings**
  at REVIEW, `check` and in the G3 summary, so you see them before approving.

Protected paths, secrets, test integrity and size limits are enforced either way.

### Optional commands (from Spec Kit)
| Command | What it does | When |
|---|---|---|
| `/aidlc-clarify <ID>` | Asks up to 5 targeted questions and records the answers in the draft or spec | Before G1, or before PLAN on `quick` (the ANALYZE stage does it automatically on routes without G1) |
| `/aidlc-analyze <ID>` | **Read-only** consistency report across requirement, spec, design, plan, tests and review: coverage, contradictions, ambiguity, principle violations | Any time, especially before approving a gate |
| `python tools/aidlc/aidlc.py trace <ID>` | Deterministic AC → task → commit → test-report matrix | Any time |
| `python tools/mdread/mdread.py <ID> spec` (or `/aidlc-read`, once installed) | Opens a requirement or run artifact as a page that reads itself aloud. No AI tokens | Before approving a gate, when a document is long |

The project's non-negotiable rules live in `.aidlc/context/principles.md` (Spec Kit calls this a constitution). Every
stage reads it, DESIGN checks against it, and REVIEW reports on it.

- **Approvals are bound to the artifact.** Each one is tied to the SHA-256 of the approved file, and G3 is also tied to the
  commit. Any later change revokes it.
- **Rejecting sends the run back.** Your comment goes into `feedback.md`, and the AI must address it.
- **The engine does what can't be left to the AI.** It runs the tests itself, checks that every change stays inside the
  approved plan, scans for secrets and skipped tests, and keeps a hash-chained audit log. At the end, it seals the whole run
  into `.aidlc/records/<ID>/` on the feature branch.

## Who does what
| Actor | Responsibility |
|---|---|
| **Human (product)** | Writes requirements in `requirements/`, answers open questions |
| **Human (developer / lead)** | Starts runs, reviews artifacts, approves or rejects G1/G2/G3 **in their own terminal**, pushes, merges |
| **AI assistant** | Writes the spec, design, plan, code, tests, review and MR text. Asks the engine what to do next |
| **`tools/aidlc/aidlc.py`** | State machine, stage checks, hash-bound approvals, audit log, scope fence, locks, budgets, kill switch, sealing |
| **Hooks + CI** | Claude hooks (block out-of-scope edits), git pre-push `verify`, CI `verify`: the backstop for every client |

---

## What's in this kit

| Path | What it is | Do you change it? |
|---|---|---|
| `tools/aidlc/aidlc.py` (+ `tests/`) | The engine. Python standard library only, no LLM calls | **No** |
| `.aidlc/skills/*.md` | Tool-neutral stage instructions (the AI's playbook) | Rarely |
| `.aidlc/templates/*.md` | Templates for spec, design, plan, test report, review, MR | Rarely |
| `.aidlc/context/project.md` | Your stack, folder layout, commands and conventions. **Every stage reads it** | **Yes, required** |
| `.aidlc/context/principles.md` | Your non-negotiable MUST / MUST NOT rules (Spec Kit's "constitution"). Every stage reads it | **Yes**: replace the examples |
| `.aidlc/config.json` | Project name, test command, limits, gates' required sections | **Yes**: `project`, `test_command` |
| `.aidlc/config.notes.md` | Explains every setting in `config.json` | No |
| `.aidlc/policies/guardrails.json` | Protected paths, denied commands, secret / skipped-test / redaction patterns | Review it; adjust for your stack |
| `.aidlc/runs/.gitkeep` | Placeholder for live run state (git-ignored) | No |
| `.claude/settings.json` | Claude Code permissions and the guard / audit hooks | Add your build and test commands |
| `.claude/skills/` | `/aidlc-run`, `/aidlc-status`, `/aidlc-requirement`, `/aidlc-clarify`, `/aidlc-analyze` for Claude Code | No |
| `.github/copilot-instructions.md`, `.github/prompts/` | Copilot adapter (`/aidlc-run`, `/aidlc-status`, `/aidlc-clarify`, `/aidlc-analyze` prompts) | No |
| `.vscode/settings.json` | Stops Copilot auto-approving human-only commands | Optional: add your build/test commands |
| `.gemini/settings.json`, `.gemini/commands/` | Gemini CLI adapter: guard / audit hooks and the five `/aidlc-*` commands | No |
| `docs/gemini-user-policy.toml` | Optional per-user Gemini policy that denies human-only commands | Optional: copy to `~/.gemini/policies/` |
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | Rules every AI agent follows in this repo | Rarely |
| `requirements/_TEMPLATE.md`, `requirements/README.md` | How to write a requirement, and the index | Fill the index as you go |
| `.githooks/pre-push` | Runs `aidlc.py verify` before every push of an `aidlc/*` branch | No |
| `.gitlab-ci.yml`, `.gitlab/CODEOWNERS` | CI backstop (engine tests + `verify` on every MR) and owners | **Yes**: build job, owner groups |
| `.gitignore`, `.gitattributes` | AIDLC entries (run state ignored, records kept with LF) | Merge with your own |
| `docs/ARCHITECTURE.md`, `docs/GUARDRAILS.md`, `docs/REVIEW-NOTES.md` | How it works, every guardrail, known limitations | No (read them) |
| `tools/aidlc-init/` (optional) | `/aidlc-init`: reads your repositories and drafts `project.md`, `principles.md` and config suggestions into `drafts/context/` for you to review. See `tools/aidlc-init/README.md` | No. To get `/aidlc-init`, copy the files in `tools/aidlc-init/install/` into `.claude/`, `.gemini/` and `.github/` |
| `tools/mdread/` (optional) | Read-aloud viewer: opens any `.md` file or run artifact as a page that reads itself aloud. Standard Python only; uses no AI tokens. See `tools/mdread/README.md` | No. To get `/aidlc-read`, copy the files in `tools/mdread/install/` into `.claude/`, `.gemini/` and `.github/` |

---

## Prerequisites
- **Git**
- **Python 3.9+** on the PATH as `python` (on Windows, `py` also works for the engine; see Troubleshooting for hooks)
- Your project's own toolchain (the SDK or runtime that builds and tests your code)
- **Claude Code** and/or **VS Code with GitHub Copilot** (agent mode, prompt files enabled) and/or **Gemini CLI**
  (0.72 or later, with hooks enabled, started from the repository root)

## Setup (once per repository)

### 1. Copy the kit into the root of your repository
The kit contains hidden folders (`.aidlc`, `.claude`, `.gemini`, `.github`, `.githooks`, `.gitlab`, `.vscode`), so copy *everything*,
including dot-files. Do this on `main` with a clean working tree.

PowerShell:
```powershell
Copy-Item -Path "<path-to>\aidlc-starter-kit\*" -Destination "<your-repo>" -Recurse -Force
Copy-Item -Path "<path-to>\aidlc-starter-kit\.*" -Destination "<your-repo>" -Recurse -Force
```
Git Bash / macOS / Linux:
```bash
cp -R <path-to>/aidlc-starter-kit/. <your-repo>/
```
If your repository **already has** a `.gitignore`, `.gitattributes`, `.github/`, `.vscode/settings.json`, `CLAUDE.md`,
`AGENTS.md`, CODEOWNERS or CI file, **merge** the kit's content into yours instead of overwriting it. The AIDLC lines in
`.gitignore` and `.gitattributes` are required: run state must stay out of git, and sealed records must keep LF line endings,
or their hashes won't match on other machines.

For a brand-new project:
```powershell
mkdir my-project; cd my-project
git init -b main
# copy the kit in as above
```

### 2. Describe your project in `.aidlc/context/project.md` (required)
Replace every `<...>` placeholder: product, tech stack, **build / test / run commands**, folder layout, engineering defaults,
conventions, and the package allow-list. Be concrete. The AI follows this file at every stage, and the more it says, the
fewer questions and surprises you get at G1 and G2.

**Shortcut:** install `/aidlc-init` (see `tools/aidlc-init/README.md`) and run it. It reads your repositories, asks a
few questions, and drafts `project.md`, `principles.md` and suggested settings for steps 3 and 4 into `drafts/context/`.
You review the drafts and move them into place.

### 3. Set the engine config in `.aidlc/config.json` (required)
- `project`: your project's name.
- `test_command`: the command that runs your whole test suite from the repo root, for example `dotnet test src/MyApp.sln`,
  `npm test`, `mvn -q test` or `pytest -q`. **The starter value fails on purpose**, so you can't forget it.
  No tests in the project yet? See [No existing tests?](#no-existing-tests) below first.
- Check `limits` (files, lines and tasks per run) and `base_branch`.
- Leave `mr.ai_may_push_feature_branch` as `false` until your team is comfortable. When it's `true`, the AI may push the
  feature branch itself. It never merges either way.

Every setting is explained in `.aidlc/config.notes.md`.

#### No existing tests?
In TEST the engine runs `test_command` itself and fails the stage on a non-zero exit. REVIEW won't start without a
passing run. With no tests at all, most runners fail: `pytest` exits 5 when it finds no tests, a default `npm test`
exits 1, and `dotnet test` / `mvn test` fail without a test project. So a run can't get past TEST.

1. **Add a test project once, as part of setup, not through an AIDLC run.** Add your stack's test framework
   (xUnit/NUnit, Jest/Vitest, pytest, JUnit…), write one real smoke test, and check that the suite passes. Commit it
   with the kit. A framework setup touches many files and doesn't match any acceptance criterion, so it doesn't fit a run's
   plan or limits.
2. **Point the kit at it:** set `test_command` here, describe where tests live in `.aidlc/context/project.md`, match
   `test_file_globs` in step 5, allow the command in step 4, and use it in CI in step 6.
3. **Let AIDLC grow the tests.** In TEST, the AI must add a test for every acceptance criterion that has none. It can only
   write files in the plan's `allowed_files`, so at PLAN make sure the test files are listed. Coverage grows with each
   requirement.

Not sure how to do step 1? Paste this prompt into your AI assistant:
```text
Add a test setup to this repository. There are no tests yet.
1. Find the language, framework and build tool. Pick the standard test framework for them.
2. Create a test project or folder the usual way for this stack. Add only what tests need (dependencies, config).
3. Write 1-3 small real tests for existing code: no empty or always-true asserts, no skips.
4. Run the tests from the repo root until they pass. Don't change application code to make them pass.
5. Don't edit .aidlc/, .claude/, .gemini/, .github/, .gitlab*, tools/aidlc/. Don't commit.
6. At the end, list:
   - the files you added or changed
   - the exact test command (for test_command in .aidlc/config.json)
   - the glob for the test files (for test_file_globs in .aidlc/policies/guardrails.json)
   - the skip syntax of the framework (for test_skip_patterns)
   - one line for .aidlc/context/project.md about where tests live and how they're named
```
Review what it added, paste the listed values into those files yourself, and commit.

**Don't** set `test_command` to `exit 0` or `echo ok`. The engine would pass it, but that removes the TEST guardrail.

**If automated tests really aren't possible yet** (for example, legacy code with no harness), make `test_command` at
least run the build (and a linter if you have one), so a broken compile still blocks the run. Say so in
`.aidlc/context/principles.md`. In `test-report.md`, give the manual check for each acceptance criterion so reviewers
know the evidence is manual. Treat this as temporary.

### 4. Allow your build and test commands for the AI
- **Claude Code:** add them to `permissions.allow` in `.claude/settings.json`, for example `"Bash(npm test:*)"` or
  `"Bash(dotnet build:*)"`. Otherwise Claude asks for permission every time.
- **Copilot:** optionally add them to `chat.tools.terminal.autoApprove` in `.vscode/settings.json`.
- **Gemini CLI:** approve them when asked ("allow always" for this session), or add a per-user `allow` rule in
  `~/.gemini/policies/`. Never start Gemini with `--yolo` for AIDLC work.

### 5. Review the guardrails (recommended)
In `.aidlc/policies/guardrails.json`:
- **`protected_paths`:** add files the AI must never touch, such as production config, deployment manifests or secrets.
- **`test_file_globs`:** make sure they match where your tests live. The engine uses them to detect deleted or hollowed-out tests.
- **`test_skip_patterns`:** add your test framework's "skip" syntax if it isn't listed.

### 6. Set up CI and owners (recommended)
- **GitLab:** in `.gitlab-ci.yml`, replace the `app-test` job's image and script with your build and test. The two
  `aidlc-*` jobs work as they are. In `.gitlab/CODEOWNERS`, replace the `@groups` with real users or groups, and protect `main`
  so merges need approval.
- **GitHub:** there is no workflow file in the kit. Create one that runs on pull requests, with full history
  (`fetch-depth: 0`), and runs:
  `python tools/aidlc/aidlc.py verify --ci --branch <PR branch> --base origin/<target branch>`.
  Move `CODEOWNERS` to `.github/CODEOWNERS`, drop the `[section]` headers, and enable branch protection.

### 7. Commit, enable the hook, and self-test
```powershell
git add -A
git commit -m "Add AIDLC framework"
git config core.hooksPath .githooks                     # each developer, once per clone: enables the pre-push verify gate
python -m unittest discover -s tools/aidlc/tests -v      # engine self-test: 30 tests, all should pass
```
Push `main`. Every developer who clones the repo runs the `git config core.hooksPath .githooks` line once.

---

## Your first requirement

### 1. Write it
Pick an ID prefix for your team, for example `PAY-` or `CRM-`. IDs must look like `ABC-001`.
- **With help:** in Claude Code run `/aidlc-requirement <your idea in one line>`. It interviews you in plain language and
  saves a draft to `drafts/requirements/<ID>.md`.
- **By hand:** copy `requirements/_TEMPLATE.md` to `requirements/<ID>.md` and fill it in. Write *who*, *what* and *why* in
  business words, not technology. Add examples, especially borderline ones, and list anything still undecided.

Then a human:
1. Moves the draft (don't copy it) to `requirements/<ID>.md`, and adds a row to `requirements/README.md`.
2. Commits and pushes on `main`: `git add requirements && git commit -m "Add <ID> requirement"`.
3. Makes sure `git status` is clean. **A run won't start with uncommitted changes.**

### 2. Run it
| Client | Command |
|---|---|
| Claude Code | `/aidlc-run ABC-001` |
| Copilot (agent mode) | Run the prompt `/aidlc-run` and enter `ABC-001` |
| Gemini CLI (from the repo root) | `/aidlc-run ABC-001`. The first time, accept the project's hooks when Gemini asks |

The AI works through the stages and **stops at each gate**. Review the file it names, then **in your own terminal**
(PowerShell or Windows Terminal; in Git Bash use `winpty python ...`):
```powershell
python tools/aidlc/aidlc.py approve ABC-001 G1
python tools/aidlc/aidlc.py reject  ABC-001 G1 --comment "AC3 must say calendar days"
```
Then run `/aidlc-run ABC-001` again to continue. You can resume from any client, at any time.

### 3. Raise and merge the MR
After G3 the engine seals the run and prints the push command. Push the `aidlc/<ID>` branch, open a merge request (pull
request on GitHub) with `.aidlc/records/<ID>/artifacts/mr.md` as the description, review it, and **merge it yourself**.
A requirement that `depends_on` another one can only start after that one's sealed record is merged into `main`.

## Human-only commands
The AI is blocked from running these. Run them in your own terminal.
| Command | Purpose |
|---|---|
| `python tools/aidlc/aidlc.py approve <ID> <G1/G2/G3>` | Approve a gate (asks for confirmation) |
| `python tools/aidlc/aidlc.py reject <ID> <gate> --comment "..."` | Reject and send feedback to the AI |
| `python tools/aidlc/aidlc.py unblock <ID>` | Clear BLOCKED after repeated failed checks |
| `python tools/aidlc/aidlc.py unlock <ID>` | Release a run lock held by another client |
| `python tools/aidlc/aidlc.py halt --reason "..."` / `unhalt` | Kill switch for all AI runs |
| `python tools/aidlc/aidlc.py reroute <ID> <route> --reason "..."` | Move a run to another route (asks for confirmation) |
| `python tools/aidlc/aidlc.py status` | Show all runs (also `/aidlc-status`) |

---

## Troubleshooting and tips
- **"Working tree has uncommitted changes."** Commit or stash everything on `main` before starting or resuming a run. Drafts
  in `drafts/` are git-ignored, so they don't count.
- **The AI says a command or edit was "blocked by AIDLC guardrail".** That is the guard working. The AI must stay inside
  the stage's allowed files and must not run network commands like `curl`. If the block is wrong for your project, a human
  changes `guardrails.json` on `main`, in a separate reviewed commit.
- **A problem found in REVIEW can't be fixed in REVIEW.** In that stage the engine lets the AI write only `review.md`. To
  fix code, the AI reopens IMPLEMENT with `revise`, and the fix is made and tested again. If the AI only lists the issue
  and you want it fixed, **reject G3** with a comment.
- **The AI says the plan (or spec) is missing something.** It should run `revise <ID> --stage PLAN` (or `ANALYZE`), not
  ask you to edit files or start a new requirement. See "Going back to an earlier stage".
- **A run is BLOCKED.** It failed the same stage's checks 5 times, or went back to earlier stages more than
  `max_revisions_per_run` times. Look at the errors (`/aidlc-status`), then run `unblock`.
- **The hooks don't start on Windows.** In `.claude/settings.json` (or `.gemini/settings.json`), change `python` to
  `py`, or to the full path of `python.exe`.
- **Gemini blocks every edit with "can't open file ... aidlc.py".** Gemini was started outside the repository root.
  Quit and start `gemini` from the root, where `.gemini/` is. Use `/hooks panel` to check that `aidlc-guard` and
  `aidlc-log` are listed and enabled.
- **The requirement changed after the run started.** The engine notices and restarts the run at ANALYZE.
- **Keep requirements small.** A run is limited to 12 tasks, 30 files and 3000 changed lines by default. If the plan is too
  big, split the requirement.
- **Answer open questions early.** Anything under "Still to decide" in a requirement comes back as an open question at G1
  (or, on `quick`, as a clarify question before planning). `/aidlc-clarify <ID>` asks them up front.
- **A `quick` run hits `max-files` / `max-lines` / too many tasks.** The change is bigger than the route allows. Either
  split the requirement, or reroute: `python tools/aidlc/aidlc.py reroute <ID> full --reason "..."`.

## Learn more
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): layers, sequence diagram, Claude vs Copilot vs Gemini.
- [docs/GUARDRAILS.md](docs/GUARDRAILS.md): every guardrail and where it's enforced.
- [docs/REVIEW-NOTES.md](docs/REVIEW-NOTES.md): known limitations and trade-offs. Read these before relying on AIDLC
  for audit purposes.
