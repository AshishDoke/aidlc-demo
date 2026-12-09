---
agent: agent
description: Read-only consistency check across an AIDLC run's artifacts (coverage, contradictions, ambiguity, principles)
---

# AIDLC consistency analysis (GitHub Copilot adapter)

Requirement ID: ${input:reqId:Requirement ID, e.g. ABC-001}

1. Read [.aidlc/skills/consistency.md](../../.aidlc/skills/consistency.md) and follow it exactly.
2. Start with `python tools/aidlc/aidlc.py trace ${input:reqId}` (read-only).
3. **Do not modify any file, commit, or call `complete`.** Report in chat.
4. Never run `aidlc.py approve | reject | reroute | unblock | unlock | halt | unhalt`. If the run waits at a gate
   and you found CRITICAL or HIGH problems, give the human the exact `reject` command for their own terminal.
