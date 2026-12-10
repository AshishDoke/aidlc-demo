# mdread: listen to Markdown files

Long specs, designs and reviews are tiring to read on screen. `mdread` opens any Markdown file as a clean web page
that **reads itself aloud**. Click any paragraph, list item, heading or table row to start reading from there.

It uses the browser's built-in speech (the Web Speech API). It needs no API keys, no AI tokens and nothing to install
beyond Python. The page is written to your temp folder, never into the repository.

## Use it

From the repository root:

```powershell
python tools/mdread/mdread.py docs/GUARDRAILS.md     # any Markdown file
python tools/mdread/mdread.py ABC-001                 # requirements/ABC-001.md (or its draft)
python tools/mdread/mdread.py ABC-001 spec            # an AIDLC artifact: live run first, then the sealed record
python tools/mdread/mdread.py ABC-001 review --edge   # open in Microsoft Edge
```

Artifact names: `requirement`, `spec`, `design`, `plan`, `notes`, `tests`, `review`, `mr`, `feedback`.

From an AI assistant, after the command files are installed (see below):

| Tool | Command |
|---|---|
| Claude Code | `/aidlc-read ABC-001 spec` |
| Gemini CLI | `/aidlc-read ABC-001 spec` |
| Copilot | the `aidlc-read` prompt |
| Gemini Code Assist | "Run `python tools/mdread/mdread.py ABC-001 spec`" |

The assistant only runs the command. It doesn't read the file into the chat, so it costs almost no tokens.

## On the page

- **Click** a paragraph, list item, heading or table row to read from there. The current part is highlighted and
  kept on screen.
- **Select** text and press **Read selection** to hear only that.
- **Play / Pause**, **Stop**, **previous / next** paragraph, **speed** (0.75× to 2×) and **voice**. Speed and voice
  are remembered.
- Keys: **Space** play or pause, **N** next, **P** previous, **Esc** stop.
- Table rows are read as "Column: value; Column: value". Code blocks are announced ("Code block, 12 lines") but not
  read out. Arrows and symbols are spoken as words.

## Voices and privacy

- **Microsoft Edge** has the most natural voices (names containing "Online (Natural)"). Use `--edge`.
- Chrome's built-in voices on Windows sound robotic. Firefox works with the Windows voices.
- **Voices named "Online" or "Natural", and Chrome's "Google" voices, send the text to that company's speech
  service.** For confidential documents, choose a local voice, such as "Microsoft David", "Zira" or "Hazel"
  without "Online".

## Installing the assistant commands

The command files live in protected folders, so a human copies them by hand, in a normal reviewed pull request:

| Copy | To |
|---|---|
| `tools/mdread/install/.claude/skills/aidlc-read/SKILL.md` | `.claude/skills/aidlc-read/SKILL.md` |
| `tools/mdread/install/.gemini/commands/aidlc-read.toml` | `.gemini/commands/aidlc-read.toml` |
| `tools/mdread/install/.github/prompts/aidlc-read.prompt.md` | `.github/prompts/aidlc-read.prompt.md` |

Optionally, add `"Bash(python tools/mdread/mdread.py:*)"` to `permissions.allow` in `.claude/settings.json`, so Claude
doesn't ask each time.

## Tests

```powershell
python -m unittest discover -s tools/mdread -p "test_*.py"
```

## Limits

It supports the Markdown used in this repository: headings, paragraphs, lists (nested, numbered, checkboxes), tables
(also inside list items), code blocks, quotes, links, bold, italic, inline code, front matter and HTML comments. It
doesn't support raw HTML blocks, footnotes, or Markdown inside table cells beyond inline formatting.
