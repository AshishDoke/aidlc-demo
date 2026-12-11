---
name: aidlc-read
description: Open a Markdown file, a requirement, or an AIDLC run artifact as a web page that reads itself aloud. Use when the user says "/aidlc-read <file>", "/aidlc-read ABC-001 spec", "read this to me", "read the spec aloud", or "open X with voice".
---

# Read a Markdown file aloud

The user's arguments are one of:
- a Markdown file path, e.g. `docs/GUARDRAILS.md`
- a requirement ID, e.g. `ABC-001` (opens `requirements/ABC-001.md`, or its draft)
- an ID and an artifact, e.g. `ABC-001 spec` (also: `design`, `plan`, `notes`, `tests`, `review`, `mr`, `feedback`)
- optionally `--edge` to open it in Microsoft Edge, which has the best voices on Windows

1. Run exactly one command with the user's arguments: `python tools/mdread/mdread.py <arguments>`
2. Tell the user, in one or two lines, that the page is open: click any paragraph to start reading from there, or
   select text and press "Read selection".
3. Do **not** read the file's contents into the chat, summarise it, or open it yourself. Reading aloud is done by
   the browser and costs no tokens.
4. If the command says no file was found, show the paths it tried and ask which file the user meant.

This command only writes a page to the system temp folder. It is safe during an AIDLC run and changes nothing in
the repository.
