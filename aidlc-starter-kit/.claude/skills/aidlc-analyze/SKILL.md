---
name: aidlc-analyze
description: Read-only consistency check across an AIDLC run's requirement, spec, design, plan, tests and review (like Spec Kit's analyze) - coverage gaps, contradictions, ambiguity, principle violations. Use when the user says "/aidlc-analyze <ID>", "check consistency of ABC-00x", or "are the artifacts consistent".
---

# AIDLC consistency analysis (Claude Code adapter)

Your client id is `claude-code`. The requirement ID is the argument the user gave; if none, ask for it.

1. Read `.aidlc/skills/consistency.md` and follow it exactly.
2. Start with `python tools/aidlc/aidlc.py trace <ID>` (read-only).
3. **Do not modify any file, commit, or call `complete`.** The output is a report in chat.
4. If the run waits at a gate and you found CRITICAL or HIGH problems, give the user the exact `reject` command to
   run in **their own terminal**. Never run it yourself.
