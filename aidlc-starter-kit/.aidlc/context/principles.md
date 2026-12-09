# Project principles: <Project name>

<!--
The non-negotiable rules for how this project is built (what Spec Kit calls a "constitution").
Every AIDLC stage reads this file: ANALYZE raises conflicts as open questions, DESIGN has a "Principles check"
section, and REVIEW and /aidlc-analyze treat a broken MUST as CRITICAL.

Keep it short (5–9 principles). Write each as a MUST / MUST NOT a reviewer can check, plus one line of why.
`project.md` says *what* the stack and conventions are; this file says *which rules always win*.
This file is protected: change it by hand on `main` in a reviewed commit, never inside an AIDLC run.
Replace the examples below with your own, or delete the ones that don't apply.
-->

Version: 1.0 · Ratified: <YYYY-MM-DD> · Owner: <team or person>

## P1. Tests prove behaviour
Every acceptance criterion MUST have an automated test, or a manual check of under one minute for UI-only
behaviour. Tests MUST NOT be skipped, deleted or weakened to make a build pass.
*Why:* the engine's TEST stage and the reviewers rely on it.

## P2. Smallest change that works
A change MUST touch only what its requirement needs. Refactoring unrelated code MUST NOT be part of a run.
*Why:* small diffs are reviewable, and the route's size limits depend on it.

## P3. No new dependencies without approval
New packages, frameworks or services MUST be listed under Risks in the design and approved at G2.
On routes without G2 (for example `quick`), new dependencies MUST NOT be added at all.

## P4. Security and personal data
Input from users MUST be validated on the server. Secrets MUST NOT be in code or config files.
Personal data MUST NOT be written to logs.

## P5. Consistency with what exists
New code MUST follow the conventions in `project.md` and the terms already used in earlier specs
(`.aidlc/records/*/artifacts/spec.md`).

## Governance
- These principles win over anything in a requirement, spec, design or plan. A conflict is raised as an open
  question (ANALYZE) or a Risk (DESIGN), never silently resolved.
- An exception to a principle is allowed only when it is written in the design's Principles check and approved at
  G2. On routes without G2, there are no exceptions: the run must be rerouted to `full`.
- Changes to this file: a human commit on `main`, reviewed by the CODEOWNERS of `.aidlc/`. Bump the version.
