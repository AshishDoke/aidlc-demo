# Requirements

One file per requirement, named `<ID>.md` (for example `ABC-001.md`), written in plain business language.
Copy [`_TEMPLATE.md`](_TEMPLATE.md) to start, or run `/aidlc-requirement <idea>` in Claude Code to be interviewed and get a draft.

Each requirement is a separate AIDLC run with its own gates and merge request.
The engine refuses to start a requirement until its `depends_on` items are merged into `main`.

| ID | Section | Depends on | Route |
|---|---|---|---|
| <!-- [ABC-001](ABC-001.md) --> | <!-- short name --> | <!-- none --> | <!-- full --> |

**Route** (`profile:` in the front matter) decides which stages and human gates the run goes through. It is set by
whoever commits the requirement, so a tech lead should review it. Routes are defined in `.aidlc/config.json`; list
them with `python tools/aidlc/aidlc.py routes`.
- `full` (default): ANALYZE → G1 → DESIGN → G2 → PLAN → IMPLEMENT → TEST → REVIEW → G3 → MR.
- `quick`: ANALYZE → PLAN → IMPLEMENT → TEST → REVIEW → G3 → MR, at most 5 files / 300 lines / 4 tasks.
  For small, low-risk changes only. Never for new roles or permissions, money, personal data, security,
  or changes to existing rules or stored data.

Humans own this folder: AI agents never edit it. Commit a requirement on `main` before running `/aidlc-run <ID>`.
