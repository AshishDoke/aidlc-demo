---
agent: agent
description: Ask targeted questions to remove ambiguity from an AIDLC requirement or spec, and record the answers
---

# AIDLC clarify (GitHub Copilot adapter)

Requirement ID: ${input:reqId:Requirement ID, e.g. ABC-001}

Your client id is `copilot`. Pass `--client copilot` on every engine command.

1. Read [.aidlc/skills/clarify.md](../../.aidlc/skills/clarify.md) and follow it exactly. It decides where answers may
   be written. Copilot has no edit-blocking hook, so **you** must respect that table.
2. Read [AGENTS.md](../../AGENTS.md). Its rules are non-negotiable.
3. Ask at most 5 questions, one or two per message.
4. Never run `aidlc.py approve | reject | reroute | unblock | unlock | halt | unhalt`. Print the command for the
   human's own terminal instead.
