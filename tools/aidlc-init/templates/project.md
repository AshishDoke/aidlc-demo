# Project context: <Project name>

Every AIDLC stage reads this file. Keep it short and authoritative. Replace every `<...>` placeholder before the first run.
The AI will not change this file (it is protected); a human edits it on `main`.
The rules that always win (MUST / MUST NOT) live in `principles.md` next to this file; every stage reads both.

## Product
<One or two sentences: what the product is and who uses it.>

## How to read requirements
Requirements in `requirements/` are written by business people in plain language. They describe
*who*, *what* and *why*, never *how*. Map them onto this file:
- "the system knows / keeps / holds X" → persisted data (see Database).
- "people can do X" / "someone can see X" → API behaviour, plus a screen when the requirement says so.
- "a page" / "a screen" → <where UI lives, for example `src/web/pages/`>.
- "a clear message saying why" → an API error (see Conventions) shown as text in the UI.
- <add any other phrases your business writers use, and what they mean technically>
Anything a requirement doesn't say is covered by the **Engineering defaults** below, and does not
need to be in the requirement.

## Tech stack (fixed, do not change without a requirement)
| Layer | Choice |
|---|---|
| Backend | <language, framework, version> |
| Database | <database and access library> |
| Frontend | <framework, or "none"> |
| Tests | <test framework(s)> |

## Commands
| Purpose | Command |
|---|---|
| Build | `<build command>` |
| Test (also set as `test_command` in `.aidlc/config.json`) | `<test command>` |
| Run locally | `<run command>` |

## Folder layout
```
<root folder>/
  src/        <what lives here>
  tests/      <what lives here>
```

## Engineering defaults (apply to every requirement, even when not mentioned)
- Every acceptance criterion is covered by at least one automated test.
- Business rules live in <the layer/folder>, and the API enforces them. The UI may also check them for convenience,
  but never instead of the API.
- Every error message tells the user what was wrong, in plain words.
- Accessibility: every input has a label, everything works with the keyboard, and status is shown as text, not colour alone.
- <logging, configuration, migrations, seed data, health checks, ...>

## Conventions
- Code style: <naming, formatting, linting rules>.
- API: <JSON casing, route prefix, status codes for validation / not found / forbidden / conflict>.
- Database: <migrations or not, naming>.
- Dates and time zones: <rules>.
- Identity / auth: <how the current user is known>.

## Out of bounds for the AI
- No new packages or libraries beyond: <allow-list>. Anything else must be justified in the design and approved at G2.
- No external network calls, telemetry, or CDN scripts unless a requirement asks for them.
- <anything else the AI must never do in this codebase>
