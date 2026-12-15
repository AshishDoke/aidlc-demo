"""
AIDLC token usage and spend per run. Standard library only; loaded by aidlc.py.

What it does
  * Reads the token counts each AI client already records on this machine:
      claude-code  ~/.claude/projects/<repo-slug>/**/*.jsonl          (message.usage)
      gemini-cli   ~/.gemini/tmp/<project>/chats/*.jsonl | *.json      (tokens)
      copilot      ~/.copilot/session-store.db  assistant_usage_events  (Copilot CLI runtime)
      copilot      optional VS Code Copilot Chat OpenTelemetry file    (usage.copilot_otel_file)
  * Attributes each model call to a run stage by time, using the run's audit log. Calls made while the
    run waits at a human gate or is BLOCKED are not counted.
  * Spend is never stored. It is derived when asked: the run's share of the client's monthly plan fee,
    share = run's weighted tokens / all weighted tokens used with that client on this machine that month.

Token fields (normalised so that, per client, their sum is the client's own total):
  input        prompt tokens not read from cache
  cache_write  prompt tokens written to cache
  cache_read   prompt tokens read from cache
  output       generated tokens, reasoning included
  reasoning    "of which reasoning" (already inside output; informational)
No prompt, response or file content is copied into the records.
"""
from __future__ import annotations

import calendar
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Iterable, Iterator, Optional

TOKEN_FIELDS = ("input", "cache_write", "cache_read", "output", "reasoning")
DEFAULT_WEIGHTS = {"input": 1.0, "cache_write": 1.25, "cache_read": 0.1, "output": 5.0}
PAUSE_ON = {"gate.requested", "run.blocked"}
PAUSE_OFF = {"gate.approve", "gate.reject", "run.unblocked"}
EMPTY = {"calls": 0, **{f: 0 for f in TOKEN_FIELDS}}


# ----------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------
def home() -> Path:
    """Where the clients keep their data. AIDLC_USAGE_HOME overrides it (tests)."""
    env = os.environ.get("AIDLC_USAGE_HOME")
    return Path(env) if env else Path.home()


def parse_ts(value) -> Optional[float]:
    """ISO-8601 string, epoch seconds/ms/ns, or [sec, nanos] -> epoch seconds."""
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return float(value[0]) + float(value[1]) / 1e9
    if isinstance(value, (int, float)) or (isinstance(value, str) and value.isdigit()):
        v = float(value)
        return v / 1e9 if v > 1e17 else v / 1e3 if v > 1e11 else v
    try:
        s = str(value).strip().replace(" ", "T")
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.timestamp()
    except ValueError:
        return None


def iso(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def month_bounds(month: str) -> tuple[float, float]:
    y, m = (int(x) for x in month.split("-"))
    start = dt.datetime(y, m, 1, tzinfo=dt.timezone.utc)
    end = start + dt.timedelta(days=calendar.monthrange(y, m)[1])
    return start.timestamp(), end.timestamp()


def norm_dir(p) -> str:
    return os.path.normcase(os.path.normpath(str(p))).rstrip("\\/")


def in_repo(cwd: Optional[str], repo: str) -> bool:
    if not cwd:
        return False
    c = norm_dir(cwd)
    return c == repo or c.startswith(repo + os.sep)


def num(v) -> int:
    try:
        return int(float(v or 0))
    except (TypeError, ValueError):
        return 0


def call(client: str, key: str, ts: float, model: Optional[str], session: Optional[str], **tokens) -> dict:
    rec = {"key": key, "ts": iso(ts), "client": client, "model": model or "unknown", "session": session}
    rec.update({f: num(tokens.get(f)) for f in TOKEN_FIELDS})
    for extra in ("premium_requests", "nano_aiu", "scope"):
        if tokens.get(extra) not in (None, 0, ""):
            rec[extra] = tokens[extra]
    return rec


def _files(dirs: Iterable[Path], patterns: tuple[str, ...], since: float) -> Iterator[Path]:
    seen = set()
    for d in dirs:
        for pat in patterns:
            for f in glob.glob(str(d / pat), recursive=True):
                try:
                    if f not in seen and os.path.getmtime(f) >= since:
                        seen.add(f)
                        yield Path(f)
                except OSError:
                    continue


def _dedupe(records: Iterable[dict]) -> list[dict]:
    """Clients write one reply on several lines; keep the last copy of each key."""
    out: dict[str, dict] = {}
    for r in records:
        out[r["key"]] = r
    return list(out.values())


# ----------------------------------------------------------------------------
# readers: each returns normalised calls with since <= ts < until (repo None = whole machine)
# ----------------------------------------------------------------------------
def claude_slug(path: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


def read_claude(repo: Optional[str], since: float, until: float) -> list[dict]:
    base = home() / ".claude" / "projects"
    if not base.is_dir():
        return []
    dirs = [d for d in base.iterdir() if d.is_dir()]
    if repo is not None:
        want = claude_slug(repo).lower()
        dirs = [d for d in dirs if d.name.lower() == want]
    out = []
    for f in _files(dirs, ("**/*.jsonl",), since):
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}
                u, model, ts = msg.get("usage"), msg.get("model"), parse_ts(ev.get("timestamp"))
                if ev.get("type") != "assistant" or not isinstance(u, dict) or model == "<synthetic>" or ts is None:
                    continue
                if not since <= ts < until:
                    continue
                out.append(call("claude-code", f"claude:{msg.get('id') or ev.get('uuid')}", ts, model,
                                ev.get("sessionId"),
                                input=u.get("input_tokens"), cache_write=u.get("cache_creation_input_tokens"),
                                cache_read=u.get("cache_read_input_tokens"), output=u.get("output_tokens"),
                                reasoning=(u.get("output_tokens_details") or {}).get("thinking_tokens")))
    return _dedupe(out)


def gemini_dirs(repo: Optional[str]) -> list[Path]:
    base = home() / ".gemini" / "tmp"
    if not base.is_dir():
        return []
    if repo is None:
        return [d for d in base.iterdir() if d.is_dir()]
    names = set()
    try:
        projects = json.loads((home() / ".gemini" / "projects.json").read_text(encoding="utf-8")).get("projects", {})
        names |= {name for path, name in projects.items() if norm_dir(path) == repo}
    except (OSError, ValueError, AttributeError):
        pass
    for variant in {repo, repo.lower(), os.path.normpath(repo)}:      # older versions: sha256 of the path
        names.add(hashlib.sha256(variant.encode("utf-8")).hexdigest())
    return [base / n for n in sorted(names) if (base / n).is_dir()]


def _gemini_msg(m: dict) -> Optional[dict]:
    t, ts = m.get("tokens"), parse_ts(m.get("timestamp"))
    if m.get("type") != "gemini" or not isinstance(t, dict) or ts is None or not m.get("id"):
        return None
    cached, thoughts = num(t.get("cached")), num(t.get("thoughts"))
    # Gemini's "input" includes cached tokens; "tool" and "thoughts" are counted separately. Total is preserved.
    return {"ts": ts, "id": m["id"], "model": m.get("model"),
            "input": max(0, num(t.get("input")) - cached) + num(t.get("tool")), "cache_read": cached,
            "output": num(t.get("output")) + thoughts, "reasoning": thoughts}


def read_gemini(repo: Optional[str], since: float, until: float) -> list[dict]:
    out = []
    for f in _files(gemini_dirs(repo), ("chats/*.jsonl", "chats/*.json"), since):
        text = f.read_text(encoding="utf-8", errors="replace")
        session, msgs = None, []
        if f.suffix == ".json":
            try:
                doc = json.loads(text)
            except json.JSONDecodeError:
                continue
            session, msgs = doc.get("sessionId"), doc.get("messages") or []
        else:
            for line in text.splitlines():
                try:
                    obj = json.loads(line) if line.strip() else None
                except json.JSONDecodeError:
                    obj = None
                if isinstance(obj, dict):
                    session = session or obj.get("sessionId")
                    msgs.append(obj)
        for m in msgs:
            g = _gemini_msg(m) if isinstance(m, dict) else None
            if g and since <= g["ts"] < until:
                out.append(call("gemini-cli", f"gemini:{g['id']}", g["ts"], g["model"], session,
                                input=g["input"], cache_read=g["cache_read"], output=g["output"],
                                reasoning=g["reasoning"]))
    return _dedupe(out)


def _open_ro(db: Path) -> sqlite3.Connection:
    try:
        con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=5)
        con.execute("select 1 from sqlite_master limit 1")
        return con
    except sqlite3.Error:   # database busy in WAL mode: read a private copy instead
        tmp = Path(tempfile.mkdtemp(prefix="aidlc-usage-"))
        for suffix in ("", "-wal", "-shm"):
            src = Path(str(db) + suffix)
            if src.exists():
                shutil.copy2(src, tmp / (db.name + suffix))
        return sqlite3.connect(str(tmp / db.name))


def read_copilot_db(repo: Optional[str], since: float, until: float) -> list[dict]:
    db = home() / ".copilot" / "session-store.db"
    if not db.exists():
        return []
    con = _open_ro(db)
    try:
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute("select e.*, s.cwd as session_cwd from assistant_usage_events e "
                                             "left join sessions s on s.id = e.session_id")]
    except sqlite3.Error:
        return []
    finally:
        con.close()
    out = []
    for r in rows:
        ts = parse_ts(r.get("created_at"))
        if ts is None or not since <= ts < until:
            continue
        if repo is not None and not in_repo(r.get("session_cwd"), repo):
            continue
        # Assumption to check against GitHub billing: a premium request is a user-initiated request
        # times its model multiplier; agent follow-up calls are not billed separately.
        premium = float(r.get("request_multiplier") or 0) if r.get("initiator") == "user" else 0
        key = r.get("event_id") or f"{r.get('session_id')}:{r.get('id')}"
        out.append(call("copilot", f"copilot:{key}", ts, r.get("model"), r.get("session_id"),
                        input=r.get("input_tokens"), cache_write=r.get("cache_write_tokens"),
                        cache_read=r.get("cache_read_tokens"), output=r.get("output_tokens"),
                        reasoning=r.get("reasoning_tokens"),
                        premium_requests=premium, nano_aiu=num(r.get("total_nano_aiu"))))
    return _dedupe(out)


def _attrs(span: dict) -> dict:
    a = span.get("attributes")
    if isinstance(a, dict):
        return a
    out = {}
    for item in a or []:                        # OTLP JSON: [{"key": k, "value": {"intValue": "5"}}]
        if isinstance(item, dict) and "key" in item:
            v = item.get("value")
            out[item["key"]] = next(iter(v.values()), None) if isinstance(v, dict) else v
    return out


def _spans(obj) -> Iterator[dict]:
    if isinstance(obj, dict):
        if "attributes" in obj and ("name" in obj or "spanId" in obj or "spanContext" in obj):
            yield obj
        for v in obj.values():
            if isinstance(v, (dict, list)):
                yield from _spans(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _spans(v)


def read_copilot_otel(path: Optional[str], since: float, until: float) -> list[dict]:
    """VS Code Copilot Chat OpenTelemetry file export: one 'chat' span per model call. Spans carry no
    working directory, so these calls are matched to a run by time only (scope 'time-window')."""
    if not path:
        return []
    f = Path(os.path.expandvars(os.path.expanduser(path)))
    if not f.is_file() or os.path.getmtime(f) < since:
        return []
    out = []
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        for span in _spans(obj):
            a = _attrs(span)
            if "gen_ai.usage.input_tokens" not in a or not str(span.get("name", "chat")).startswith("chat"):
                continue
            ts = parse_ts(span.get("endTimeUnixNano") or span.get("endTime") or span.get("startTimeUnixNano")
                          or span.get("startTime") or span.get("timestamp"))
            if ts is None or not since <= ts < until:
                continue
            sid = span.get("spanId") or (span.get("spanContext") or {}).get("spanId") or f"{ts}"
            out.append(call("copilot", f"copilot-otel:{sid}", ts,
                            a.get("gen_ai.response.model") or a.get("gen_ai.request.model"),
                            a.get("gen_ai.conversation.id"),
                            input=a.get("gen_ai.usage.input_tokens"),
                            cache_read=a.get("gen_ai.usage.cache_read.input_tokens"),
                            cache_write=a.get("gen_ai.usage.cache_creation.input_tokens"),
                            output=a.get("gen_ai.usage.output_tokens"),
                            reasoning=a.get("gen_ai.usage.reasoning.output_tokens"), scope="time-window"))
    return _dedupe(out)


def read_all(repo: Optional[str], since: float, until: float, cfg: dict) -> tuple[list[dict], list[str]]:
    calls, errors = [], []
    readers = (("claude-code", lambda: read_claude(repo, since, until)),
               ("gemini-cli", lambda: read_gemini(repo, since, until)),
               ("copilot", lambda: read_copilot_db(repo, since, until)),
               ("copilot-otel", lambda: read_copilot_otel(cfg.get("copilot_otel_file"), since, until)))
    for name, fn in readers:
        try:
            calls += fn()
        except Exception as exc:  # one client's format change must not hide the others
            errors.append(f"{name}: {type(exc).__name__}: {exc}")
    return calls, errors


# ----------------------------------------------------------------------------
# attribution: which stage the run was in at time t (from its audit log)
# ----------------------------------------------------------------------------
def timeline(events: list[dict]) -> list[tuple[float, Optional[str], bool]]:
    """[(from_ts, stage_label, paused)] in log order; label None = outside the run."""
    segs, label, paused = [], None, False
    for ev in events:
        ts, action = parse_ts(ev.get("ts")), ev.get("action", "")
        if ts is None:
            continue
        if action == "run.created":
            label, paused = (ev.get("stages") or ["ANALYZE"])[0], False
        elif action in ("run.sealed", "run.sealed_commit"):
            label = None
        elif label is None:
            continue
        if action in PAUSE_ON:
            paused = True
        elif action in PAUSE_OFF:
            paused = False
        if label is not None and action != "run.created":
            label = ev.get("gate") or ev.get("stage") or label
        segs.append((ts, label, paused))
    return segs


def stage_at(segs: list[tuple[float, Optional[str], bool]], ts: float) -> Optional[str]:
    current = None
    for start, label, paused in segs:
        if start > ts:
            break
        current = None if (label is None or paused) else label
    return current


def attribute(calls: Iterable[dict], events: list[dict]) -> list[dict]:
    segs = timeline(events)
    out = []
    for c in calls:
        stage = stage_at(segs, parse_ts(c["ts"]))
        if stage:
            out.append({**c, "stage": stage})
    return out


# ----------------------------------------------------------------------------
# per-run file .aidlc/runs/<ID>/usage.jsonl, merged by key (clients delete old transcripts)
# ----------------------------------------------------------------------------
def load_calls(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def save_calls(path: Path, calls: list[dict]) -> None:
    calls = sorted(calls, key=lambda c: (c["ts"], c["key"]))
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n" for c in calls),
                   encoding="utf-8")
    os.replace(tmp, path)


def collect(run_dir: Path, repo_root: Path, cfg: dict) -> dict:
    """Read the clients' records, attribute them to this run and merge them into usage.jsonl."""
    events = [json.loads(l) for l in (run_dir / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    created = next((parse_ts(e.get("ts")) for e in events if e.get("action") == "run.created"), None)
    if created is None:
        return {"calls": 0, "new": 0, "errors": ["no run.created event in the audit log"]}
    until = dt.datetime.now(dt.timezone.utc).timestamp() + 60
    found, errors = read_all(norm_dir(repo_root), created, until, cfg)
    path = run_dir / "usage.jsonl"
    merged = {c["key"]: c for c in load_calls(path)}
    before = len(merged)
    for c in attribute(found, events):
        merged[c["key"]] = c
    save_calls(path, list(merged.values()))
    return {"calls": len(merged), "new": len(merged) - before, "errors": errors}


def totals(calls: Iterable[dict], by: tuple[str, ...] = ()) -> dict:
    out: dict = {}
    for c in calls:
        k = " | ".join(str(c.get(f)) for f in by) if by else "total"
        t = out.setdefault(k, dict(EMPTY))
        t["calls"] += 1
        for f in TOKEN_FIELDS:
            t[f] += num(c.get(f))
    return out


def summary(calls: list[dict]) -> dict:
    return {"total": totals(calls).get("total", dict(EMPTY)),
            "by_stage": totals(calls, ("stage",)),
            "by_client_model": totals(calls, ("client", "model")),
            "months": sorted({c["ts"][:7] for c in calls})}


# ----------------------------------------------------------------------------
# spend: share of the monthly plan fee (derived when asked, never stored in records)
# ----------------------------------------------------------------------------
def weighted(c: dict, weights: dict) -> float:
    return sum(num(c.get(f)) * float(weights.get(f, 0)) for f in ("input", "cache_write", "cache_read", "output"))


def month_totals(month: str, cfg: dict, cache_path: Optional[Path]) -> dict:
    """Machine-wide weighted tokens and premium requests per client for one month (past months cached)."""
    cache = {}
    if cache_path and cache_path.exists():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except ValueError:
            cache = {}
    weights = {**DEFAULT_WEIGHTS, **(cfg.get("share_weights") or {})}
    hit = cache.get(month)
    if hit and hit.get("final") and hit.get("weights") == weights:
        return hit
    start, end = month_bounds(month)
    now = dt.datetime.now(dt.timezone.utc).timestamp()
    calls, errors = read_all(None, start, end, cfg)
    res = {"final": now >= end, "computed_at": iso(now), "weights": weights, "errors": errors, "clients": {}}
    for c in calls:
        t = res["clients"].setdefault(c["client"], {"weighted": 0.0, "premium_requests": 0.0})
        t["weighted"] += weighted(c, weights)
        t["premium_requests"] += float(c.get("premium_requests") or 0)
    if cache_path:
        cache[month] = res
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
    return res


def spend(calls: list[dict], cfg: dict, cache_path: Optional[Path] = None) -> dict:
    weights = {**DEFAULT_WEIGHTS, **(cfg.get("share_weights") or {})}
    plans = cfg.get("clients") or {}
    groups: dict[tuple[str, str], list[dict]] = {}
    for c in calls:
        groups.setdefault((c["client"], c["ts"][:7]), []).append(c)
    rows, total, notes = [], 0.0, set()
    for (client, month), cs in sorted(groups.items()):
        plan = plans.get(client) or {}
        mt = month_totals(month, cfg, cache_path)
        machine = mt["clients"].get(client, {"weighted": 0.0, "premium_requests": 0.0})
        run_w = sum(weighted(c, weights) for c in cs)
        # The run's calls are part of the machine total; min() guards a total read after transcripts were deleted.
        share = min(1.0, run_w / machine["weighted"]) if machine["weighted"] else 1.0
        fee = plan.get("monthly_fee")
        amount = None if fee is None else float(fee) * share
        run_prem = sum(float(c.get("premium_requests") or 0) for c in cs)
        allowance, price = plan.get("premium_allowance"), plan.get("premium_overage_price")
        over = None
        if run_prem and allowance is not None and price is not None and machine["premium_requests"]:
            extra = max(0.0, machine["premium_requests"] - float(allowance)) * float(price)
            over = extra * min(1.0, run_prem / machine["premium_requests"])
        if amount is None:
            notes.add(f"{client}: monthly_fee is not set in .aidlc/config.json usage.clients")
        notes.update(mt.get("errors") or [])
        total += (amount or 0) + (over or 0)
        rows.append({"client": client, "month": month, "plan": plan.get("plan") or "",
                     "share_of_month": round(share, 6), "monthly_fee": fee,
                     "plan_share": None if amount is None else round(amount, 4),
                     "premium_requests": round(run_prem, 2),
                     "premium_overage": None if over is None else round(over, 4),
                     "provisional": not mt["final"]})
    return {"currency": cfg.get("currency", "USD"), "total": round(total, 4), "rows": rows,
            "provisional": any(r["provisional"] for r in rows), "notes": sorted(notes),
            "basis": "share of each client's monthly plan fee, by weighted tokens used on this machine that month"}
