"""
Tests for token usage tracking (usage.py and its use in aidlc.py). Standard library only:

    python -m unittest discover -s tools/aidlc/tests -v

The AI clients' data folders are faked under AIDLC_USAGE_HOME (set by Base), so the tester's real
transcripts are never read.
"""
import datetime as dt
import json
import sqlite3
import time
import unittest

from test_engine import Base, REQ, SPEC, DESIGN, PLAN, aidlc, git

U = aidlc.usage


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


class Fakes(Base):
    """Writers for each client's on-disk format, as observed on real installs."""

    def setUp(self):
        super().setUp()
        self.tmp = self.tmp.resolve()   # the engine resolves AIDLC_ROOT; clients record the real path

    def claude(self, ts, msg_id, cwd=None, model="claude-opus-5-5", inp=10, cw=100, cr=1000, out=50, repeat=1):
        d = self.home / ".claude" / "projects" / U.claude_slug(str(cwd or self.tmp))
        d.mkdir(parents=True, exist_ok=True)
        line = {"type": "assistant", "timestamp": iso(ts), "sessionId": "s1",
                "message": {"id": msg_id, "model": model,
                            "usage": {"input_tokens": inp, "cache_creation_input_tokens": cw,
                                      "cache_read_input_tokens": cr, "output_tokens": out,
                                      "output_tokens_details": {"thinking_tokens": 7}}}}
        with open(d / "s1.jsonl", "a", encoding="utf-8") as fh:
            for _ in range(repeat):
                fh.write(json.dumps(line) + "\n")

    def gemini(self, ts, msg_id, repeat=1):
        g = self.home / ".gemini"
        (g / "tmp" / "proj" / "chats").mkdir(parents=True, exist_ok=True)
        (g / "projects.json").write_text(json.dumps({"projects": {str(self.tmp).lower(): "proj"}}), encoding="utf-8")
        f = g / "tmp" / "proj" / "chats" / "session-1.jsonl"
        if not f.exists():
            f.write_text(json.dumps({"sessionId": "g1", "kind": "main"}) + "\n", encoding="utf-8")
        line = {"id": msg_id, "type": "gemini", "timestamp": iso(ts), "model": "gemini-3.1-pro-preview",
                "tokens": {"input": 1000, "output": 40, "cached": 600, "thoughts": 20, "tool": 5, "total": 1065}}
        with open(f, "a", encoding="utf-8") as fh:
            for _ in range(repeat):
                fh.write(json.dumps(line) + "\n")

    def copilot(self, rows):
        d = self.home / ".copilot"
        d.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(d / "session-store.db")
        con.execute("create table if not exists sessions (id text primary key, cwd text)")
        con.execute("create table if not exists assistant_usage_events (id integer primary key autoincrement, "
                    "session_id text, model text, input_tokens int, output_tokens int, cache_read_tokens int, "
                    "cache_write_tokens int, reasoning_tokens int, total_nano_aiu int, request_multiplier real, "
                    "initiator text, created_at text, event_id text)")
        for sid, cwd, ts, initiator in rows:
            con.execute("insert or ignore into sessions values (?, ?)", (sid, cwd))
            con.execute("insert into assistant_usage_events (session_id, model, input_tokens, output_tokens, "
                        "cache_read_tokens, cache_write_tokens, reasoning_tokens, total_nano_aiu, "
                        "request_multiplier, initiator, created_at) values (?,?,?,?,?,?,?,?,?,?,?)",
                        (sid, "gpt-x", 200, 30, 50, 0, 3, 5000, 1.0, initiator, iso(ts)))
        con.commit()
        con.close()

    def set_usage_config(self, **usage_cfg):
        p = self.tmp / ".aidlc" / "config.json"
        cfg = json.loads(p.read_text(encoding="utf-8"))
        cfg["usage"] = usage_cfg
        p.write_text(json.dumps(cfg), encoding="utf-8")
        git(self.tmp, "commit", "-q", "-am", "usage config")   # a run needs a clean tree


class Readers(Fakes):
    def test_claude_dedupes_repeated_lines_and_skips_other_projects(self):
        t = time.time()
        self.claude(t, "m1", repeat=3)
        self.claude(t, "m2", cwd=self.tmp.parent / "other-repo")
        calls = U.read_claude(U.norm_dir(self.tmp), t - 10, t + 10)
        self.assertEqual(len(calls), 1)
        c = calls[0]
        self.assertEqual((c["input"], c["cache_write"], c["cache_read"], c["output"], c["reasoning"]),
                         (10, 100, 1000, 50, 7))
        self.assertEqual(len(U.read_claude(None, t - 10, t + 10)), 2)   # machine-wide sees both

    def test_gemini_input_excludes_cache_and_keeps_total(self):
        t = time.time()
        self.gemini(t, "g-1", repeat=4)
        calls = U.read_gemini(U.norm_dir(self.tmp), t - 10, t + 10)
        self.assertEqual(len(calls), 1)
        c = calls[0]
        self.assertEqual((c["input"], c["cache_read"], c["output"], c["reasoning"]), (405, 600, 60, 20))
        self.assertEqual(c["input"] + c["cache_read"] + c["output"], 1065)

    def test_copilot_db_filters_by_session_folder_and_counts_premium(self):
        t = time.time()
        self.copilot([("c1", str(self.tmp), t, "user"), ("c1", str(self.tmp), t, "agent"),
                      ("c2", str(self.tmp.parent / "elsewhere"), t, "user")])
        calls = U.read_copilot_db(U.norm_dir(self.tmp), t - 10, t + 10)
        self.assertEqual(len(calls), 2)
        self.assertEqual(sum(c.get("premium_requests", 0) for c in calls), 1.0)
        self.assertEqual(calls[0]["input"], 200)

    def test_copilot_otel_file_otlp_json(self):
        t = time.time()
        span = {"name": "chat gpt-x", "spanId": "ab12", "endTimeUnixNano": str(int(t * 1e9)),
                "attributes": [{"key": "gen_ai.usage.input_tokens", "value": {"intValue": "300"}},
                               {"key": "gen_ai.usage.output_tokens", "value": {"intValue": "20"}},
                               {"key": "gen_ai.response.model", "value": {"stringValue": "gpt-x"}}]}
        f = self.home / "otel.jsonl"
        f.write_text(json.dumps({"resourceSpans": [{"scopeSpans": [{"spans": [span]}]}]}) + "\n", encoding="utf-8")
        calls = U.read_copilot_otel(str(f), t - 10, t + 10)
        self.assertEqual([(c["model"], c["input"], c["output"], c["scope"]) for c in calls],
                         [("gpt-x", 300, 20, "time-window")])

    def test_missing_client_folders_are_not_errors(self):
        calls, errors = U.read_all(U.norm_dir(self.tmp), 0, time.time(), {})
        self.assertEqual((calls, errors), ([], []))


class Attribution(unittest.TestCase):
    def test_gate_wait_and_blocked_time_are_not_counted(self):
        ev = [{"ts": "2026-01-01T10:00:00Z", "action": "run.created", "stages": ["ANALYZE", "G1", "DESIGN"]},
              {"ts": "2026-01-01T10:00:00Z", "action": "stage.start", "stage": "ANALYZE"},
              {"ts": "2026-01-01T10:10:00Z", "action": "stage.complete", "stage": "ANALYZE"},
              {"ts": "2026-01-01T10:10:00Z", "action": "gate.requested", "gate": "G1"},
              {"ts": "2026-01-01T11:00:00Z", "action": "gate.approve", "gate": "G1"},
              {"ts": "2026-01-01T11:05:00Z", "action": "stage.start", "stage": "DESIGN"},
              {"ts": "2026-01-01T11:20:00Z", "action": "run.blocked", "stage": "DESIGN"},
              {"ts": "2026-01-01T12:00:00Z", "action": "run.unblocked", "stage": "DESIGN"},
              {"ts": "2026-01-01T13:00:00Z", "action": "run.sealed"}]
        segs = U.timeline(ev)
        at = lambda hms: U.stage_at(segs, U.parse_ts(f"2026-01-01T{hms}Z"))
        self.assertIsNone(at("09:59:59"))           # before the run
        self.assertEqual(at("10:05:00"), "ANALYZE")
        self.assertIsNone(at("10:30:00"))           # waiting for the human at G1
        self.assertEqual(at("11:02:00"), "G1")      # after approval, before the AI starts DESIGN
        self.assertEqual(at("11:10:00"), "DESIGN")
        self.assertIsNone(at("11:30:00"))           # BLOCKED
        self.assertEqual(at("12:30:00"), "DESIGN")
        self.assertIsNone(at("13:00:01"))           # sealed


class EngineIntegration(Fakes):
    def full_run(self, during_analyze):
        self.run_cli("next", REQ, "--client", "test")
        during_analyze()
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.approve("G1")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("design.md", DESIGN)
        self.complete("DESIGN")
        self.approve("G2")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("plan.md", PLAN)
        self.complete("PLAN")
        self.run_cli("next", REQ, "--client", "test")
        self.implement()
        self.complete("IMPLEMENT")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("test-report.md", "## Summary\n## Acceptance criteria evidence\nAC1 ok AC2 ok\n## Test results\npass\n")
        self.complete("TEST")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("review.md", "## Summary\n## Acceptance criteria verification\n## Code quality\n## Security\n"
                                    "## Guardrail report\n## Recommendation\n")
        self.complete("REVIEW")
        self.approve("G3")
        self.run_cli("next", REQ, "--client", "test")
        self.write_art("mr.md", "## Summary\n## Changes\n## Acceptance criteria\n## Testing\n## AI disclosure\n")
        code, out = self.complete("MR")
        self.assertEqual(out["status"], "DONE", out)

    def test_complete_records_usage_per_stage_and_seal_keeps_it(self):
        self.set_usage_config(clients={"claude-code": {"plan": "test plan", "monthly_fee": 100}})

        def during_analyze():
            t = time.time()
            self.claude(t, "m1", repeat=2)
            self.gemini(t, "g-1")
            self.claude(t, "m-other", cwd=self.tmp.parent / "not-this-repo")   # same month, other project

        self.full_run(during_analyze)
        rec = self.tmp / ".aidlc" / "records" / REQ
        calls = U.load_calls(rec / "usage.jsonl")
        self.assertEqual(sorted(c["key"] for c in calls), ["claude:m1", "gemini:g-1"])
        self.assertEqual({c["stage"] for c in calls}, {"ANALYZE"})
        summary = json.loads((rec / "usage.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["by_stage"]["ANALYZE"]["calls"], 2)
        events = [json.loads(l) for l in (rec / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
        analyze = [e for e in events if e["action"] == "usage.summary" and e["stage"] == "ANALYZE"]
        self.assertEqual(analyze[0]["calls"], 2)
        # the sealed record still verifies (records/<ID>/ is outside the scope and line limits)
        self.assertEqual(aidlc.verify_record(REQ, "main"), [])

        code, out = self.run_cli("usage", REQ, "--json")
        self.assertEqual(code, 0, out)
        sp = out["runs"][0]["spend"]
        claude = [r for r in sp["rows"] if r["client"] == "claude-code"][0]
        self.assertAlmostEqual(claude["share_of_month"], 0.5)      # two identical calls, one is this run's
        self.assertAlmostEqual(claude["plan_share"], 50.0)
        gem = [r for r in sp["rows"] if r["client"] == "gemini-cli"][0]
        self.assertIsNone(gem["plan_share"])
        self.assertTrue(any("gemini-cli: monthly_fee" in n for n in sp["notes"]))

        code, text = self.run_cli("usage", "--all")
        self.assertIn(REQ, text)

    def test_usage_never_blocks_a_stage(self):
        self.set_usage_config(enabled=True)
        self.run_cli("next", REQ, "--client", "test")
        (self.home / ".copilot").mkdir()
        (self.home / ".copilot" / "session-store.db").write_text("not a database", encoding="utf-8")
        self.write_art("spec.md", SPEC)
        code, out = self.complete("ANALYZE")
        self.assertEqual(out["status"], "AWAITING_APPROVAL", out)

    def test_disabled_writes_nothing(self):
        self.set_usage_config(enabled=False)
        self.run_cli("next", REQ, "--client", "test")
        self.claude(time.time(), "m1")
        self.write_art("spec.md", SPEC)
        self.complete("ANALYZE")
        self.assertFalse((self.tmp / ".aidlc" / "runs" / REQ / "usage.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
