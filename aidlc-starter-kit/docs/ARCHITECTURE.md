# AIDLC architecture

## Design principle
**Judgement goes to the AI. Rules go to deterministic code.** An LLM following a prompt will eventually
skip a step. So every rule that must hold, on Claude, Copilot and Gemini, is enforced by `aidlc.py`, hooks or CI,
and never only by a prompt.

## Layers
```mermaid
flowchart TB
  H[Human<br/>run · approve · merge] --> AI
  J[requirements/*.md or Jira] --> E
  subgraph AI[AI assistants: judgement]
    C[Claude Code<br/>skill + hooks]
    P[Copilot agent<br/>prompt file]
    GM[Gemini CLI<br/>command + hooks]
    S[.aidlc/skills/*.md<br/>shared stage skills]
  end
  AI -- next / complete / check / log --> E
  subgraph E[aidlc.py engine: deterministic]
    T[Transitions] --- G[Gates] --- GU[Guard] --- A[Audit]
  end
  E --> R[(.aidlc/runs/ID<br/>state · audit · approvals · artifacts)]
  R -- seal --> REC[(.aidlc/records/ID<br/>committed evidence)]
  REC --> V[pre-push + GitLab CI verify]
  V --> MR[Merge request<br/>human merges]
  H -. approve/reject in own terminal .-> G
```

## Orchestration: driver vs brain
| Part | Where | Does |
|---|---|---|
| Loop driver | `aidlc-run` skill (Claude) / `aidlc-run.prompt.md` (Copilot) / `.gemini/commands/aidlc-run.toml` (Gemini), all pointing at `.aidlc/skills/orchestrator.md` | Calls `next`, does the stage work, calls `complete`, and stops when told |
| Brain | `aidlc.py next` / `complete` | Decides the stage, validates output, opens gates, logs, resumes |

Nothing runs in the background. The loop moves while an assistant session is open. When a gate is approved,
`/aidlc-run <ID>` resumes from `state.json`. (A headless `claude -p "/aidlc-run ABC-001"` triggered from CI is a
possible extension and needs no design change.)

## Sequence (one requirement)
```mermaid
sequenceDiagram
  actor U as You
  participant AI as AI assistant
  participant E as aidlc.py
  participant F as Repo files
  U->>AI: /aidlc-run ABC-001
  AI->>E: next ABC-001
  E->>F: intake requirement.md, create branch, state.json
  E-->>AI: DO_STAGE ANALYZE
  AI->>F: write spec.md
  AI->>E: complete ANALYZE
  E->>F: check sections, save state, audit
  E-->>AI: STOP awaiting G1
  AI-->>U: please review + approve
  U->>E: approve ABC-001 G1 (own terminal)
  E->>F: approvals.json (bound to spec hash), audit
  U->>AI: /aidlc-run ABC-001 (resume)
  AI->>E: next → DESIGN … PLAN … IMPLEMENT … TEST … REVIEW → G3 → MR
  E->>F: seal → .aidlc/records/ABC-001 + commit
```

## Engine responsibilities (`tools/aidlc/aidlc.py`)
1. **State**: the only writer of `state.json` (atomic write + replace).
2. **Transitions**: the run's **route** (`profiles` in config.json, picked by the requirement's `profile:`) is a
   validated subset of the lifecycle, stored in `state.json` at intake. G1 and DESIGN+G2 may be left out; ANALYZE,
   PLAN, IMPLEMENT, TEST, REVIEW, G3 and MR never. Gates can only be passed by `approve`; the route can only be changed
   by a human `reroute`, which moves the run back to the first unmet gate or stage when the new route is heavier.
   The AI may move the run backwards with `revise` (an earlier stage of the same run, with a reason): later stages run
   again, approvals at or after that stage are removed, and a per-run budget (`max_revisions_per_run`) ends in BLOCKED.
3. **Stage exit checks**: required sections, numbered ACs, plan JSON and AC coverage, one tagged commit per task,
   tests run by the engine itself, the guardrail scan, and no commits after G3.
4. **Approvals**: human-only (TTY required, refused inside Claude Code), bound to the artifact hash (G3 also to HEAD),
   and revoked automatically if the artifact or commit changes.
5. **Audit log**: append-only JSONL, SHA-256 hash chain, secrets redacted, actor = `ai:<client>/<model>` | `human:<git user>` | `engine`.
6. **Guard**: scope fence for Claude and Gemini CLI hooks. The same rules are re-checked from the git diff for every
   client, measured from the merge-base with `base_branch`. With `enforce_plan_scope: false`, files outside the plan are
   allowed and reported as warnings instead; protected paths stay blocked.
7. **Resume**: idempotent `next`. Re-validates the branch, approvals and requirement source. Derives task progress from
   `[ID][Tn]` commit tags.
8. **Concurrency and safety**: per-run lock with expiry, failed-attempt budget → BLOCKED, `HALT` kill switch.
9. **Seal and verify**: copies the run into `.aidlc/records/<ID>/`, commits it, and `verify` re-checks everything in CI.
   `verify` requires exactly the gates of the route a human chose: it reads the route from the sealed requirement
   (which must match the base branch) plus human `run.rerouted` audit events, never from `state.json`.
10. **Traceability**: `trace` prints the AC → task → commit → test report → review matrix (read-only). It backs the
   `/aidlc-analyze` consistency check and the PLAN/REVIEW self-checks.

## Data written per run
```
.aidlc/runs/ABC-001/                (git-ignored, local working state)
  state.json   approvals.json   audit.jsonl   .lock
  artifacts/ requirement.md spec.md design.md plan.md implementation-notes.md
             test-report.md test-output.log guardrail-report.json review.md mr.md feedback.md
.aidlc/records/ABC-001/             (same files, sealed and committed on the feature branch)
```
Why two places: the live state must survive branch switches (so it's git-ignored), while the evidence must travel with
the MR (so it's committed).

## Claude vs Copilot vs Gemini
| Concern | Claude Code | Copilot (VS Code agent) | Gemini CLI |
|---|---|---|---|
| Entry | `.claude/skills/aidlc-run` | `.github/prompts/aidlc-run.prompt.md` | `.gemini/commands/aidlc-run.toml` |
| Rules | `CLAUDE.md` → `AGENTS.md` | `.github/copilot-instructions.md` → `AGENTS.md` | `GEMINI.md` + `AGENTS.md` (both loaded via `context.fileName`) |
| Pre-edit blocking | PreToolUse hook `aidlc.py guard` | none: caught at `complete` and in CI | BeforeTool hook `aidlc.py guard` (same code; Gemini tool names `write_file`, `replace`, `run_shell_command` are mapped) |
| Tool-level logging | PostToolUse hook `aidlc.py hook-log` | stage events + git diff only | AfterTool hook `aidlc.py hook-log --client gemini-cli` |
| Human-only commands | `permissions.deny` + engine refuses when `CLAUDECODE` is set + TTY check | terminal auto-approve disabled (`.vscode/settings.json`) + TTY check | guard hook + engine refuses when `GEMINI_CLI` is set + TTY check (interactive shell disabled); optional user policy `docs/gemini-user-policy.toml` |
