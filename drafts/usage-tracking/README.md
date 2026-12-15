# Proposal: token usage and spend per AIDLC run

Status: **draft for human review**. It changes protected paths (`tools/aidlc/**`, `.aidlc/config.json`),
so an agent wrote it here and a human applies it.

## What it adds

- Each time a stage completes, `aidlc.py complete` reads the token counts that Claude Code, Gemini CLI and
  Copilot already save on this machine. It matches each model call to the stage that was running at
  that time, stores the calls in `.aidlc/runs/<ID>/usage.jsonl` and adds one `usage.summary` event per
  stage to the audit log.
- When the run is sealed, `usage.jsonl` and a `usage.json` summary are copied into `.aidlc/records/<ID>/`,
  so they are committed with the run.
- `aidlc.py usage <ID>` shows tokens by stage and by client/model, plus **spend**: the run's share of
  each tool's monthly plan fee. `aidlc.py usage --all` gives one line per run.
- Usage tracking never fails a stage. If a tool's files can't be read, that tool is skipped and the error
  goes into the `usage.summary` event.

No prompts, responses or file contents are copied: only timestamps, model names, session ids and token counts.

## Where the numbers come from

| Client | Source on this machine | Matched to this repo by |
|---|---|---|
| Claude Code | `~/.claude/projects/<repo-path-slug>/**/*.jsonl` (`message.usage`; subagent transcripts included) | project folder |
| Gemini CLI | `~/.gemini/tmp/<project>/chats/*.jsonl` (`tokens`); project name looked up in `~/.gemini/projects.json` | project folder |
| Copilot CLI (also VS Code "Copilot CLI" sessions) | `~/.copilot/session-store.db`, table `assistant_usage_events` | the session's `cwd` |
| VS Code Copilot Chat (optional) | OpenTelemetry file export, see below | time only |

Each model call is counted once, because the tools repeat the same reply on several lines.
The token fields are normalised so totals mean the same thing for every tool:
`input` (not from cache), `cache_write`, `cache_read`, `output` (reasoning included), `reasoning` (the
reasoning part of `output`, for information). Gemini's own `input` includes cached tokens, and the
engine separates them.

## How calls are matched to stages

The run's `audit.jsonl` gives the stage at any moment. A model call is counted for the run when all of
these are true:
- it was made in this repo
- it happened after `run.created` and before `run.sealed`
- the run was **not** waiting at a human gate or `BLOCKED` at that time

The single call the AI makes right after a gate approval is labelled with the gate (for example `G1`).

**Known limitation:** any AI session working in this repo while a run is in progress is counted towards
that run. Against real data, LT-007 (a Gemini run) also picks up 5 Claude Code calls during its MR
stage, because a Claude session ran commands in the repo at that time (audit events 17 to 19).

## Spend: share of the plan fees (no API keys)

The tools are used through subscriptions, so no per-run bill exists. Spend is calculated when you ask
for it and is never stored in the records:

```
run spend for a tool and month = monthly_fee × (run's weighted tokens ÷ all weighted tokens used
                                               with that tool on this machine that month)
weighted tokens = input×1 + cache_write×1.25 + cache_read×0.1 + output×5     (editable: share_weights)
```

- **Current month:** figures are marked *provisional* until the month ends. Totals for finished months
  are cached in `.aidlc/runs/.usage-months.json`, which is gitignored like the rest of `runs/`.
- **Other devices:** if you also use these tools on another machine, the share on this machine is
  overstated.
- **Copilot premium requests:** charged beyond `premium_allowance` at `premium_overage_price`, split by
  the run's premium requests. Assumption to check against GitHub billing: a premium request is a
  user-initiated request times its model multiplier.

## How to apply

1. Read `usage-tracking.patch` (it is also unpacked in `tools/aidlc/` here for easy reading).
2. On a branch, from the repo root:
   ```
   git apply drafts/usage-tracking/usage-tracking.patch
   git apply --directory=aidlc-starter-kit drafts/usage-tracking/usage-tracking.patch   # keep the kit in sync
   ```
3. Add this to `.aidlc/config.json` (and the starter kit's copy), filling in your plan fees:
   ```json
   "usage": {
     "enabled": true,
     "currency": "USD",
     "clients": {
       "claude-code": { "plan": "<your Claude plan>", "monthly_fee": null },
       "gemini-cli":  { "plan": "Gemini Code Assist for individuals (free)", "monthly_fee": 0 },
       "copilot":     { "plan": "<your Copilot plan>", "monthly_fee": null,
                        "premium_allowance": null, "premium_overage_price": null }
     },
     "share_weights": { "input": 1, "cache_write": 1.25, "cache_read": 0.1, "output": 5 },
     "copilot_otel_file": null
   }
   ```
   A fee left as `null` shows as "fee not set". The tokens are still reported.
4. Run the engine tests: `python -m unittest discover -s tools/aidlc/tests -v`.
5. Optional, for VS Code Copilot Chat: in your *user* settings, turn on the OpenTelemetry file export
   and point `copilot_otel_file` at the same file. The setting names below come from the VS Code docs
   ("Monitor agent usage with OpenTelemetry"); confirm them for your VS Code version:
   ```json
   "github.copilot.chat.otel.enabled": true,
   "github.copilot.chat.otel.exporterType": "file",
   "github.copilot.chat.otel.outfile": "C:/Users/<you>/.aidlc/copilot-otel.jsonl"
   ```
   Keep this file outside the repo. The engine reads only the `chat` spans' token counts and model names.

## Not verified yet

- **VS Code Copilot Chat OpenTelemetry:** the reader handles the standard OTLP JSON shape, but no real
  export existed on this machine to test against.
- **Copilot `input_tokens`:** whether it excludes cached tokens has not been checked. The pricing details
  Copilot stores list `input` and `cache_read` as separate items, which suggests it does.
- **Gemini CLI:** the docs say it was replaced by Antigravity CLI in June 2026. Version 0.72.0, installed
  here, writes the format above, but a later version may change it. Each tool has its own small reader,
  so a format change breaks only that tool.

## Files

| File | Change |
|---|---|
| `tools/aidlc/usage.py` | new: readers, matching calls to stages, summaries, spend |
| `tools/aidlc/aidlc.py` | loads `usage.py`; `complete` records usage; `seal` copies it; new `usage` command; engine 1.3.0 |
| `tools/aidlc/tests/test_usage.py` | new: 9 tests (each tool's reader, gate and blocked pauses, full sealed run, spend share, never blocks, disabled) |
| `tools/aidlc/tests/test_engine.py` | tests use a fake home folder (`AIDLC_USAGE_HOME`), so they never read the tester's real transcripts |
| `run_tests.py` | not part of the patch: runs the suite against this draft using the repo's real config |
