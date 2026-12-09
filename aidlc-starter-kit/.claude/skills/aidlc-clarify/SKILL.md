---
name: aidlc-clarify
description: Ask the user a few targeted questions to remove ambiguity from an AIDLC requirement or spec (like Spec Kit's clarify), and record the answers in the right place. Use when the user says "/aidlc-clarify <ID>", "clarify ABC-00x", or "ask me the open questions".
---

# AIDLC clarify (Claude Code adapter)

Your client id is `claude-code`. The requirement ID is the argument the user gave; if none, ask for it.

1. Read `.aidlc/skills/clarify.md` and follow it exactly. It decides where answers may be written, depending on
   whether a run exists and which stage it is at.
2. Ask questions in plain chat text, one or two per message, at most 5 in total.
3. The PreToolUse hook blocks writes outside the allowed places. If a write is blocked, do not try another path:
   give the user the text to apply instead.
4. Never run `aidlc.py approve | reject | reroute | unblock | unlock | halt | unhalt`. When a human action is
   needed (for example rejecting G1 with the answers), print the exact command for the user's own terminal.
