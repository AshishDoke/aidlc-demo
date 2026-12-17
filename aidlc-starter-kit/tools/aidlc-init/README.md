# aidlc-init: describe your project for AIDLC

Every AIDLC stage reads two files: `.aidlc/context/project.md` (your stack, commands, folder layout and conventions)
and `.aidlc/context/principles.md` (the MUST / MUST NOT rules that always win). Filling them in by hand is the hardest
part of adopting AIDLC. `/aidlc-init` does the first draft for you.

It reads your repositories, asks a few questions the code can't answer (mainly: which folders may AI change?), and
writes **drafts** to `drafts/context/`. You review them and move them into place. The AI never writes the rules it is
held to.

## Use it

From an AI assistant, after the command files are installed (see below):

| Tool | Command |
|---|---|
| Claude Code | `/aidlc-init` (this repository) or `/aidlc-init . ../server-repo` |
| Gemini CLI | `/aidlc-init . ../server-repo` |
| Copilot | the `aidlc-init` prompt; it asks for the repositories |
| Gemini Code Assist | "Read `.claude/skills/aidlc-init/SKILL.md` and follow it for this repository" |

- **The first path is the main repository**: the one AIDLC runs in and changes.
- **Other paths are context repositories**: read only, for contracts and terms (for example the server behind a client).
- **Links:** clone the repository first and give the local path. The assistant doesn't fetch links itself.

It works on a fresh kit (fills in the placeholders) and on a project that already has the files (suggests updates
and lists each change).

## What you get

| File | What it is | What you do |
|---|---|---|
| `drafts/context/project.md` | Product, business words → code, stack, commands, folder layout, defaults, conventions, out of bounds | Check it, then **move** it to `.aidlc/context/` |
| `drafts/context/principles.md` | 5 to 9 MUST / MUST NOT rules, each with a reason | Check it, then **move** it to `.aidlc/context/` |
| `drafts/context/config-suggestions.md` | Suggested `config.json`, `guardrails.json` (protected paths for read-only folders), `.claude/settings.json` and `.gitignore` changes | Apply what you agree with by hand, then delete it |

Everything the AI inferred is marked `(suggested)`, and everything it couldn't find is marked `TODO:`. Resolve both
before moving the files.

## Check the files

```powershell
python tools/aidlc-init/check_context.py                          # the drafts
python tools/aidlc-init/check_context.py --repo ..\server-repo    # also accept paths in a context repository
python tools/aidlc-init/check_context.py --dir .aidlc/context     # the live files
```

It reports **errors** (a file or required heading is missing, a template placeholder such as `<Project name>` is left,
too few or too many principles), **warnings** (a path in backticks that doesn't exist) and how many `TODO:` and
`(suggested)` items are left. Standard Python only.

## Installing the assistant commands

The command files live in protected folders, so a human copies them by hand, in a normal reviewed commit:

| Copy | To |
|---|---|
| `tools/aidlc-init/install/.claude/skills/aidlc-init/SKILL.md` | `.claude/skills/aidlc-init/SKILL.md` |
| `tools/aidlc-init/install/.gemini/commands/aidlc-init.toml` | `.gemini/commands/aidlc-init.toml` |
| `tools/aidlc-init/install/.github/prompts/aidlc-init.prompt.md` | `.github/prompts/aidlc-init.prompt.md` |

The Gemini and Copilot adapters read the Claude `SKILL.md`, so copy that one even if you don't use Claude Code.

PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force .claude\skills\aidlc-init, .gemini\commands, .github\prompts | Out-Null
Copy-Item tools\aidlc-init\install\.claude\skills\aidlc-init\SKILL.md .claude\skills\aidlc-init\
Copy-Item tools\aidlc-init\install\.gemini\commands\aidlc-init.toml   .gemini\commands\
Copy-Item tools\aidlc-init\install\.github\prompts\aidlc-init.prompt.md .github\prompts\
```

`templates/` holds blank copies of the two kit templates. The skill uses them as the format, so it still works
after your own `.aidlc/context/` files have replaced the placeholders.

## Tests

```powershell
python -m unittest discover -s tools/aidlc-init -p "test_*.py"
```
