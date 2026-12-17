#!/usr/bin/env python3
"""check_context: check draft AIDLC context files before a human moves them into .aidlc/context/.

Usage:
  python tools/aidlc-init/check_context.py                         checks drafts/context/ against this repository
  python tools/aidlc-init/check_context.py --dir .aidlc/context    checks the live files instead
  python tools/aidlc-init/check_context.py --repo ../server-repo   also accept paths that exist in another repository

It checks:
  errors    a file is missing; a template placeholder such as <Project name> is still there; a required heading
            is missing; principles.md has fewer than 3 or more than 12 principles
  warnings  a path written in `backticks` does not exist in any of the repositories
  info      how many TODO: and (suggested) items are left for the human to check

Exit code 0 when there are no errors (warnings are allowed), 1 otherwise. Standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATES = HERE / "templates"

PLACEHOLDER_RE = re.compile(r"<[^<>\n]{2,}>")
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.M)
PRINCIPLE_RE = re.compile(r"^##\s+P\d+\.", re.M)
TICK_RE = re.compile(r"`([^`\n]+)`")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
SKIP_DIRS = {".git", "node_modules", "bin", "obj", "_Build", "packages", ".vs", "__pycache__", "dist", "build",
             "target", ".venv", "venv"}


def placeholders(template_text: str) -> set[str]:
    """The <...> tokens a template asks the human to replace."""
    return set(PLACEHOLDER_RE.findall(COMMENT_RE.sub("", template_text)))


def headings(text: str) -> list[str]:
    return HEADING_RE.findall(text)


def looks_like_path(token: str) -> bool:
    t = token.strip()
    if not t or " " in t or "://" in t or t.startswith(("-", "$", "%", "/")):  # "/api/..." is a web route
        return False
    if any(c in t for c in "<>*?{}|=\"'()[];,") or t.startswith("@"):
        return False
    return "/" in t or "\\" in t


def repo_index(roots: list[Path]) -> set[str]:
    """Every file and folder path (forward slashes, relative to its repository root) in the given repositories."""
    out: set[str] = set()
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            rel = Path(dirpath).relative_to(root).as_posix()
            rel = "" if rel == "." else rel
            for name in dirnames + filenames:
                out.add(f"{rel}/{name}" if rel else name)
    return out


def path_exists(token: str, index: set[str]) -> bool:
    t = token.replace("\\", "/").strip().rstrip("/")
    while t.startswith("./"):
        t = t[2:]
    if not t or t.split("/")[0] in SKIP_DIRS:
        return True  # build output and dependency folders are not indexed, so don't report them
    if t in index:
        return True
    suffix = "/" + t
    return any(p.endswith(suffix) for p in index)


def check(draft_dir: Path, repos: list[Path], templates: Path = TEMPLATES) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []
    index: set[str] | None = None

    for name in ("project.md", "principles.md"):
        path = draft_dir / name
        if not path.is_file():
            errors.append(f"{name}: not found in {draft_dir}")
            continue
        text = path.read_text(encoding="utf-8")
        template = (templates / name).read_text(encoding="utf-8")
        body = COMMENT_RE.sub("", text)

        left = sorted(p for p in placeholders(template) if p in body)
        for p in left:
            errors.append(f"{name}: template placeholder {p} is still there")

        if name == "project.md":
            have = set(headings(body))
            for h in headings(COMMENT_RE.sub("", template)):
                if h not in have:
                    errors.append(f"{name}: missing heading '## {h}'")
        else:
            count = len(PRINCIPLE_RE.findall(body))
            if count < 3 or count > 12:
                errors.append(f"{name}: has {count} principles ('## P1. ...'); keep between 3 and 12")
            if "## Governance" not in body:
                errors.append(f"{name}: missing heading '## Governance'")
            if not re.search(r"^Version:\s*\S", body, re.M):
                errors.append(f"{name}: missing the 'Version: ... · Ratified: ... · Owner: ...' line")

        if index is None:
            index = repo_index(repos)
        in_fence = False
        for n, line in enumerate(body.splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for token in TICK_RE.findall(line):
                if looks_like_path(token) and not path_exists(token, index):
                    warnings.append(f"{name}:{n}: `{token}` was not found in the repositories")

        todos = len(re.findall(r"TODO:", body))
        suggested = len(re.findall(r"\(suggested\)", body))
        info.append(f"{name}: {todos} TODO item(s), {suggested} (suggested) item(s) for the human to check")
    return errors, warnings, info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check draft AIDLC context files (project.md, principles.md).")
    ap.add_argument("--dir", default="drafts/context", help="folder with project.md and principles.md "
                                                            "(default: drafts/context)")
    ap.add_argument("--repo", action="append", default=[], help="another repository whose paths count as existing "
                                                                "(repeatable); this repository is always included")
    args = ap.parse_args(argv)

    draft_dir = Path(args.dir)
    if not draft_dir.is_absolute():
        draft_dir = ROOT / draft_dir
    repos = [ROOT] + [Path(r).resolve() for r in args.repo]
    missing = [str(r) for r in repos if not r.is_dir()]
    if missing:
        print(f"Repository folder not found: {', '.join(missing)}", file=sys.stderr)
        return 2

    errors, warnings, info = check(draft_dir, repos)
    for e in errors:
        print(f"ERROR    {e}")
    for w in warnings:
        print(f"WARNING  {w}")
    for i in info:
        print(f"INFO     {i}")
    print("OK: no errors." if not errors else f"{len(errors)} error(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
