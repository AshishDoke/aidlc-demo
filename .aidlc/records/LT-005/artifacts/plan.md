# LT-005 Leave rules from HR: Plan

## Tasks
- **T1**: Deterministic clock and weekday-safe demo data (covers AC11).
  - Add `TestClock`, and make `TestAppFactory` use a fixed clock (2026-11-02 12:00 UTC).
  - Pass a `TestClock` in the service tests that add requests.
  - Make `DecisionApiTests` compare the decision time with the fixed clock.
  - `DemoSeeder`: dates moved with `NextWeekday`, and the seed day passed through.
  - `Program.cs`: seed with the registered clock.
  - Add `SeedTests.Seed_succeeds_on_every_day_of_the_week`.

  No rule changes yet. Every existing test must still pass.
- **T2**: The past, length and weekend rules (covers AC1, AC2, AC3, AC4, AC8, AC9, AC10).
  - In `LeaveRequestService.AddAsync`: add the optional `today`, rule 1 (past, with the 7-day sick grace period), rule 3 (at most 10
    calendar days) and rule 5 (not only a weekend), collected with the existing checks.
  - Add `LeaveRulesApiTests` for these rules, the unchanged rules 2 and 6, and several broken rules at once, plus service boundary tests.
  - Adjust any existing test date that now breaks a rule (listed in the notes).
- **T3**: The overlap rule (covers AC5, AC6, AC7, AC10).
  - In `AddAsync`, check the same person's pending or approved requests sharing any day (field `dates`). Rejected ones are ignored.
  - Add `LeaveRulesApiTests` for one shared day, adjacent days, a rejected request not blocking, and different people.
  - Adjust any existing test that asks twice for overlapping days.
- **T4**: Manager page guard carried over from the LT-004 review (covers AC12). `openDecision` in `manager.js` returns while a decision
  is being sent. Add the matching `ManagerPageTests` assertion.

`allowed_files` covers the design's "Affected files". Test files use the test-project glob, because the design allows adjusting
other existing tests whose dates collide with the new rules.

## Plan data
```aidlc-plan
{
  "tasks": [
    {"id": "T1", "title": "Deterministic clock and weekday-safe demo data", "covers": ["AC11"]},
    {"id": "T2", "title": "Rules: not in the past (sick grace), at most 10 days, not only a weekend", "covers": ["AC1", "AC2", "AC3", "AC4", "AC8", "AC9", "AC10"]},
    {"id": "T3", "title": "Rule: no overlapping requests unless the earlier one was rejected", "covers": ["AC5", "AC6", "AC7", "AC10"]},
    {"id": "T4", "title": "Manager page: ignore other rows while a decision is being sent", "covers": ["AC12"]}
  ],
  "allowed_files": [
    "app/src/LeaveTracker.Api/Services/LeaveRequestService.cs",
    "app/src/LeaveTracker.Api/Data/DemoSeeder.cs",
    "app/src/LeaveTracker.Api/Program.cs",
    "app/src/LeaveTracker.Api/wwwroot/js/manager.js",
    "app/tests/LeaveTracker.Tests/**"
  ],
  "test_command": "dotnet test app/LeaveTracker.sln"
}
```
