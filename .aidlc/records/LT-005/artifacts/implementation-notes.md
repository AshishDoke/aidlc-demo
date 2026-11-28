# LT-005 Leave rules from HR: Implementation notes

## Summary
HR's rules are now checked whenever someone asks for leave, all in `LeaveRequestService.AddAsync`:
- not in the past (sick leave up to 7 days late)
- at most 10 calendar days
- no overlap with the same person's pending or approved requests
- not only a weekend
- the existing rules, last day not before first day and reason at most 500 characters, are unchanged

Every broken rule is reported at once. The past, sick and weekend messages go on `firstDay`, length on `lastDay`, and overlap on
`dates`, which the employee page shows in its summary. No API shape or UI change was needed for the rules.

Other changes:
- **Demo data:** still goes through the rules, with weekday-safe dates.
- **Tests:** they now run against a fixed clock, Monday 2026-11-02, so they don't change result as the real date moves on.
- **Manager page:** the LT-004 known issue (a result lost when another row is opened while sending) is fixed.

There are 162 tests: 132 earlier plus 30 new cases.

## Tasks
### T1: Deterministic clock and weekday-safe demo data
- Commit: 977f189
- Changes:
  - New `TestClock`: settable UTC now, with `LocalTimeZone = UTC`.
  - `TestAppFactory` registers it as the host's `TimeProvider` (`factory.Clock`).
  - `LeaveRequestServiceTests` passes `_clock` to every service it creates.
  - `DecisionApiTests.Manager_approves_with_and_without_comment` now asserts the decision time **equals** the fixed clock, instead of
    "within 5 minutes of the real now". That is stricter.
  - `DemoSeeder`: `NextWeekday` for Priya's sick start and Sam's single unpaid day, and `today` passed to `AddAsync`.
  - `Program.cs` seeds with the registered clock.
  - New `SeedTests.Seed_succeeds_on_every_day_of_the_week` (7 cases).
- Notes: the optional `AddAsync(…, DateOnly? today = null, ct)` parameter was added here rather than in T2, because the seeder calls it
  in this task. `AskForSelfAsync` now passes `ct: ct` by name. The parameter is unused until T2.

### T2: Rules: not in the past (sick grace), at most 10 days, not only a weekend
- Commit: c6a4435
- Changes:
  - `LeaveRequestService`: `MaxDays = 10`, `SickGraceDays = 7`, a `Today()` method (the clock's local date), and `CheckHrRules`.
  - New `LeaveRulesApiTests` (today fixed to Thursday 2026-12-10): the past, the sick grace period (3, 7 and 8 days), no grace for annual
    and unpaid, rule 2 unchanged, 10 against 11 days, weekend-only (Sat, Sun, Sat–Sun) against including a weekday (Fri–Mon, Sun–Mon,
    Fri–Sat), the reason rule, and several rules together.
  - A service test for the `today` parameter and the 7/8-day boundary.
- Notes:
  - The weekend check only applies to 1–2 day requests, because any longer range contains a weekday.
  - A past Saturday gets both the "past" and the "weekend" messages on `firstDay`.
  - **No existing test needed a date change.** With the fixed clock, every existing date is in the future, on a weekday, and short.

### T3: Rule: no overlapping requests unless the earlier one was rejected
- Commit: b84648e
- Changes:
  - `LeaveRequestService.CheckOverlapAsync`: one query (same employee, not rejected, `FirstDay <= last && LastDay >= first`), reporting
    the earliest clash with its state and dates.
  - `LeaveRulesApiTests`:
    - pending and approved existing requests, each checked with four overlapping shapes and both adjacent ranges
    - a rejected request not blocking the same days
    - another person's request not blocking
    - the overlap message reaching the employee page's summary
- Notes: no existing test asked twice for overlapping days, so none needed changing.

### T4: Manager page: ignore other rows while a decision is being sent
- Commit: 3fb6e27
- Changes: `manager.js` `openDecision` returns at once while `sending`. `ManagerPageTests.Page_script_uses_the_expected_api_routes` asserts
  the guard.
- Notes: this fixes LT-004 review finding 1 (spec AC12, Q8).

### Working tree
After T4, `git status` showed an untracked `files/aidlc-guide.html` (dated 2026-11-28 19:52, before this run started). It is not part of
this run, and the AI did not create, change, move or delete it. The engine's clean-tree check needs the human to commit it elsewhere,
move it, or ignore it.
