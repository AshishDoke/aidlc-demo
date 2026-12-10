#!/usr/bin/env python3
"""mdread: open a Markdown file as a web page that reads itself aloud.

Usage:
  python tools/mdread/mdread.py <file.md>            any Markdown file
  python tools/mdread/mdread.py ABC-001               requirements/ABC-001.md (or its draft)
  python tools/mdread/mdread.py ABC-001 spec          an AIDLC run artifact (live run first, then sealed record)
  python tools/mdread/mdread.py <file.md> --edge     open in Microsoft Edge (best voices on Windows)
  python tools/mdread/mdread.py <file.md> --no-open  only write the page and print its path

The page uses the browser's built-in speech (Web Speech API): click any paragraph, list item, heading or
table row to read from there, or select text and press "Read selection". No AI tokens, no API keys and no
third-party libraries. The page is written to the system temp folder, never into the repository.
"""
from __future__ import annotations

import argparse
import html
import os
import re
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATE = HERE / "reader.html"

ID_RE = re.compile(r"^[A-Z][A-Z0-9]+-[0-9]+$")
ARTIFACTS = {
    "req": "requirement.md", "requirement": "requirement.md",
    "spec": "spec.md", "design": "design.md", "plan": "plan.md",
    "notes": "implementation-notes.md", "implementation": "implementation-notes.md",
    "test": "test-report.md", "tests": "test-report.md", "test-report": "test-report.md",
    "review": "review.md", "mr": "mr.md", "feedback": "feedback.md",
}


# ----------------------------------------------------------------------------
# Finding the file
# ----------------------------------------------------------------------------
def resolve(target: list[str], root: Path = ROOT) -> Path:
    """Turn the command-line words into a Markdown file path, or explain what was tried."""
    tried: list[Path] = []

    def first(*cands: Path) -> Optional[Path]:
        for c in cands:
            tried.append(c)
            if c.is_file():
                return c
        return None

    if len(target) == 1:
        word = target[0]
        p = Path(word)
        found = first(p, root / p) if not p.is_absolute() else first(p)
        if found:
            return found.resolve()
        if ID_RE.match(word):
            found = first(root / "requirements" / f"{word}.md", root / "drafts" / "requirements" / f"{word}.md")
            if found:
                return found.resolve()
    elif len(target) == 2 and ID_RE.match(target[0]):
        req, name = target
        fname = ARTIFACTS.get(name.lower(), name if name.endswith(".md") else f"{name}.md")
        found = first(root / ".aidlc" / "runs" / req / "artifacts" / fname,
                      root / ".aidlc" / "records" / req / "artifacts" / fname)
        if found:
            return found.resolve()
    else:
        raise SystemExit("mdread: give a Markdown file, a requirement ID, or an ID and an artifact name "
                         "(e.g. ABC-001 spec).")
    lines = "\n  ".join(str(t) for t in tried) or "(nothing)"
    raise SystemExit(f"mdread: no Markdown file found. Tried:\n  {lines}")


# ----------------------------------------------------------------------------
# Markdown -> HTML (the subset used in docs, specs and AIDLC artifacts)
# ----------------------------------------------------------------------------
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
HR_RE = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
FENCE_RE = re.compile(r"^(\s*)(```+|~~~+)\s*([\w+-]*)")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def attr(text: str) -> str:
    return html.escape(text, quote=True)


def plain(md_inline: str) -> str:
    """Inline Markdown -> plain text (for speech and attributes)."""
    t = re.sub(r"<[^>]+>", " ", render_inline(md_inline))
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def render_inline(text: str, base: Optional[Path] = None) -> str:
    codes: list[str] = []

    def keep(m: re.Match) -> str:
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"&lt;br\s*/?&gt;", "<br>", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)

    def link(m: re.Match) -> str:
        label, href = m.group(1), m.group(2)
        if base is not None and not re.match(r"^[a-z][a-z0-9+.-]*:|^#", href, re.I):
            path, _, frag = href.partition("#")
            try:
                href = (base / html.unescape(path)).resolve().as_uri() + (f"#{frag}" if frag else "")
            except ValueError:
                pass
        return f'<a href="{attr(html.unescape(href))}">{label}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+&quot;[^)]*&quot;)?\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?![\s*])(.+?)(?<![\s*])\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"(?<![\w])_(?![\s_])(.+?)(?<![\s_])_(?![\w])", r"<em>\1</em>", text)
    text = re.sub(r"~~(.+?)~~", r"<del>\1</del>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def split_cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


class Renderer:
    def __init__(self, base: Optional[Path] = None):
        self.base = base
        self.toc: list[tuple[int, str, str]] = []
        self._slugs: dict[str, int] = {}

    def inline(self, text: str) -> str:
        return render_inline(text, self.base)

    def slug(self, text: str) -> str:
        s = re.sub(r"[^a-z0-9]+", "-", plain(text).lower()).strip("-") or "section"
        n = self._slugs.get(s, 0)
        self._slugs[s] = n + 1
        return s if n == 0 else f"{s}-{n}"

    # -- document --------------------------------------------------------------
    def document(self, md: str) -> str:
        md = md.replace("\r\n", "\n").replace("\t", "    ")
        md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
        lines = md.split("\n")
        out = []
        if lines and lines[0].strip() == "---":
            for j in range(1, len(lines)):
                if lines[j].strip() == "---":
                    out.append(self.front_matter(lines[1:j]))
                    lines = lines[j + 1:]
                    break
        out.append(self.blocks(lines))
        return "\n".join(out)

    def front_matter(self, lines: list[str]) -> str:
        rows, said = [], []
        for line in lines:
            line = re.sub(r"\s+#.*$", "", line)
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            k, v = k.strip(), v.strip()
            if not k:
                continue
            rows.append(f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>")
            if v and v != "[]":
                said.append(f"{k}: {v}.")
        if not rows:
            return ""
        say = "Details. " + " ".join(said)
        return f'<table class="meta say" data-say="{attr(say)}">{"".join(rows)}</table>'

    # -- blocks ----------------------------------------------------------------
    def starts_block(self, lines: list[str], i: int) -> bool:
        line = lines[i]
        return bool(HEADING_RE.match(line) or FENCE_RE.match(line) or LIST_RE.match(line)
                    or HR_RE.match(line) or line.lstrip().startswith(">")
                    or (i + 1 < len(lines) and "|" in line and TABLE_SEP_RE.match(lines[i + 1])))

    def blocks(self, lines: list[str]) -> str:
        out: list[str] = []
        i, n = 0, len(lines)
        while i < n:
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            m = FENCE_RE.match(line)
            if m:
                fence, body = m.group(2), []
                i += 1
                while i < n and not lines[i].strip().startswith(fence[:3]):
                    body.append(lines[i])
                    i += 1
                i += 1
                count = len(body)
                say = f"Code block, {count} line{'s' if count != 1 else ''}, skipped."
                out.append(f'<pre class="say" data-say="{attr(say)}"><code>{html.escape(chr(10).join(body))}</code></pre>')
                continue
            m = HEADING_RE.match(line)
            if m:
                level, text = len(m.group(1)), m.group(2)
                sid = self.slug(text)
                self.toc.append((level, sid, plain(text)))
                out.append(f'<h{level} id="{sid}" class="say">{self.inline(text)}</h{level}>')
                i += 1
                continue
            if HR_RE.match(line):
                out.append("<hr>")
                i += 1
                continue
            if i + 1 < n and "|" in line and TABLE_SEP_RE.match(lines[i + 1]):
                rows = [line]
                i += 2
                while i < n and lines[i].strip() and "|" in lines[i]:
                    rows.append(lines[i])
                    i += 1
                out.append(self.table(rows))
                continue
            if line.lstrip().startswith(">"):
                inner = []
                while i < n and lines[i].lstrip().startswith(">"):
                    inner.append(re.sub(r"^\s*>\s?", "", lines[i]))
                    i += 1
                out.append(f"<blockquote>{self.blocks(inner)}</blockquote>")
                continue
            if LIST_RE.match(line):
                html_list, i = self.list_block(lines, i)
                out.append(html_list)
                continue
            para = [line.strip()]
            i += 1
            while i < n and lines[i].strip() and not self.starts_block(lines, i):
                para.append(lines[i].strip())
                i += 1
            out.append(f'<p class="say">{self.inline(" ".join(para))}</p>')
        return "\n".join(out)

    def table(self, rows: list[str]) -> str:
        header = split_cells(rows[0])
        body = [split_cells(r) for r in rows[1:]]
        heads = [plain(h) for h in header]
        say = f"Table with {len(body)} row{'s' if len(body) != 1 else ''}. Columns: {', '.join(h for h in heads if h)}."
        parts = [f'<table><thead><tr class="say" data-say="{attr(say)}">'
                 + "".join(f"<th>{self.inline(h)}</th>" for h in header) + "</tr></thead><tbody>"]
        for cells in body:
            cells = cells + [""] * (len(header) - len(cells))
            spoken = "; ".join(f"{h}: {plain(c)}" if h else plain(c)
                               for h, c in zip(heads, cells) if plain(c))
            spoken = spoken if re.search(r"[.!?]$", spoken) else spoken + "."
            parts.append(f'<tr class="say" data-say="{attr(spoken)}">'
                         + "".join(f"<td>{self.inline(c)}</td>" for c in cells[:len(header)]) + "</tr>")
        parts.append("</tbody></table>")
        return f'<div class="tablewrap">{"".join(parts)}</div>'

    def list_block(self, lines: list[str], i: int) -> tuple[str, int]:
        items: list[dict] = []
        n = len(lines)
        while i < n:
            line = lines[i]
            m = LIST_RE.match(line)
            if m:
                items.append({"indent": len(m.group(1)), "ordered": m.group(2)[0].isdigit(),
                              "text": m.group(3).strip(), "extra": []})
                i += 1
                continue
            if not line.strip():
                j = i + 1
                while j < n and not lines[j].strip():
                    j += 1
                if j < n and items and (LIST_RE.match(lines[j]) or
                                        len(lines[j]) - len(lines[j].lstrip()) > items[-1]["indent"]):
                    i = j
                    continue
                break
            indent = len(line) - len(line.lstrip())
            stripped = line.strip()
            if items and indent > items[-1]["indent"] and (
                    stripped.startswith(("|", "```", "~~~", ">"))):
                # A nested table, code block or quote inside the item: render it as its own blocks.
                sub, in_fence, base_indent = [], False, items[-1]["indent"]
                while i < n:
                    cur = lines[i]
                    if in_fence:
                        sub.append(cur)
                        i += 1
                        in_fence = not FENCE_RE.match(cur)
                        continue
                    cur_indent = len(cur) - len(cur.lstrip())
                    if cur.strip() and cur_indent > base_indent and not LIST_RE.match(cur):
                        in_fence = bool(FENCE_RE.match(cur))
                        sub.append(cur)
                        i += 1
                        continue
                    break
                pad = min((len(s) - len(s.lstrip()) for s in sub if s.strip()), default=0)
                items[-1]["extra"].append(self.blocks([s[pad:] for s in sub]))
                continue
            if items and (indent > 0 or not self.starts_block(lines, i)):
                items[-1]["text"] += " " + stripped
                i += 1
                continue
            break
        return self.build_list(items), i

    def build_list(self, items: list[dict]) -> str:
        out, stack = [], []
        for it in items:
            tag = "ol" if it["ordered"] else "ul"
            while stack and it["indent"] < stack[-1][0]:
                out.append(f"</li></{stack.pop()[1]}>")
            if not stack or it["indent"] > stack[-1][0]:
                out.append(f"<{tag}>")
                stack.append((it["indent"], tag))
            else:
                out.append("</li>")
            text = it["text"]
            say = ""
            if re.match(r"^\[[ xX]\]\s", text):
                done = text[1] in "xX"
                text = ("☑ " if done else "☐ ") + text[4:]
                say = f' data-say="{attr(("Done: " if done else "To do: ") + plain(text[2:]))}"'
            out.append(f'<li><span class="say"{say}>{self.inline(text)}</span>{"".join(it["extra"])}')
        while stack:
            out.append(f"</li></{stack.pop()[1]}>")
        return "".join(out)


def render(md: str, base: Optional[Path] = None) -> tuple[str, list[tuple[int, str, str]]]:
    r = Renderer(base)
    body = r.document(md)
    return body, r.toc


# ----------------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------------
def build_page(md_path: Path, root: Path = ROOT) -> str:
    md = md_path.read_text(encoding="utf-8", errors="replace")
    body, toc = render(md, md_path.parent)
    try:
        shown = md_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        shown = str(md_path)
    toc_html = "".join(f'<a class="l{lvl}" href="#{sid}">{html.escape(text)}</a>'
                       for lvl, sid, text in toc if lvl <= 3)
    title = next((t for lvl, _, t in toc if lvl == 1), md_path.stem)
    values = {"TITLE": html.escape(title), "SOURCE": html.escape(shown), "TOC": toc_html, "BODY": body}
    template = TEMPLATE.read_text(encoding="utf-8")
    return re.sub(r"\{\{(TITLE|SOURCE|TOC|BODY)\}\}", lambda m: values[m.group(1)], template)


def out_path_for(md_path: Path, root: Path = ROOT) -> Path:
    try:
        rel = md_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel = md_path.name
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", rel).strip("_.") or "page"
    return Path(tempfile.gettempdir()) / "mdread" / (safe.rsplit(".", 1)[0] + ".html")


def open_page(page: Path, edge: bool) -> None:
    uri = page.resolve().as_uri()
    if edge:
        if sys.platform == "win32":
            subprocess.Popen(["cmd", "/c", "start", "", "msedge", uri], close_fds=True)
            return
        for exe in ("microsoft-edge", "microsoft-edge-stable", "msedge"):
            try:
                subprocess.Popen([exe, uri], close_fds=True)
                return
            except FileNotFoundError:
                continue
        print("mdread: Edge not found, using the default browser.", file=sys.stderr)
    webbrowser.open(uri)


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="mdread", description="Open a Markdown file as a page that reads itself aloud.")
    ap.add_argument("target", nargs="+", help="a .md file, a requirement ID, or an ID and artifact name (e.g. ABC-001 spec)")
    ap.add_argument("--edge", action="store_true", help="open in Microsoft Edge (best voices on Windows)")
    ap.add_argument("--no-open", action="store_true", help="only write the page and print its path")
    ap.add_argument("--out", help="where to write the HTML page (default: the system temp folder)")
    args = ap.parse_args(argv)

    md_path = resolve(args.target)
    page = Path(args.out) if args.out else out_path_for(md_path)
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(build_page(md_path), encoding="utf-8")
    print(f"mdread: {md_path}\n  page: {page}")
    if not args.no_open:
        open_page(page, args.edge)
    return 0


if __name__ == "__main__":
    sys.exit(main())
