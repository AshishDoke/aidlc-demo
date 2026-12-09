# Team Leave Tracker: requirements

Product: a small internal web app where employees request leave and managers approve or reject it.

Build them **in order**. Each one is a separate AIDLC run with its own gates and MR.
The engine refuses to start a requirement until its `depends_on` items are merged into `main`.

| ID | Section | Depends on | Route |
|---|---|---|---|
| [LT-001](LT-001.md) | Database, data model and solution skeleton | none | full |
| [LT-002](LT-002.md) | Backend REST API | LT-001 | full |
| [LT-003](LT-003.md) | Frontend: employee view | LT-002 | full |
| [LT-004](LT-004.md) | Frontend: manager view | LT-002 | full |
| [LT-005](LT-005.md) | Business rules and validation | LT-003, LT-004 | full |

**Route** (`profile:` in the front matter) decides which stages and human gates the run goes through. It is set by
whoever commits the requirement, so a tech lead should review it. Routes are defined in `.aidlc/config.json`; list
them with `python tools/aidlc/aidlc.py routes`.
- `full` (default): ANALYZE → G1 → DESIGN → G2 → PLAN → IMPLEMENT → TEST → REVIEW → G3 → MR.
- `quick`: ANALYZE → PLAN → IMPLEMENT → TEST → REVIEW → G3 → MR, at most 5 files / 300 lines / 4 tasks.
  For small, low-risk changes only. Never for new roles or permissions, money, personal data, security,
  or changes to existing rules or stored data.

The texts are deliberately written the way real tickets are: mostly clear, with a few gaps.
The ANALYZE stage is expected to surface those gaps as open questions at gate G1.
