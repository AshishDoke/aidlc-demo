# Consistency analysis: are the artifacts telling the same story?

Used by the `/aidlc-analyze <ID>` command, and as a self-check in PLAN and REVIEW. Modelled on Spec Kit's `analyze`.
(Not to be confused with the ANALYZE *stage*, which writes the spec.)

**This is strictly read-only.** Do not edit any file, do not commit, do not call `complete`. Output a report in chat.
The fix for anything you find goes through the normal flow: the current stage's output, a human `reject` of a
gate, or a human `reroute`.

## Steps
1. Run `python tools/aidlc/aidlc.py trace <ID>`. It prints, deterministically:
   the ACs in `spec.md`, the tasks in `plan.md` and what they cover, which tasks have a `[<ID>][Tn]` commit,
   and whether each AC appears in `test-report.md` and `review.md`. Its `issues` list is authoritative.
2. Read whichever of these exist in `.aidlc/runs/<ID>/artifacts/` (or `.aidlc/records/<ID>/artifacts/` for a
   sealed run): `requirement.md`, `spec.md`, `design.md`, `plan.md`, `implementation-notes.md`, `test-report.md`,
   `review.md`, plus `.aidlc/context/principles.md` and `.aidlc/context/project.md`.
   Missing artifacts are normal: the run may not be there yet, or its route skips DESIGN.
3. Look for these problems (judgement, beyond what `trace` checks):
   | Category | Examples |
   |---|---|
   | **Coverage** | A sentence of the requirement that maps to no scope item, AC, out-of-scope line or open question. A user story with no AC. |
   | **Contradiction** | Spec says "calendar days", design counts working days. Plan touches a file the design didn't list. |
   | **Ambiguity** | Vague words with no number or rule ("fast", "recent"). Open questions whose assumption silently became an AC. |
   | **Duplication** | Two ACs that test the same behaviour in different words. |
   | **Principles** | Anything that breaks a MUST in `principles.md` (for example a new dependency, a skipped test layer). These are always CRITICAL. |
   | **Scope/route fit** | `allowed_files` broader than the affected files; a `quick` run whose spec touches roles, money, personal data, security or existing rules. |
   | **Drift** | Code or tests (`git diff <base_sha>..aidlc/<ID>`) doing something no AC asks for. |
4. Report in chat, in this shape, at most 30 findings (most severe first):

   ```
   ## Consistency report: <ID> (<route>, at <stage>)
   | # | Severity | Category | Where | Finding | Suggested fix |
   |---|---|---|---|---|---|
   | 1 | CRITICAL | Principles | design.md §Approach | ... | ... |

   Coverage: <n>/<m> ACs planned · <n> committed · <n> in test report
   Next step: <one line: e.g. "safe to continue", or "ask the human to reject G2 with: ...">
   ```
   Severity: **CRITICAL** (breaks a principle, or an AC will not be built or tested), **HIGH** (contradiction or
   ambiguity that changes behaviour), **MEDIUM** (coverage or wording gaps), **LOW** (style, duplication).
5. If the run is waiting at a gate and you found CRITICAL or HIGH problems, give the human a ready-to-paste
   `reject` command with a comment listing them. Never run it yourself.
