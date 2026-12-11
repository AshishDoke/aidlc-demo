# Review notes and known limitations

Written for reviewers (Codex, Copilot, humans). These are deliberate trade-offs or open gaps. Please challenge them.

## Trust boundary
1. **Local approvals are deterrents, not proof.** The agent runs as the same OS user as the human. The engine
   refuses human-only commands inside Claude Code (`CLAUDECODE` env) and without a TTY, and Claude's permissions deny
   them. But a determined process on the same machine could forge `approvals.json` and recompute the hash chain.
   **Enterprise fix:** source approvals from GitLab MR approvals or Jira transitions (server-side identity), and have
   CI `verify` check those, not the local file. The `do_decision()` function is the single place to swap in.
2. **The hash chain is tamper-evident, not tamper-proof.** Anyone with write access can rebuild the whole chain.
   Fix: anchor the last hash externally (a signed commit, a CI artifact, or a GitLab MR note) at every gate.
3. **Copilot has no pre-edit hook here.** Scope violations are caught at `complete` and in CI, not prevented. If
   your VS Code version supports agent hooks, wire them to `aidlc.py guard` the same way as Claude.
4. **The Bash deny patterns are best-effort regexes.** Obfuscated commands can evade them. They are defence in depth,
   and `verify` in CI is the authoritative check.

## Functional gaps
5. Jira intake is implemented but disabled and untested against a live instance (no `depends_on` from issue links).
6. MR creation is left to the human by default (`mr.ai_may_push_feature_branch: false`). When enabled, the engine suggests `glab mr create` (GitLab); on GitHub, open the pull request yourself.
7. There are no token or cost budgets. Clients don't report usage to the engine. Only failed-attempt budgets exist.
8. The separation of duties check (requester ≠ approver) isn't enforced locally: one person can raise a requirement
   and approve its gates. Enforce it in GitLab/GitHub MR approval rules.
9. `.vscode/settings.json` terminal auto-approve keys follow the current Copilot feature. Verify them against your
   VS Code version. The prompt file front matter uses `agent: agent` (older versions use `mode: agent`).
10. Claude hook commands use `python "$CLAUDE_PROJECT_DIR/..."`. On Windows, if hooks fail to start, change `python`
    to `py`, or use an absolute path.
11. Sealed records include `test-output.log`. On large suites, consider truncating it or storing it as a CI artifact.

## Routes (profiles)
12. **The route is only as trustworthy as the review of the requirement commit.** Whoever commits `profile: quick`
    removes G1 and G2 for that run. Locally nothing stops one person writing and committing it. Enforce a tech-lead
    approval on `requirements/` in GitLab/GitHub, and consider a CI rule that flags `quick` requirements touching
    sensitive areas.
13. **`/aidlc-requirement` suggests a route from business signals only.** It can't know the code size. The route's
    size limits are the backstop: a `quick` run that grows past them fails its checks until a human reroutes it.
14. **A human `reroute` event in the audit log is trusted like an approval.** It has the same weakness as item 1:
    someone who can rebuild the hash chain can forge it. The same enterprise fix applies.
15. **`verify` compares the sealed requirement's route with the base branch.** If someone later edits that
    requirement's `profile` on `main`, re-verifying the old branch fails. That is deliberate: the record must match
    the human-owned source.
16. **Clarify and consistency checks are prompts, not engine checks.** Only the deterministic part (`trace`, and AC
    coverage in PLAN) is enforced. The quality of the questions and findings depends on the model.

## Gemini CLI
17. **Project-level Gemini policies don't work yet.** Gemini CLI 0.72 ignores `.gemini/policies` (upstream issue
    #18186), so the repository can't ship a policy-engine deny list. The BeforeTool hook and the engine's `GEMINI_CLI`
    refusal cover it; `docs/gemini-user-policy.toml` is an optional per-user extra layer.
18. **Gemini hooks run from the session's working directory** and call `python tools/aidlc/aidlc.py` with a relative
    path. Start Gemini from the repository root. Started elsewhere, Python can't find the engine and exits with 2,
    which blocks every write and shell call (fails closed, with a "can't open file" message).
19. **Gemini fingerprints project hooks.** The first time, and after any change to `.gemini/settings.json`, Gemini
    asks the user to trust the hooks, and the folder must be trusted. If the user declines, or disables hooks with
    `/hooks disable-all`, Gemini is in the same position as Copilot: violations are caught at `complete` and in CI.
20. **Never use `--yolo` with AIDLC.** The hooks still run, but every other tool call is auto-approved.
21. Gemini's interactive shell (`tools.shell.enableInteractiveShell`) is switched off for this project, because with
    a pseudo-terminal the engine's TTY check alone could not tell a human from the agent. The `GEMINI_CLI`
    environment check is the main barrier either way.

## How to verify the engine
```
python -m unittest discover -s tools/aidlc/tests -v
```
30 tests cover: the full lifecycle to a sealed record plus CI verify, approval revocation on edit, rejection
feedback, the BLOCKED budget, scope violation, secret and skipped-test detection, failing tests, audit tampering,
guard decisions, refusing approval inside an agent session, the kill switch, the dependency gate, requirement
source drift, and for routes: the quick route end to end with CI verify, route tampering in the sealed requirement
and in the sealed state, the quick route's size limits (with the sealed record left out of the line count), unknown and invalid routes, escalating and downgrading with
`reroute` (and verify afterwards), `reroute` being human-only, plans covering unknown ACs, `trace`, `routes`, the
principles file as a stage input, front-matter comments, and for Gemini CLI: the guard with Gemini's tool names,
refusing human-only commands when `GEMINI_CLI` is set, and AfterTool audit logging.
