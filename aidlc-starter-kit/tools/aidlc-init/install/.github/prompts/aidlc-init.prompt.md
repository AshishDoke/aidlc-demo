---
agent: agent
description: Read the repositories and write draft AIDLC context files (project.md, principles.md) to drafts/context/
---

# AIDLC init (GitHub Copilot adapter)

Repositories and product (optional): ${input:repos:Main repo path first, then any read-only context repo paths; leave empty for this repo}

1. Read [.claude/skills/aidlc-init/SKILL.md](../../.claude/skills/aidlc-init/SKILL.md) and follow it exactly. It is
   the shared instruction file for this command (it lives under `.claude/` but is not specific to Claude). Ask
   questions in plain chat text.
2. Read [AGENTS.md](../../AGENTS.md). Its rules are non-negotiable.
3. Copilot has no edit-blocking hook, so **you** must respect the skill's hard rules:
   - Write only in `drafts/context/`. Never write in `.aidlc/`, `.claude/`, `.gemini/`, `.github/`, `requirements/`
     or source files.
   - Read only: no builds, installs, or git commands that change anything. Don't fetch links yourself.
   - Never invent commands, paths or rules: write `TODO:` instead, and label inferences `(suggested)`.
4. Run `python tools/aidlc-init/check_context.py` before handing over, and fix every ERROR.
