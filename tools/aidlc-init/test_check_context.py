"""Tests for check_context. Run: python -m unittest discover -s tools/aidlc-init -p "test_*.py" """
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_context as cc  # noqa: E402

PROJECT_T = """# Project context: <Project name>

## Product
<One or two sentences.>

## Commands
| Build | `<build command>` |

## Folder layout
```
<root folder>/
```
"""

PRINCIPLES_T = """# Project principles: <Project name>
<!-- example: <not a placeholder> -->
Version: 1.0 · Ratified: <YYYY-MM-DD> · Owner: <team or person>
## P1. A
## Governance
"""

GOOD_PROJECT = """# Project context: Shop

## Product
An online shop for staff. TODO: confirm the users.

## Commands
| Build | `dotnet build src/Shop.sln` (suggested) |

## Folder layout
```
src/  not/checked/in/fences
```
Screens live in `src/web/pages/`.
"""

GOOD_PRINCIPLES = """# Project principles: Shop
Version: 1.0 · Ratified: 2026-12-17 · Owner: team-shop
## P1. One
## P2. Two
## P3. Three
## Governance
- rules
"""


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.templates = base / "templates"
        self.drafts = base / "drafts"
        self.repo = base / "repo"
        for d in (self.templates, self.drafts, self.repo / "src" / "web" / "pages"):
            d.mkdir(parents=True)
        (self.repo / "src" / "Shop.sln").write_text("", encoding="utf-8")
        (self.templates / "project.md").write_text(PROJECT_T, encoding="utf-8")
        (self.templates / "principles.md").write_text(PRINCIPLES_T, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, project=GOOD_PROJECT, principles=GOOD_PRINCIPLES):
        (self.drafts / "project.md").write_text(project, encoding="utf-8")
        (self.drafts / "principles.md").write_text(principles, encoding="utf-8")
        return cc.check(self.drafts, [self.repo], self.templates)

    def test_good_drafts_pass(self):
        errors, warnings, info = self.run_check()
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertIn("project.md: 1 TODO item(s), 1 (suggested) item(s) for the human to check", info)

    def test_leftover_placeholder_is_an_error(self):
        errors, _, _ = self.run_check(project=GOOD_PROJECT.replace("Shop\n", "<Project name>\n", 1))
        self.assertTrue(any("<Project name>" in e for e in errors))

    def test_placeholder_inside_template_comment_is_ignored(self):
        self.assertNotIn("<not a placeholder>", cc.placeholders(PRINCIPLES_T))

    def test_missing_heading_is_an_error(self):
        errors, _, _ = self.run_check(project=GOOD_PROJECT.replace("## Commands", "## Other"))
        self.assertIn("project.md: missing heading '## Commands'", errors)

    def test_too_few_principles(self):
        errors, _, _ = self.run_check(principles=GOOD_PRINCIPLES.replace("## P3. Three\n", ""))
        self.assertTrue(any("has 2 principles" in e for e in errors))

    def test_unknown_path_is_a_warning(self):
        errors, warnings, _ = self.run_check(project=GOOD_PROJECT + "Also `src/missing/` here.\n")
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn("src/missing/", warnings[0])

    def test_path_relative_to_a_subfolder_is_found(self):
        _, warnings, _ = self.run_check(project=GOOD_PROJECT + "Pages: `web/pages`.\n")
        self.assertEqual(warnings, [])

    def test_dot_folders_and_build_output(self):
        (self.repo / ".aidlc").mkdir()
        (self.repo / ".aidlc" / "config.json").write_text("{}", encoding="utf-8")
        _, warnings, _ = self.run_check(project=GOOD_PROJECT + "See `.aidlc/config.json`, `./src/Shop.sln`, "
                                                               "`bin/` and `_Build\\Debug`.\n")
        self.assertEqual(warnings, [])
        _, warnings, _ = self.run_check(project=GOOD_PROJECT + "Not `aidlc/config.json`.\n")
        self.assertEqual(len(warnings), 1)

    def test_commands_and_globs_are_not_paths(self):
        for token in ("npm test", "*Window.xaml", "https://x.org/a", "<root>/x", "--flag=a/b", "/api/orders", "/api"):
            self.assertFalse(cc.looks_like_path(token), token)
        self.assertTrue(cc.looks_like_path("src/web/pages/"))

    def test_missing_file_is_an_error(self):
        (self.drafts / "principles.md").unlink(missing_ok=True)
        (self.drafts / "project.md").write_text(GOOD_PROJECT, encoding="utf-8")
        errors, _, _ = cc.check(self.drafts, [self.repo], self.templates)
        self.assertTrue(any("principles.md: not found" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
