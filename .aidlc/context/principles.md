# Project principles: Team Leave Tracker

<!--
The non-negotiable rules for how this project is built (what Spec Kit calls a "constitution").
Every AIDLC stage reads this file: ANALYZE raises conflicts as open questions, DESIGN has a "Principles check"
section, and REVIEW and /aidlc-analyze treat a broken MUST as CRITICAL.
`project.md` says *what* the stack and conventions are; this file says *which rules always win*.
This file is protected: change it by hand on `main` in a reviewed commit, never inside an AIDLC run.
-->

Version: 1.0 · Ratified: 2026-12-08 · Owner: AIDLC owners (see `.gitlab/CODEOWNERS`)

## P1. Tests prove behaviour
Every acceptance criterion MUST have an automated xUnit test. Behaviour exposed over HTTP MUST be tested through
the API (WebApplicationFactory). `dotnet test app/LeaveTracker.sln` MUST pass without a running server.
Tests MUST NOT be skipped, deleted or weakened to make a build pass.
*Why:* the engine's TEST stage and the G3 reviewer rely on it.

## P2. The API enforces the rules
Business rules (leave balances, working days, holidays, who may decide on a request) MUST live in `Services/` and be
enforced by the API. The UI MAY check them for convenience, but MUST NOT be the only place a rule is checked.
*Why:* anyone can call the API directly.

## P3. Smallest change that works
A run MUST touch only what its requirement needs. Refactoring unrelated code MUST NOT be part of a run.
*Why:* small diffs are reviewable, and the route's size limits depend on it.

## P4. No new dependencies without approval
NuGet packages beyond the list in `project.md` ("Out of bounds for the AI") MUST be listed under Risks in the
design and approved at G2. On routes without G2 (for example `quick`), new packages MUST NOT be added at all.
The frontend MUST NOT use npm, frameworks, CDN scripts, telemetry or external network calls.

## P5. Security and data
User input MUST be validated on the server (`400` with `ValidationProblem`). Secrets and real personal data MUST NOT
be in code, config, seed data or logs. The `X-Employee-Id` header MUST NOT be treated as proof of identity in any
new security decision; this is a known demo limitation, and any change touching it goes through the `full` route.

## P6. Clear and accessible to everyone
Every error message MUST say what was wrong in plain words. Every input MUST have a label, everything MUST work with
the keyboard, and status MUST be shown as text, not colour alone.

## P7. Consistency with what exists
New code MUST follow the conventions in `project.md` (minimal API, records for DTOs, camelCase JSON, `/api/...`
routes, `404`/`403`/`409` codes, `DateOnly` dates) and the terms already used in earlier specs
(`.aidlc/records/*/artifacts/spec.md`).

## Governance
- These principles win over anything in a requirement, spec, design or plan. A conflict is raised as an open
  question (ANALYZE) or a Risk (DESIGN), never silently resolved.
- An exception to a principle is allowed only when it is written in the design's Principles check and approved at
  G2. On routes without G2, there are no exceptions: the run must be rerouted to `full`.
- Changes to this file: a human commit on `main`, reviewed by the CODEOWNERS of `.aidlc/`. Bump the version.
