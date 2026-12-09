# CLAUDE.md

All agent rules for this repository are in **AGENTS.md**. Read it first and follow it.

- AIDLC entry point: the `aidlc-run` skill (`/aidlc-run <ID>`). It follows `.aidlc/skills/orchestrator.md`.
- New requirement drafts: the `aidlc-requirement` skill (`/aidlc-requirement <idea>`).
- Clarify questions: `/aidlc-clarify <ID>`. Read-only consistency check: `/aidlc-analyze <ID>`.
- Client id for the engine: `--client claude-code`.
- Guardrail hooks are configured in `.claude/settings.json`. Do not attempt to bypass them.
