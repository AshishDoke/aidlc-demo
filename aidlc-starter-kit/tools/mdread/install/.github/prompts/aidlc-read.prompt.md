---
agent: agent
description: Open a Markdown file or an AIDLC artifact as a page that reads itself aloud
---

# Read a Markdown file aloud (GitHub Copilot adapter)

What to read: ${input:target:A .md path, a requirement ID (ABC-001), or an ID and artifact (ABC-001 spec)}

1. Run exactly one terminal command: `python tools/mdread/mdread.py <what to read>`. Add `--edge` if the user asked
   for Microsoft Edge.
2. Tell the user in one or two lines that the page is open: click any paragraph to start reading from there, or
   select text and press "Read selection".
3. Do not read the file into the chat, summarise it, or open it yourself. The browser does the reading.
4. If the command says no file was found, show the paths it tried and ask which file the user meant.
