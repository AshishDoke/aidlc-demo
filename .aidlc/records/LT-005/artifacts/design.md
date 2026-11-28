# LT-005 Leave rules from HR: Design

## Context
- **Asking for leave** goes through one place: `LeaveRequestService.AddAsync` (called by `AskForSelfAsync`, which `POST /api/leave-requests`
  uses, and by `DemoSeeder`).
  - It already collects every broken rule into `RuleErrors` and throws one `RuleViolationException`. The endpoint turns that into a
    400 `ValidationProblem` with `errors` per field plus `detail`.
  - Existing checks: employee exists, first and last day present, **last day not before first day (rule 2)**, type valid, and **reason
    at most 500 (rule 6)**. Rules 2 and 6 therefore need no change.
- **Clock:** `LeaveRequestService(LeaveDbContext db, TimeProvider? clock = null)` already takes a clock (used for decision times).
  `Program.cs` registers `TimeProvider.System`. The test host (`TestAppFactory`) uses the real clock.
- **Demo data:** `DemoSeeder.SeedAsync(db, DateTime? nowUtc = null, ct)` creates requests relative to "today". Alex +14..+18, Priya sick
  −7..−6, Sam unpaid on day +30 alone, Sam annual +45..+49. Some of these can fall only on a weekend on some days. `Program.cs` calls it
  with the real time.
- **Employee page (LT-003):** `employee.js` shows `errors.firstDay` / `errors.lastDay` beside those fields, joins several messages for one
  field, and puts errors for fields it doesn't have in the summary above the Send button. **No UI change is needed** for AC10.
- **Tests:** 132 tests. Many API tests use fixed dates from 2026-12-01 to 2027-03-02, which will be "in the past" once the real date
  passes them. The service tests use `Day = 2026-12-01` with `new LeaveRequestService(db)`. `DecisionApiTests` checks the decision time
  against the real `DateTime.UtcNow`.
- **Manager page (LT-004):** `manager.js` `openDecision` closes any open panel, including one that is still sending (LT-004 known issue 1).

## Approach
1. **The rules live in `LeaveRequestService.AddAsync`** (project.md: business rules in Services). After the existing checks, while still
   collecting into the same `RuleErrors` (so every broken rule is reported at once, spec Q5):
   - **Today:** `today` = the local calendar date of the clock, `DateOnly.FromDateTime(_clock.GetLocalNow().DateTime)` (spec Q1).
     `AddAsync` gets an optional `DateOnly? today = null` parameter, the same pattern as `RecordDecisionAsync`'s `decidedAtUtc`, so the
     seeder can check against the day it seeds for.
   - **Rule 1, past (field `firstDay`):** when `first < today`:
     - Sick with `first >= today.AddDays(-7)`: allowed.
     - Sick earlier than that: "Sick leave can be entered at most 7 days after the fact. The first day (2026-12-02) is 8 days ago."
     - Anything else: "Leave can't start in the past. The first day (2026-12-09) is before today (2026-12-10)."
   - **Rule 3, length (field `lastDay`)**, only when the dates are in order: `DaysCovered(first, last) > 10` → "A request can be at most 10
     days long. This one is 11 days (2026-12-14 to 2026-12-24)." This uses the existing `DaysCovered` (calendar days, spec Q3), with the
     limit as a `const int MaxDays = 10`.
   - **Rule 5, weekend only (field `firstDay`)**, only when the dates are in order: `DaysCovered <= 2` and every day is Saturday or Sunday
     (a longer range always contains a weekday).
     - One day: "A request that falls only on a weekend isn't allowed. 2026-12-19 is a Saturday."
     - Two days: "… 2026-12-19 to 2026-12-20 is a Saturday and Sunday."
   - **Rule 4, overlap (field `dates`)**, only when the dates are in order and the employee exists:
     - The check is one query: the same `EmployeeId`, `Status != Rejected`, `FirstDay <= last && LastDay >= first` (both ends included),
       taking the earliest `FirstDay` match.
     - Message: "This request overlaps your pending request for 2026-12-14 to 2026-12-16. Requests can't overlap unless the earlier
       one was rejected."
     - The field is `dates`, which the employee page has no field for, so the message goes in the summary next to the form (spec AC10).
       EF Core 8 SQLite stores `DateOnly` as ISO text, so the comparisons translate correctly (`GetPendingForTeamAsync` already orders by it).
   - The existing messages for rules 2 and 6 are unchanged.
   - Rules are checked on **asking only**. `RecordDecisionAsync` is untouched (spec "Out of scope").
2. **Demo data keeps loading on any day (AC11, spec Q6, Q9):** `DemoSeeder` still goes through `AddAsync`, so the rules are not skipped.
   - It passes `today` explicitly, and moves dates onto valid days with a small private helper `NextWeekday(d)` (Saturday or Sunday →
     the following Monday).
   - **Sam's single unpaid day:** `NextWeekday(today + 30)`.
   - **Priya's two sick days:** start at `NextWeekday(today − 7)`, which is at most 5 days ago, so still inside the 7-day grace period.
     They end the day after.
   - **Alex's and Sam's 5-day ranges** always contain a weekday, so they are unchanged.
   - No seeded requests for the same person overlap. Sam's unpaid day is rejected anyway.
   - `Program.cs` seeds with the registered clock's time, `DemoSeeder.SeedAsync(db, clock.GetUtcNow().UtcDateTime)`, so tests that fix the
     clock also fix the seed dates.
3. **Deterministic tests:**
   - **A new `TestClock : TimeProvider`** (tests project) has a settable `UtcNow` and `LocalTimeZone = UTC`, so "today" never depends on
     the test machine's time zone.
   - **`TestAppFactory`** replaces the registered `TimeProvider` with `Clock = new TestClock(2026-11-02 12:00 UTC)`, a Monday. With that
     "today", every existing test date (2026-12-01 to 2027-03-02) stays in the future forever. The seeded Alex request moves to
     2026-11-16..20, so it doesn't overlap Alex's test requests on 2026-12-14. Sam's seeded unpaid day (2026-12-02) is rejected, so it
     doesn't block `MyAndTeamRequestsApiTests`' Sam request on 2026-12-02..04.
   - **Service tests** pass a `TestClock` to the `LeaveRequestService` instances that add requests.
   - **`DecisionApiTests.Manager_approves_with_and_without_comment`:** the check "decision time within 5 minutes of real now" becomes
     "decision time equals the factory clock's now". That is stricter, not weaker, and needed because the host clock is now fixed.
   - Any existing test that asks twice for the same person on overlapping dates gets distinct dates. This is identified when the tests run
     in IMPLEMENT, and listed in the implementation notes.
4. **Carried-over manager page fix (AC12, spec Q8):** `openDecision` in `manager.js` returns straight away when `sending` is true, so the
   in-flight panel is kept and its result (removed row, count, confirmation) is shown. `ManagerPageTests` asserts the guard.
5. **No UI change for the rules** (spec Q7). The employee page already shows the system's messages beside the first-day and last-day
   fields, and the overlap message in the summary. The page does not repeat the rules.

**Alternatives considered**
- *A separate `LeaveRules` class with one method per rule:* rejected for now. With four short checks, keeping them next to the existing
  checks in `AddAsync` keeps every rule in one readable place, and they share the collected `RuleErrors`. It can be split out if the rules grow.
- *Counting the 10 days as working days:* rejected by spec Q3 (calendar days, matching "days covered" on every screen). If HR changes its
  mind, only the length check changes.
- *Letting the seeder skip the rules (raw inserts):* rejected by spec Q9. The demo data should look like real, valid requests.
- *Using UTC for "today":* rejected by spec Q1. People in the office think in local dates. Tests are made deterministic through the clock
  instead.
- *Moving all test dates to "today + n" computed at run time:* rejected. A fixed test clock keeps today's readable literal dates and
  makes every boundary (exactly 7 days, exactly 10 days, Saturday) exact.

## Affected files
| Path | Change |
|---|---|
| app/src/LeaveTracker.Api/Services/LeaveRequestService.cs | modify (rules 1, 3, 4, 5; optional `today`) |
| app/src/LeaveTracker.Api/Data/DemoSeeder.cs | modify (pass `today`, weekday-safe dates) |
| app/src/LeaveTracker.Api/Program.cs | modify (seed with the registered clock) |
| app/src/LeaveTracker.Api/wwwroot/js/manager.js | modify (AC12 guard) |
| app/tests/LeaveTracker.Tests/TestClock.cs | create |
| app/tests/LeaveTracker.Tests/TestAppFactory.cs | modify (fixed clock) |
| app/tests/LeaveTracker.Tests/LeaveRulesApiTests.cs | create (AC1–AC10 through the API) |
| app/tests/LeaveTracker.Tests/LeaveRequestServiceTests.cs | modify (clock; rule boundary unit tests) |
| app/tests/LeaveTracker.Tests/SeedTests.cs | modify (seed on every day of a week) |
| app/tests/LeaveTracker.Tests/DecisionApiTests.cs | modify (decision time vs the fixed clock) |
| app/tests/LeaveTracker.Tests/ManagerPageTests.cs | modify (AC12 assertion) |
| app/tests/LeaveTracker.Tests/*.cs (others) | modify only if a date collides with the new rules (listed in the notes) |

## Data
- **Schema:** no change. **Entities:** no change.
- **Seed data:** the same people and requests, but two dates may shift so they never fall only on a weekend (Sam's unpaid day, Priya's
  sick days). Seeding is still idempotent. An existing `leave.db` is not touched, because the seed runs only when there are no employees.

## API
No new routes or shapes. `POST /api/leave-requests` can now refuse with more messages:

| Method | Route | Request | Response | Codes |
|---|---|---|---|---|
| POST | /api/leave-requests | `X-Employee-Id` + `{firstDay, lastDay, type, reason}` | 201 `LeaveRequestResponse`; or 400 `ValidationProblem` with `errors.firstDay` (past, sick grace, weekend only), `errors.lastDay` (before first day, over 10 days), `errors.dates` (overlap), `errors.reason` (over 500), and `detail` = the first message | 201, 400, 403 |

## Risks
| Risk | Mitigation |
|---|---|
| Existing tests start failing as the real date moves past their fixed dates | The test host uses a fixed `TestClock` (2026-11-02). The service tests pass one too. |
| The demo seed crashes on some weekdays because of the new rules | `NextWeekday` adjustments. `SeedTests` seeds once for each of 7 consecutive days and checks that it succeeds and the requests are valid. |
| "Today" differs between UTC and local near midnight | Production uses the local date (spec Q1). `TestClock.LocalTimeZone = UTC` makes tests machine-independent. The seeder passes its own `today`, so seed and rules agree. |
| Overlap query on `DateOnly` mistranslated by SQLite | Both bounds are tested through the real SQLite in-memory provider (one shared day, adjacent days, rejected ignored). |
| Two requests sent at the same moment could both pass the overlap check (race) | Accepted for the demo: one user per browser, and SQLite serialises writes. Noted. A database constraint can't express a date-range overlap simply. |
| Old data in an existing `leave.db` already breaks a rule (for example an old request in the past) | Rules apply only when asking (spec "Out of scope"). Old rows are shown and decided as before. |
| Changing the `DecisionApiTests` assertion looks like weakening a test | It compares to the exact fixed time instead of a 5-minute window, which is stricter. Noted in the implementation notes. |
| AC12 guard makes clicks on other rows do nothing while sending | Sending takes well under a second, and the button the manager pressed shows "Sending…". Accepted (spec AC12). |
| New dependency | None. `TimeProvider` is part of .NET 8. |

## Test strategy
| AC | Test type | Test |
|---|---|---|
| AC1 | API + unit | `LeaveRulesApiTests.Leave_cannot_start_in_the_past` (today 2026-12-10: 12-09 refused on `firstDay`, 12-10 accepted); `LeaveRequestServiceTests` boundary |
| AC2 | API | `LeaveRulesApiTests.Sick_leave_can_be_entered_up_to_7_days_late` (theory: 3 and 7 days ago accepted; 8 refused with the sick message; annual 1 day ago refused) |
| AC3 | API (existing) | `AskForLeaveApiTests.Last_day_before_first_day_is_refused` (unchanged message and field) |
| AC4 | API | `LeaveRulesApiTests.Request_can_be_at_most_10_days` (10 accepted; 11 refused on `lastDay`, saying "11 days") |
| AC5 | API | `LeaveRulesApiTests.Overlapping_requests_are_refused` (pending and approved existing; one shared day refused on `dates`, naming the dates and state; the next day accepted) |
| AC6 | API | `LeaveRulesApiTests.Rejected_request_does_not_block_the_same_days` |
| AC7 | API | `LeaveRulesApiTests.Overlap_only_counts_for_the_same_person` |
| AC8 | API | `LeaveRulesApiTests.Weekend_only_request_is_refused` (Sat; Sat–Sun refused on `firstDay`; Fri–Mon accepted) |
| AC9 | API (existing) | `AskForLeaveApiTests` reason over 500 refused (unchanged), plus an empty reason accepted |
| AC10 | API + manual | `LeaveRulesApiTests.Several_broken_rules_are_reported_together` (12 days starting in the past → both `firstDay` and `lastDay` messages; nothing kept). Field-to-slot mapping is already covered by `EmployeePageTests.Page_script_uses_the_expected_api_routes`. Manual: on the employee page, send a past request and an overlapping one, and the messages appear beside First day and in the summary. |
| AC11 | Unit | `SeedTests.Seed_succeeds_on_every_day_of_the_week` (7 consecutive "now" values; every seeded request follows the rules on its seed day; none falls only on a weekend); existing idempotency test unchanged |
| AC12 | Integration + manual | `ManagerPageTests.Page_script_uses_the_expected_api_routes` asserts the `if (sending)` guard in `openDecision`. Manual: double-click Confirm, then quickly click another row's Approve. The first row still disappears with its confirmation. |
| Regression | All | All 132 existing tests pass with the fixed clock (with the noted date and assertion adjustments) |
