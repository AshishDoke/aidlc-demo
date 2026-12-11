"""Tests for mdread. Run: python -m unittest discover -s tools/mdread -p "test_*.py" """
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mdread  # noqa: E402


def says(html: str) -> list[str]:
    """The readable blocks, in order (data-say if present, else the tag text)."""
    out = []
    for m in re.finditer(r'<(\w+)[^>]*class="[^"]*\bsay\b[^"]*"([^>]*)>(.*?)</\1>', html, re.S):
        attrs = m.group(0)
        ds = re.search(r'data-say="([^"]*)"', attrs)
        out.append(ds.group(1) if ds else re.sub(r"<[^>]+>", "", m.group(3)))
    return out


class Render(unittest.TestCase):
    def body(self, md, base=None):
        return mdread.render(md, base)[0]

    def test_headings_paragraphs_and_toc(self):
        body, toc = mdread.render("# Title\n\nFirst line\ncontinues here.\n\n## Part two\nText.")
        self.assertIn('<h1 id="title" class="say">Title</h1>', body)
        self.assertIn('<p class="say">First line continues here.</p>', body)
        self.assertEqual([t[:2] for t in toc], [(1, "title"), (2, "part-two")])

    def test_duplicate_headings_get_unique_ids(self):
        _, toc = mdread.render("## Steps\n\n## Steps")
        self.assertEqual([t[1] for t in toc], ["steps", "steps-1"])

    def test_front_matter_and_comments(self):
        md = "---\nid: ABC-001\ndepends_on: []   # optional\nprofile: quick  # route\n---\n<!--\nhidden\n-->\n# T\n"
        body = self.body(md)
        self.assertNotIn("hidden", body)
        self.assertIn("<th>profile</th><td>quick</td>", body)
        self.assertIn('data-say="Details. id: ABC-001. profile: quick."', body)

    def test_nested_lists_and_checkboxes(self):
        body = self.body("- one\n  - one.a\n- two\n  continued\n1. first\n- [x] done item\n- [ ] open item")
        self.assertIn("<ul><li><span class=\"say\">one</span><ul><li><span class=\"say\">one.a</span></li></ul>", body)
        self.assertIn("two continued", body)
        self.assertIn('data-say="Done: done item"', body)
        self.assertIn('data-say="To do: open item"', body)

    def test_table_rows_are_readable(self):
        body = self.body("| Name | Gate |\n|---|:--:|\n| spec | G1 |\n| design | `G2` |\n")
        s = says(body)
        self.assertEqual(s[0], "Table with 2 rows. Columns: Name, Gate.")
        self.assertEqual(s[1:], ["Name: spec; Gate: G1.", "Name: design; Gate: G2."])

    def test_table_nested_in_list_item(self):
        body = self.body("1. Look for:\n   | A | B |\n   |---|---|\n   | x | y |\n2. Next\n")
        self.assertIn("<table>", body)
        self.assertIn("A: x; B: y.", body)
        self.assertIn('<span class="say">Next</span>', body)
        self.assertEqual(body.count("<ol>"), 1)

    def test_code_block_is_announced_not_read(self):
        body = self.body("Before\n\n```python\nx = 1 < 2\ny = 3\n```\nAfter")
        self.assertIn('data-say="Code block, 2 lines, skipped."', body)
        self.assertIn("x = 1 &lt; 2", body)
        self.assertIn('<p class="say">After</p>', body)

    def test_inline_markup_and_escaping(self):
        body = self.body("Use **bold**, *em*, `a<b>` and <script>alert(1)</script>. Line<br>break ~~old~~")
        self.assertIn("<strong>bold</strong>", body)
        self.assertIn("<em>em</em>", body)
        self.assertIn("<code>a&lt;b&gt;</code>", body)
        self.assertNotIn("<script>", body)
        self.assertIn("Line<br>break", body)
        self.assertIn("<del>old</del>", body)

    def test_snake_case_is_not_italic(self):
        self.assertNotIn("<em>", self.body("Set max_files_changed and allowed_files."))

    def test_relative_links_point_at_the_source_folder(self):
        with tempfile.TemporaryDirectory() as d:
            body = self.body("See [the plan](plan.md#tasks) and [site](https://example.com).", Path(d))
            self.assertIn((Path(d) / "plan.md").resolve().as_uri() + "#tasks", body)
            self.assertIn('href="https://example.com"', body)

    def test_blockquote_and_rule(self):
        body = self.body("> quoted\n> text\n\n---\n")
        self.assertIn('<blockquote><p class="say">quoted text</p></blockquote>', body)
        self.assertIn("<hr>", body)


class Resolve(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for rel in ("requirements/ABC-009.md", ".aidlc/records/ABC-009/artifacts/spec.md",
                    ".aidlc/runs/ABC-009/artifacts/plan.md", ".aidlc/records/ABC-009/artifacts/plan.md",
                    "docs/guide.md"):
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# x\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_file_id_and_artifact(self):
        r = self.root
        self.assertEqual(mdread.resolve(["docs/guide.md"], r), (r / "docs/guide.md").resolve())
        self.assertEqual(mdread.resolve(["ABC-009"], r), (r / "requirements/ABC-009.md").resolve())
        self.assertEqual(mdread.resolve(["ABC-009", "spec"], r),
                         (r / ".aidlc/records/ABC-009/artifacts/spec.md").resolve())
        # The live run wins over the sealed record.
        self.assertEqual(mdread.resolve(["ABC-009", "plan"], r),
                         (r / ".aidlc/runs/ABC-009/artifacts/plan.md").resolve())

    def test_missing_file_explains_what_was_tried(self):
        with self.assertRaises(SystemExit) as cm:
            mdread.resolve(["ABC-009", "design"], self.root)
        self.assertIn("design.md", str(cm.exception))


class Page(unittest.TestCase):
    def test_page_is_complete_and_written_outside_the_repo(self):
        with tempfile.TemporaryDirectory() as d:
            md = Path(d) / "spec.md"
            md.write_text("# Spec {{BODY}}\n\nHello.", encoding="utf-8")
            page = mdread.build_page(md, Path(d))
            self.assertIn("<title>Spec {{BODY}} · read aloud</title>", page)
            self.assertIn('<p class="say">Hello.</p>', page)
            self.assertNotRegex(page.replace("Spec {{BODY}}", ""), r"\{\{(TITLE|SOURCE|TOC|BODY)\}\}")
        out = mdread.out_path_for(mdread.ROOT / "docs" / "GUARDRAILS.md")
        self.assertEqual(out.name, "docs_GUARDRAILS.html")
        self.assertNotIn(str(mdread.ROOT.resolve()), str(out.resolve()))


if __name__ == "__main__":
    unittest.main()
