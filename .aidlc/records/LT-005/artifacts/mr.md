# LT-005: Leave rules from HR

## Summary
HR's leave rules are now checked by the system every time someone asks for leave:
- no leave in the past, except sick leave up to 7 days late
- at most 10 days per request
- no overlapping requests unless the earlier one was rejected
- no weekend-only requests
- the existing rules (last day not before first day, reason at most 500 characters) still apply

Every broken rule is reported at once, in plain words, on the employee screen next to the form. No API shape or screen changes were
needed. The demo data still loads on any day of the week, the tests now use a fixed clock so they never depend on the real date, and the
LT-004 manager page known issue is fixed.

## Changes
- **Database:** no schema change. Demo data: Priya's sick days and Sam's single unpaid day now move to the next weekday when they would
  fall on a weekend, and all seeded requests go through the rules.
- **API:** no new routes or shapes. `POST /api/leave-requests` can now refuse with more 400 messages:
  - `errors.firstDay`: in the past, sick leave more than 7 days late, only a weekend
  - `errors.lastDay`: more than 10 days
  - `errors.dates`: overlaps your pending or approved request for …
- **Services:** `LeaveRequestService` gained `MaxDays = 10`, `SickGraceDays = 7`, `Today()` (the clock's local date), and the private
  `CheckHrRules` and `CheckOverlapAsync`. `AddAsync` has an optional `today`, which the seeder uses. `Program.cs` seeds using the
  registered clock.
- **UI:** `manager.js` ignores Approve or Reject on other rows while a decision is being sent (LT-004 review finding 1). The employee
  page is unchanged: it already shows field messages beside First day / Last day and the overlap message in the summary.
- **Tests:**
  - **New:** `LeaveRulesApiTests` (22 cases), `SeedTests.Seed_succeeds_on_every_day_of_the_week` (7 cases), a service boundary test,
    and an AC12 assertion in `ManagerPageTests`.
  - **Test clock:** a new `TestClock`, used by `TestAppFactory` and the service tests, fixes the host clock at 2026-11-02.
  - **Changed check:** one `DecisionApiTests` check compares the decision time with the fixed clock, which is stricter than the old
    5-minute window.
  - **Total:** 162 tests.

## Acceptance criteria
- [x] AC1: leave can't start in the past; today is fine (`LeaveRulesApiTests.Leave_cannot_start_in_the_past`)
- [x] AC2: sick leave up to 7 days late (3 and 7 accepted, 8 refused); other types have no grace period (`Sick_leave_can_be_entered_up_to_7_days_late`, `Other_leave_types_have_no_grace_period`, `LeaveRequestServiceTests.Rules_use_the_given_today_for_the_sick_grace_period`)
- [x] AC3: last day before first day, unchanged (`Last_day_before_first_day_is_still_refused`)
- [x] AC4: exactly 10 days allowed, 11 refused (`Request_can_be_at_most_10_days`)
- [x] AC5: sharing even one day with a pending or approved request is refused (`Overlapping_requests_are_refused`)
- [x] AC6: a rejected request doesn't block the same days (`Rejected_request_does_not_block_the_same_days`)
- [x] AC7: overlaps only count for the same person (`Overlap_only_counts_for_the_same_person`)
- [x] AC8: weekend-only requests refused; ranges with a weekday allowed (`Weekend_only_request_is_refused`, `Request_including_a_weekday_is_allowed`)
- [x] AC9: reason optional, at most 500 characters (`Reason_is_optional_and_at_most_500_characters`)
- [x] AC10: all broken rules reported together, beside the right field or in the summary (`Several_broken_rules_are_reported_together`, `Past_weekend_request_gets_both_messages`, `Overlap_message_goes_to_the_form_summary_on_the_employee_page`, manual M1)
- [x] AC11: demo data loads on every day of the week, without duplicates (`SeedTests.Seed_succeeds_on_every_day_of_the_week`, `Seeding_twice_does_not_duplicate`)
- [x] AC12: manager page keeps a sending decision's result (`ManagerPageTests.Page_script_uses_the_expected_api_routes`, manual M2)

**The two short browser checks (M1, M2 in `test-report.md`) were not run by the AI**, because the guardrails block browser and HTTP
tools. G3 was approved; whether the checks were run isn't recorded. All rule behaviour is covered by automated tests through the real API and SQLite.

**Open points and follow-ups:**
1. **HR to confirm (spec Q3):** "10 days" is implemented as calendar days (the "days covered" every screen shows), so Monday to the
   following Friday is refused. If HR means working days, it is a one-line change.
2. **Race condition (accepted):** two requests sent at the same instant for overlapping days could both pass. A production version would
   need a serialisable check.
3. **Minor:** rule messages show ISO dates ("2026-12-09") while the requests table shows "9 Dec 2026".
4. **Still open from earlier runs:** a plain message for an empty or malformed POST body (LT-002), the greyed-out form contrast (LT-003),
   and the duplicated small helpers in `employee.js` / `manager.js` (LT-004). The demo identity is not a login.
5. **Closed:** LT-004 review finding 1 (the manager page result lost while sending) is fixed here (AC12).

## Testing
- Automated: `dotnet test app/LeaveTracker.sln` → `Passed! - Failed: 0, Passed: 162, Skipped: 0, Total: 162`. It was re-run
  independently by the engine in TEST (output in `test-output.log`).
- Manual (about 2 minutes; the steps are in `.aidlc/records/LT-005/artifacts/test-report.md`):
  1. Run `dotnet run --project app/src/LeaveTracker.Api` and open the printed URL.
  2. **M1:** as Alex, send yesterday, then next Saturday, then 12 days, then the same valid range twice. Each message appears beside
     First day or Last day, or in the summary for the overlap.
  3. **M2:** as Maya, confirm an approval and immediately click Approve on another row. The first row disappears with its confirmation.

## AI disclosure
| Stage | Performed by |
|---|---|
| INTAKE | engine |
| ANALYZE | ai:claude-code (claude-opus-5-5) |
| DESIGN | ai:claude-code (claude-opus-5-5) |
| PLAN | ai:claude-code (claude-opus-5-5) |
| IMPLEMENT | ai:claude-code (claude-opus-5-5) |
| TEST | ai:claude-code (claude-opus-5-5) |
| REVIEW | ai:claude-code (claude-opus-5-5) |
| MR | ai:claude-code (claude-opus-5-5) |

| Gate | Approved by | When |
|---|---|---|
| G1 (Specification) | Ashish Doke | 2026-11-28T15:06:36Z |
| G2 (Design) | Ashish Doke | 2026-11-28T15:10:47Z |
| G3 (Raise MR) | Ashish Doke | 2026-11-28T15:33:56Z (bound to HEAD 3fb6e27) |

Generated with AIDLC. All gates approved by humans. AI did not merge.
Full trace: `.aidlc/records/LT-005/`

🤖 Generated with [Claude Code](https://claude.com/claude-code)
