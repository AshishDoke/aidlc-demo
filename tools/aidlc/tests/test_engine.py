"""
End-to-end tests for aidlc.py. Standard library only:

    python -m unittest discover -s tools/aidlc/tests -v

Each test builds a throwaway git repo, copies the real config/policies, and
drives a requirement through the lifecycle exactly as an AI assistant would,
with human approvals simulated through the engine's internal API.
"""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("aidlc", REPO / "tools" / "aidlc" / "aidlc.py")
aidlc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aidlc)

REQ = "LT-901"
REQUIREMENT = """---
id: LT-901
title: Hello endpoint
depends_on: []
---
# Hello endpoint
Add a hello file.
"""

SPEC = """# LT-901 Hello
## Overview
x
## Requirement
x
## Scope
x
## Acceptance criteria
- AC1: hello.txt exists
- AC2: hello.txt says hello
## Out of scope
x
## Open questions
none
"""
DESIGN = "## Context\n## Approach\n## Affected files\nsrc/hello.txt\n## Data\n## Risks\n## Test strategy\n"
PLAN = """## Tasks
- T1 create file
## Plan data
```aidlc-plan
{"tasks": [{"id": "T1", "title": "create hello", "covers": ["AC1", "AC2"]}],
 "allowed_files": ["src/**"],
 "test_command": "python -c \\"import sys; sys.exit(0)\\""}
```
"""


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="aidlc-test-"))
        for rel in (".aidlc/config.json", ".aidlc/policies/guardrails.json", ".gitignore", ".gitattributes"):
            dst = self.tmp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, dst)
            if rel.endswith("config.json"):  # tests start from the engine defaults, whatever this repo sets
                cfg = json.loads(dst.read_text(encoding="utf-8"))
                cfg.pop("enforce_plan_scope", None)
                dst.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        (self.tmp / ".aidlc/runs").mkdir(parents=True, exist_ok=True)
        (self.tmp / ".aidlc/runs/.gitkeep").write_text("")
        (self.tmp / "requirements").mkdir()
        (self.tmp / "requirements" / f"{REQ}.md").write_text(REQUIREMENT, encoding="utf-8")
        git(self.tmp, "init", "-q", "-b", "main")
        git(self.tmp, "config", "user.name", "Tester")
        git(self.tmp, "config", "user.email", "t@example.com")
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", "init")
        os.environ["AIDLC_ROOT"] = str(self.tmp)
        self.home = self.tmp.parent / (self.tmp.name + "-home")   # fake ~ for usage readers: never read the
        self.home.mkdir()                                          # tester's real AI transcripts
        os.environ["AIDLC_USAGE_HOME"] = str(self.home)
        for var in aidlc.AGENT_ENV_VARS:  # the suite may itself run inside an agent's shell
            os.environ.pop(var, None)

    def tearDown(self):
        os.environ.pop("AIDLC_ROOT", None)
        os.environ.pop("AIDLC_USAGE_HOME", None)
        shutil.rmtree(self.tmp, ignore_errors=True)
        shutil.rmtree(self.home, ignore_errors=True)

    # --- helpers -----------------------------------------------------------
    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = aidlc.main(list(argv))
        out = buf.getvalue()
        try:
            return code, json.loads(out)
        except json.JSONDecodeError:
            return code, out

    def art(self, name):
        return self.tmp / ".aidlc" / "runs" / REQ / "artifacts" / name

    def write_art(self, name, text):
        self.art(name).write_text(text, encoding="utf-8")

    def approve(self, gate):
        aidlc.do_decision(REQ, gate, "APPROVED", ask=lambda _: "APPROVE", interactive=False)

    def reject(self, gate, comment):
        aidlc.do_decision(REQ, gate, "REJECTED", comment, ask=lambda _: "REJECT", interactive=False)

    def complete(self, stage):
        return self.run_cli("complete", REQ, "--stage", stage, "--client", "test")

    def to_implement(self):
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.approve("G1")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("design.md", DESIGN)
        self.complete("DESIGN")
        self.approve("G2")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("plan.md", PLAN)
        code, out = self.complete("PLAN")
        self.assertEqual(code, 0, out)
        self.run_cli("next", REQ, "--client", "test")

    def implement(self):
        (self.tmp / "src").mkdir(exist_ok=True)
        (self.tmp / "src" / "hello.txt").write_text("hello\n")
        git(self.tmp, "add", "src/hello.txt")
        git(self.tmp, "commit", "-q", "-m", f"[{REQ}][T1] create hello")
        self.write_art("implementation-notes.md", "## Summary\nok\n## Tasks\n- T1 done\n")


class HappyPath(Base):
    def test_full_lifecycle_to_sealed_record_and_ci_verify(self):
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["action"], "DO_STAGE")
        self.assertEqual(out["stage"], "ANALYZE")
        self.assertEqual(git(self.tmp, "rev-parse", "--abbrev-ref", "HEAD"), f"aidlc/{REQ}")
        self.assertTrue(self.art("requirement.md").exists())

        self.write_art("spec.md", SPEC)
        code, out = self.complete("ANALYZE")
        self.assertEqual(out["action"], "STOP")
        self.assertEqual(out["status"], "AWAITING_APPROVAL")

        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["action"], "STOP")  # cannot pass the gate without a human
        self.approve("G1")

        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["stage"], "DESIGN")
        self.write_art("design.md", DESIGN)
        self.complete("DESIGN")
        self.approve("G2")

        self.run_cli("next", REQ, "--client", "test")
        self.write_art("plan.md", PLAN)
        code, out = self.complete("PLAN")
        self.assertEqual(out["next_stage"], "IMPLEMENT")

        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["tasks_remaining"], ["T1"])
        self.implement()
        code, out = self.complete("IMPLEMENT")
        self.assertEqual(code, 0, out)

        self.run_cli("next", REQ, "--client", "test")
        self.write_art("test-report.md", "## Summary\n## Acceptance criteria evidence\nAC1 ok AC2 ok\n## Test results\npass\n")
        code, out = self.complete("TEST")
        self.assertEqual(code, 0, out)

        self.run_cli("next", REQ, "--client", "test")
        self.write_art("review.md", "## Summary\n## Acceptance criteria verification\n## Code quality\n## Security\n"
                                    "## Guardrail report\n## Recommendation\n")
        code, out = self.complete("REVIEW")
        self.assertEqual(out["status"], "AWAITING_APPROVAL")
        self.approve("G3")

        self.run_cli("next", REQ, "--client", "test")
        self.write_art("mr.md", "## Summary\n## Changes\n## Acceptance criteria\n## Testing\n## AI disclosure\n")
        code, out = self.complete("MR")
        self.assertEqual(out["status"], "DONE", out)
        self.assertTrue((self.tmp / ".aidlc" / "records" / REQ / "audit.jsonl").exists())

        self.assertEqual(aidlc.verify_chain(self.tmp / ".aidlc" / "records" / REQ / "audit.jsonl"), [])
        self.assertEqual(aidlc.verify_record(REQ, "main"), [])
        code, _ = self.run_cli("verify", "--ci")
        self.assertEqual(code, 0)


class Guardrails(Base):
    def test_edit_after_approval_revokes_gate(self):
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.approve("G1")
        self.write_art("spec.md", SPEC + "\n- AC3: sneaky\n")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["stage"], "ANALYZE")
        self.assertEqual(out["status"], "REWORK")
        self.assertTrue(any("revoked" in n for n in out["notices"]))

    def test_reject_feeds_back_comment(self):
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.reject("G1", "Please add a max length rule")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["stage"], "ANALYZE")
        self.assertTrue(any(p.endswith("feedback.md") for p in out["inputs"]))

    def test_missing_sections_fail_and_budget_blocks(self):
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", "# nothing\n")
        for _ in range(5):
            code, out = self.complete("ANALYZE")
            self.assertEqual(code, 1)
        self.assertEqual(out["status"], "BLOCKED")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["action"], "STOP")

    def test_out_of_scope_file_fails_implement(self):
        self.to_implement()
        self.implement()
        (self.tmp / "other.txt").write_text("x")
        git(self.tmp, "add", "other.txt")
        git(self.tmp, "commit", "-q", "-m", f"[{REQ}][T1] extra")
        code, out = self.complete("IMPLEMENT")
        self.assertEqual(code, 1)
        self.assertTrue(any("scope" in e and "other.txt" in e for e in out["errors"]))

    def test_skipped_test_and_secret_detected(self):
        self.to_implement()
        self.implement()
        (self.tmp / "src" / "Tests").mkdir()
        (self.tmp / "src" / "Tests" / "HelloTests.cs").write_text('[Fact(Skip = "later")]\nvar pwd = "Sup3rSecret!";\n')
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", f"[{REQ}][T1] tests")
        code, out = self.complete("IMPLEMENT")
        rules = " ".join(out["errors"])
        self.assertIn("test-integrity", rules)
        self.assertIn("secret", rules)

    def test_failing_tests_block_test_stage(self):
        self.to_implement()
        self.implement()
        self.complete("IMPLEMENT")
        plan = PLAN.replace("sys.exit(0)", "sys.exit(3)")
        # plan is approved-free (no gate), but tampering after PLAN is caught by scope? simulate failing command
        self.write_art("plan.md", plan)
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("test-report.md", "## Summary\n## Acceptance criteria evidence\nAC1 AC2\n## Test results\n")
        code, out = self.complete("TEST")
        self.assertEqual(code, 1)
        self.assertTrue(any("tests failed" in e for e in out["errors"]))

    def test_tampered_audit_log_detected(self):
        self.run_cli("next", REQ, "--client", "test")
        log = self.tmp / ".aidlc" / "runs" / REQ / "audit.jsonl"
        lines = log.read_text().splitlines()
        ev = json.loads(lines[0])
        ev["actor"] = "human:mallory"
        lines[0] = json.dumps(ev)
        log.write_text("\n".join(lines) + "\n")
        self.assertTrue(aidlc.verify_chain(log))

    def test_guard_blocks_state_edits_and_out_of_scope_writes(self):
        self.to_implement()
        deny = aidlc.guard_decision({"tool_name": "Write", "tool_input": {
            "file_path": str(self.tmp / ".aidlc" / "runs" / REQ / "state.json")}})
        self.assertIsNotNone(deny)
        deny = aidlc.guard_decision({"tool_name": "Edit", "tool_input": {"file_path": str(self.tmp / "README.md")}})
        self.assertIsNotNone(deny)
        allow = aidlc.guard_decision({"tool_name": "Write", "tool_input": {"file_path": str(self.tmp / "src" / "a.cs")}})
        self.assertIsNone(allow)
        deny = aidlc.guard_decision({"tool_name": "Bash", "tool_input": {
            "command": f"python tools/aidlc/aidlc.py approve {REQ} G1"}})
        self.assertIsNotNone(deny)
        deny = aidlc.guard_decision({"tool_name": "Bash", "tool_input": {"command": "git push origin main"}})
        self.assertIsNotNone(deny)
        allow = aidlc.guard_decision({"tool_name": "Bash", "tool_input": {"command": "dotnet test app/LeaveTracker.sln"}})
        self.assertIsNone(allow)

    def test_human_commands_refuse_agent_session(self):
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        os.environ["CLAUDECODE"] = "1"
        try:
            with self.assertRaises(aidlc.AidlcError):
                aidlc.do_decision(REQ, "G1", "APPROVED", ask=lambda _: "APPROVE", interactive=True)
        finally:
            os.environ.pop("CLAUDECODE", None)

    def test_halt_stops_ai(self):
        (self.tmp / ".aidlc" / "HALT").write_text("incident")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["status"], "HALTED")

    def test_dependency_must_be_merged(self):
        req = self.tmp / "requirements" / "LT-902.md"
        req.write_text("---\nid: LT-902\ntitle: x\ndepends_on: [LT-901]\n---\nx\n")
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", "req")
        code, out = self.run_cli("next", "LT-902", "--client", "test")
        self.assertFalse(out["ok"])
        self.assertIn("LT-901", out["error"])

    def test_source_change_resets_run(self):
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.approve("G1")
        git(self.tmp, "checkout", "-q", "main")
        p = self.tmp / "requirements" / f"{REQ}.md"
        p.write_text(REQUIREMENT + "\nAlso say goodbye.\n")
        git(self.tmp, "commit", "-qam", "change req")
        git(self.tmp, "checkout", "-q", f"aidlc/{REQ}")
        git(self.tmp, "merge", "-q", "main")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["stage"], "ANALYZE")
        self.assertTrue(any("source changed" in n.lower() for n in out["notices"]))


AFFECTED = "## Affected files\n| Path | Change |\n|---|---|\n| src/hello.txt | create |\n"
TEST_REPORT = "## Summary\n## Acceptance criteria evidence\nAC1 ok AC2 ok\n## Test results\npass\n"
REVIEW = ("## Summary\n## Acceptance criteria verification\nAC1 AC2\n## Code quality\n## Security\n"
          "## Guardrail report\n## Recommendation\n")
MR = "## Summary\n## Changes\n## Acceptance criteria\n## Testing\n## AI disclosure\n"


class Routes(Base):
    def set_profile(self, line):
        p = self.tmp / "requirements" / f"{REQ}.md"
        p.write_text(REQUIREMENT.replace("depends_on: []\n", f"depends_on: []\nprofile: {line}\n"), encoding="utf-8")
        git(self.tmp, "commit", "-qam", "set route")

    def reroute(self, profile, reason="test reason"):
        return aidlc.do_reroute(REQ, profile, reason, ask=lambda _: "REROUTE", interactive=False)

    def finish_from_plan(self):
        """Drive a run that is at PLAN to DONE (G3 approved by the simulated human)."""
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("plan.md", PLAN + AFFECTED)
        code, out = self.complete("PLAN")
        self.assertEqual(code, 0, out)
        self.run_cli("next", REQ, "--client", "test")
        self.implement()
        code, out = self.complete("IMPLEMENT")
        self.assertEqual(code, 0, out)
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("test-report.md", TEST_REPORT)
        code, out = self.complete("TEST")
        self.assertEqual(code, 0, out)
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("review.md", REVIEW)
        code, out = self.complete("REVIEW")
        self.assertEqual(out["status"], "AWAITING_APPROVAL", out)
        self.approve("G3")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("mr.md", MR)
        code, out = self.complete("MR")
        self.assertEqual(out["status"], "DONE", out)

    def test_front_matter_comments_are_ignored(self):
        meta = aidlc.parse_front_matter("---\ndepends_on: []   # optional\nprofile: quick  # suggested: tiny\n---\nx\n")
        self.assertEqual(meta["depends_on"], [])
        self.assertEqual(meta["profile"], "quick")

    def test_quick_route_skips_g1_g2_and_verifies(self):
        self.set_profile("quick   # suggested: small change to one screen")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["profile"], "quick")
        self.assertNotIn("G1", out["route"])
        self.assertTrue(any("no human G1" in n for n in out["route_notes"]))
        self.write_art("spec.md", SPEC)
        code, out = self.complete("ANALYZE")
        self.assertEqual(out["next_stage"], "PLAN", out)  # no gate, no DESIGN

        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["stage"], "PLAN")
        self.write_art("plan.md", PLAN)
        code, out = self.complete("PLAN")
        self.assertEqual(code, 1)
        self.assertTrue(any("Affected files" in e for e in out["errors"]), out)

        self.finish_from_plan()
        self.assertEqual(aidlc.verify_record(REQ, "main"), [])
        code, _ = self.run_cli("verify", "--ci")
        self.assertEqual(code, 0)

        # Tampering: a sealed record whose requirement claims another route than main's is rejected.
        rec_req = self.tmp / ".aidlc" / "records" / REQ / "artifacts" / "requirement.md"
        rec_req.write_text(rec_req.read_text().replace("profile: quick", "profile: full"))
        errors = aidlc.verify_record(REQ, "main")
        self.assertTrue(any(e.startswith("route:") for e in errors), errors)

    def test_sealed_state_route_tampering_detected(self):
        self.to_implement()  # full route
        st = json.loads((self.tmp / ".aidlc/runs" / REQ / "state.json").read_text())
        self.assertEqual(st["profile"], "full")
        self.implement()
        self.complete("IMPLEMENT")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("test-report.md", TEST_REPORT)
        self.complete("TEST")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("review.md", REVIEW)
        self.complete("REVIEW")
        self.approve("G3")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("mr.md", MR)
        self.complete("MR")
        self.assertEqual(aidlc.verify_record(REQ, "main"), [])
        sealed = self.tmp / ".aidlc" / "records" / REQ / "state.json"
        data = json.loads(sealed.read_text())
        data["profile"] = "quick"
        sealed.write_text(json.dumps(data))
        self.assertTrue(any("sealed state says route" in e for e in aidlc.verify_record(REQ, "main")))

    def test_quick_route_has_smaller_limits(self):
        self.set_profile("quick")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("plan.md", PLAN + AFFECTED)
        self.complete("PLAN")
        self.run_cli("next", REQ, "--client", "test")
        self.implement()
        for i in range(6):
            (self.tmp / "src" / f"f{i}.txt").write_text("x\n")
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", f"[{REQ}][T1] more files")
        code, out = self.complete("IMPLEMENT")
        self.assertEqual(code, 1)
        self.assertTrue(any("max-files" in e and "reroute" in e for e in out["errors"]), out)

    def test_sealed_record_does_not_count_against_line_limit(self):
        # Regression: verify counted the sealed record's own lines, so a tiny quick change failed pre-push.
        cfg_path = self.tmp / ".aidlc" / "config.json"
        cfg = json.loads(cfg_path.read_text())
        cfg["profiles"]["quick"]["limits"]["max_lines_changed"] = 20
        cfg_path.write_text(json.dumps(cfg))
        git(self.tmp, "commit", "-qam", "cfg")
        self.set_profile("quick")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.finish_from_plan()
        rec_lines = aidlc.lines_changed("main", "HEAD")
        self.assertGreater(rec_lines, 20)  # the record alone is over the limit
        self.assertEqual(aidlc.verify_record(REQ, "main"), [])
        code, _ = self.run_cli("verify", "--ci")
        self.assertEqual(code, 0)

    def test_unknown_route_refused(self):
        self.set_profile("bogus")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertFalse(out["ok"])
        self.assertIn("Unknown route", out["error"])

    def test_route_that_drops_mandatory_stage_refused(self):
        cfg_path = self.tmp / ".aidlc" / "config.json"
        cfg = json.loads(cfg_path.read_text())
        cfg["profiles"]["nogate"] = {"stages": ["ANALYZE", "PLAN", "IMPLEMENT", "TEST", "REVIEW", "MR"]}
        cfg_path.write_text(json.dumps(cfg))
        git(self.tmp, "commit", "-qam", "cfg")
        self.set_profile("nogate")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertFalse(out["ok"])
        self.assertIn("never be skipped", out["error"])

    def test_reroute_escalates_back_to_missing_gate(self):
        self.set_profile("quick")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("plan.md", PLAN + AFFECTED)
        self.complete("PLAN")
        st = self.reroute("full", "it changes how balances are counted")
        self.assertEqual((st["stage"], st["status"]), ("G1", "AWAITING_APPROVAL"))
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["action"], "STOP")
        self.approve("G1")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["stage"], "DESIGN")

    def test_reroute_downgrade_then_verify(self):
        self.run_cli("next", REQ, "--client", "test")  # full route (no profile in the requirement)
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")  # now waiting at G1
        st = self.reroute("quick", "label change only")
        self.assertEqual((st["stage"], st["status"]), ("PLAN", "PENDING"))
        self.finish_from_plan()
        self.assertEqual(aidlc.verify_record(REQ, "main"), [])

    def test_reroute_is_human_only_and_needs_reason(self):
        self.run_cli("next", REQ, "--client", "test")
        with self.assertRaises(aidlc.AidlcError):
            self.reroute("quick", reason="")
        os.environ["CLAUDECODE"] = "1"
        try:
            with self.assertRaises(aidlc.AidlcError):
                aidlc.do_reroute(REQ, "quick", "x", ask=lambda _: "REROUTE", interactive=True)
        finally:
            os.environ.pop("CLAUDECODE", None)
        deny = aidlc.guard_decision({"tool_name": "Bash", "tool_input": {
            "command": f"python tools/aidlc/aidlc.py reroute {REQ} quick --reason x"}})
        self.assertIsNotNone(deny)

    def test_plan_cannot_cover_unknown_ac(self):
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.approve("G1")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("design.md", DESIGN)
        self.complete("DESIGN")
        self.approve("G2")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("plan.md", PLAN.replace('"AC1", "AC2"', '"AC1", "AC2", "AC9"'))
        code, out = self.complete("PLAN")
        self.assertEqual(code, 1)
        self.assertTrue(any("not in spec.md" in e and "AC9" in e for e in out["errors"]), out)

    def test_trace_matrix(self):
        self.to_implement()
        self.implement()
        code, out = self.run_cli("trace", REQ)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["acceptance_criteria"], ["AC1", "AC2"])
        self.assertEqual(out["matrix"][0]["committed"], ["T1"])
        self.write_art("test-report.md", "## Summary\nAC1 only\n")
        code, out = self.run_cli("trace", REQ)
        self.assertEqual(code, 1)
        self.assertIn("AC2 is not mentioned in test-report.md", out["issues"])

    def test_principles_file_is_a_stage_input(self):
        ctx = self.tmp / ".aidlc" / "context"
        ctx.mkdir(parents=True, exist_ok=True)
        (ctx / "principles.md").write_text("# Principles\n")
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", "principles")
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertIn(".aidlc/context/principles.md", out["inputs"])

    def test_routes_command(self):
        code, out = self.run_cli("routes")
        self.assertEqual(out["default"], "full")
        self.assertEqual(out["routes"]["quick"]["gates"], ["G3"])
        self.assertEqual(out["routes"]["quick"]["limits"]["max_files_changed"], 5)


class Gemini(Base):
    """Gemini CLI sends the same hook JSON shape as Claude, with its own tool names."""

    def gemini(self, tool, **tool_input):
        return aidlc.guard_decision({"hook_event_name": "BeforeTool", "tool_name": tool, "tool_input": tool_input})

    def test_guard_understands_gemini_tools(self):
        self.to_implement()
        state = str(self.tmp / ".aidlc" / "runs" / REQ / "state.json")
        self.assertIsNotNone(self.gemini("write_file", file_path=state, content="{}"))
        self.assertIsNotNone(self.gemini("replace", file_path="README.md", old_string="a", new_string="b"))
        self.assertIsNone(self.gemini("write_file", file_path="src/a.cs", content="x"))
        self.assertIsNotNone(self.gemini("write_file", file_path=".gemini/settings.json", content="{}"))
        self.assertIsNotNone(self.gemini("replace", file_path="GEMINI.md", old_string="a", new_string="b"))
        for cmd in (f"python tools/aidlc/aidlc.py approve {REQ} G1",
                    f"py tools/aidlc/aidlc.py reroute {REQ} quick --reason x",
                    "git push origin main"):
            self.assertIsNotNone(self.gemini("run_shell_command", command=cmd), cmd)
        self.assertIsNone(self.gemini("run_shell_command", command=f"python tools/aidlc/aidlc.py next {REQ}"))
        self.assertIsNone(self.gemini("read_file", file_path=state))

    def test_human_commands_refuse_gemini_shell(self):
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        os.environ["GEMINI_CLI"] = "1"
        try:
            with self.assertRaises(aidlc.AidlcError):
                aidlc.do_decision(REQ, "G1", "APPROVED", ask=lambda _: "APPROVE", interactive=True)
            with self.assertRaises(aidlc.AidlcError):
                aidlc.do_reroute(REQ, "quick", "x", ask=lambda _: "REROUTE", interactive=True)
        finally:
            os.environ.pop("GEMINI_CLI", None)

    def test_hook_log_records_gemini_tool_use(self):
        self.run_cli("next", REQ, "--client", "test")
        payload = {"hook_event_name": "AfterTool", "tool_name": "write_file",
                   "tool_input": {"file_path": str(self.art("spec.md")), "content": "x"}}
        old = sys.stdin
        sys.stdin = io.StringIO(json.dumps(payload))
        try:
            code = aidlc.main(["hook-log", "--client", "gemini-cli"])
        finally:
            sys.stdin = old
        self.assertEqual(code, 0)
        events = [json.loads(l) for l in (self.tmp / ".aidlc" / "runs" / REQ / "audit.jsonl").read_text().splitlines()]
        last = events[-1]
        self.assertEqual(last["actor"], "ai:gemini-cli")
        self.assertEqual(last["action"], "tool.use")
        self.assertEqual(last["tool"], "write_file")
        self.assertTrue(last["target"].endswith("artifacts/spec.md"))
        self.assertEqual(aidlc.verify_chain(self.tmp / ".aidlc" / "runs" / REQ / "audit.jsonl"), [])


class Revise(Base):
    """An AI can reopen an earlier stage of the SAME run (e.g. the plan missed a file)."""

    def revise(self, stage, reason="plan missed docs/notes.txt"):
        return self.run_cli("revise", REQ, "--stage", stage, "--reason", reason, "--client", "test")

    def test_implement_reopens_plan_then_run_seals_and_verifies(self):
        self.to_implement()
        self.implement()
        code, out = self.revise("PLAN")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["gates_reopened"], [])
        st = aidlc.load_state(REQ)
        self.assertEqual((st["stage"], st["status"], st["revisions"]), ("PLAN", "REWORK", 1))
        self.assertIn("G1", aidlc.load_approvals(REQ))  # gates before the reopened stage stay approved
        self.assertIn("plan missed docs/notes.txt", self.art("feedback.md").read_text(encoding="utf-8"))

        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual((out["stage"], out["status"]), ("PLAN", "REWORK"))
        payload = {"tool_name": "Write", "tool_input": {"file_path": str(self.art("plan.md"))}}
        self.assertIsNone(aidlc.guard_decision(payload))  # plan.md is writable again
        plan2 = PLAN.replace('"allowed_files": ["src/**"]', '"allowed_files": ["src/**", "docs/**"]').replace(
            '"covers": ["AC1", "AC2"]}]', '"covers": ["AC1", "AC2"]}, {"id": "T2", "title": "notes", "covers": ["AC1"]}]')
        self.write_art("plan.md", plan2)
        code, out = self.complete("PLAN")
        self.assertEqual(code, 0, out)

        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertEqual(out["tasks_done"], ["T1"])  # the T1 commit still counts
        self.assertEqual(out["tasks_remaining"], ["T2"])
        (self.tmp / "docs").mkdir()
        (self.tmp / "docs" / "notes.txt").write_text("notes\n")
        git(self.tmp, "add", "docs/notes.txt")
        git(self.tmp, "commit", "-q", "-m", f"[{REQ}][T2] notes")
        self.write_art("implementation-notes.md", "## Summary\nok\n## Tasks\n- T1 done\n- T2 done\n")
        code, out = self.complete("IMPLEMENT")
        self.assertEqual(code, 0, out)

        self.run_cli("next", REQ, "--client", "test")
        self.write_art("test-report.md", "## Summary\n## Acceptance criteria evidence\nAC1 ok AC2 ok\n## Test results\npass\n")
        self.assertEqual(self.complete("TEST")[0], 0)
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("review.md", "## Summary\n## Acceptance criteria verification\n## Code quality\n## Security\n"
                                    "## Guardrail report\n## Recommendation\n")
        self.complete("REVIEW")
        self.approve("G3")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("mr.md", "## Summary\n## Changes\n## Acceptance criteria\n## Testing\n## AI disclosure\n")
        code, out = self.complete("MR")
        self.assertEqual(out["status"], "DONE", out)
        self.assertEqual(aidlc.verify_record(REQ, "main"), [])

    def test_only_earlier_stages_with_reason_and_clean_tree(self):
        self.to_implement()
        for stage in ("TEST", "IMPLEMENT", "G2", "INTAKE"):
            code, out = self.revise(stage)
            self.assertEqual(code, 1, (stage, out))
            self.assertFalse(out["ok"])
        code, out = self.revise("PLAN", "   ")
        self.assertEqual(code, 1, out)
        (self.tmp / "src").mkdir(exist_ok=True)
        (self.tmp / "src" / "wip.txt").write_text("x")
        code, out = self.revise("PLAN")
        self.assertIn("uncommitted", out["error"])
        self.assertEqual(aidlc.load_state(REQ)["stage"], "IMPLEMENT")

    def test_reopening_behind_a_gate_needs_human_approval_again(self):
        self.to_implement()
        code, out = self.revise("ANALYZE")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["gates_reopened"], ["G1", "G2"])
        self.assertEqual(aidlc.load_approvals(REQ), {})
        self.run_cli("next", REQ, "--client", "test")
        code, out = self.complete("ANALYZE")
        self.assertEqual(out["status"], "AWAITING_APPROVAL")

    def test_budget_blocks_the_run(self):
        self.to_implement()
        for _ in range(3):
            self.assertEqual(self.revise("PLAN")[0], 0)
            self.run_cli("next", REQ, "--client", "test")
            self.assertEqual(self.complete("PLAN")[0], 0)
            self.run_cli("next", REQ, "--client", "test")
        code, out = self.revise("PLAN")
        self.assertEqual((code, out["status"]), (1, "BLOCKED"))
        self.assertEqual(aidlc.load_state(REQ)["status"], "BLOCKED")
        self.assertEqual(aidlc.verify_chain(aidlc.run_dir(REQ) / "audit.jsonl"), [])


class PlanScope(Base):
    """enforce_plan_scope=false makes the plan's allowed_files advisory: warnings, not blocks."""

    def advisory(self):
        cfg_path = self.tmp / ".aidlc" / "config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["enforce_plan_scope"] = False
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        git(self.tmp, "commit", "-qam", "advisory plan scope")

    def write_payload(self, *parts):
        return {"tool_name": "Write", "tool_input": {"file_path": str(self.tmp.joinpath(*parts))}}

    def test_scope_is_enforced_by_default(self):
        self.to_implement()
        self.assertIn("allowed_files", aidlc.guard_decision(self.write_payload("other", "x.txt")))
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertNotIn("scope_note", out)

    def test_advisory_scope_allows_other_files_and_reports_them(self):
        self.advisory()
        self.to_implement()
        self.assertIsNone(aidlc.guard_decision(self.write_payload("other", "x.txt")))
        self.assertIn("protected", aidlc.guard_decision(self.write_payload("tools", "aidlc", "aidlc.py")))
        code, out = self.run_cli("next", REQ, "--client", "test")
        self.assertIn("scope_note", out)
        self.implement()
        (self.tmp / "other").mkdir()
        (self.tmp / "other" / "x.txt").write_text("x\n")
        git(self.tmp, "add", "other/x.txt")
        git(self.tmp, "commit", "-q", "-m", f"[{REQ}][T1] extra file")
        code, out = self.complete("IMPLEMENT")
        self.assertEqual(code, 0, out)
        scan = aidlc.guardrail_scan(REQ, aidlc.scan_base(aidlc.load_state(REQ)), ["src/**"])
        self.assertEqual(scan["violations"], [])
        self.assertEqual([w["file"] for w in scan["warnings"]], ["other/x.txt"])

    def test_engine_update_merged_from_base_is_not_the_runs_change(self):
        self.to_implement()
        self.implement()
        git(self.tmp, "checkout", "-q", "main")
        (self.tmp / "tools" / "aidlc").mkdir(parents=True, exist_ok=True)
        (self.tmp / "tools" / "aidlc" / "NOTE.txt").write_text("engine update\n")
        git(self.tmp, "add", "tools/aidlc/NOTE.txt")
        git(self.tmp, "commit", "-q", "-m", "engine update on main")
        git(self.tmp, "checkout", "-q", f"aidlc/{REQ}")
        git(self.tmp, "merge", "-q", "--no-edit", "main")
        code, out = self.complete("IMPLEMENT")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
