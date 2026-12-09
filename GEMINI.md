# GEMINI.md

All agent rules for this repository are in **AGENTS.md**. Read it first and follow it.

- AIDLC entry point: the `/aidlc-run <ID>` command (`.gemini/commands/aidlc-run.toml`). It follows
  `.aidlc/skills/orchestrator.md`.
- Other commands: `/aidlc-status`, `/aidlc-requirement <idea>`, `/aidlc-clarify <ID>`, `/aidlc-analyze <ID>`.
- Client id for the engine: `--client gemini-cli`.
- Guardrail hooks (`BeforeTool` / `AfterTool`) are configured in `.gemini/settings.json`. Do not attempt to bypass them.
- Start Gemini CLI from the repository root: the hooks call `python tools/aidlc/aidlc.py` with a relative path.
- Never run AIDLC with `--yolo` or with auto-approve for shell commands.
