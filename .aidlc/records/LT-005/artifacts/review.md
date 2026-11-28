# LT-005 Leave rules from HR: AI review

## Summary
- HR's four new rules are checked on every new leave request in `LeaveRequestService.AddAsync`, next to the existing checks:
  - **Not in the past**, with sick leave allowed up to 7 days late.
  - **At most 10 calendar days.**
  - **No overlap** with the same person's pending or approved requests (rejected ones never block).
  - **Not only a weekend.**

  The existing rules (last day not before first day, reason at most 500 characters) are unchanged.
- **Every broken rule is reported at once, in plain words with the values involved.** The past, sick and weekend messages go on `firstDay`
  and length on `lastDay`, which the employee page shows beside those fields. Overlap goes on `dates`, which it shows in the summary next to
  the form. No API shape or UI change was needed.
- **The demo data** still goes through the rules, and now uses weekday-safe dates, so it loads on any day of the week (tested Mon–Sun).
- **The tests** run against a fixed clock (host: Monday 2026-11-02; rule tests: Thursday 2026-12-10), so they don't depend on the real
  date and every boundary in HR's examples is exact.
- **Manager page:** the LT-004 known issue is fixed. While a decision is being sent, opening another row is ignored (AC12).

## Acceptance criteria verification
| AC | Met? | Evidence |
|---|---|---|
| AC1 | Yes | `CheckHrRules` past branch. `LeaveRulesApiTests.Leave_cannot_start_in_the_past` (yesterday refused, today accepted) |
| AC2 | Yes | `start < today.AddDays(-SickGraceDays)` for sick only. `Sick_leave_can_be_entered_up_to_7_days_late` (3 and 7 accepted, 8 refused), `Other_leave_types_have_no_grace_period`, `LeaveRequestServiceTests.Rules_use_the_given_today_for_the_sick_grace_period` |
| AC3 | Yes (unchanged) | `Last_day_before_first_day_is_still_refused`, `AskForLeaveApiTests.Last_day_before_first_day_is_refused` |
| AC4 | Yes | `MaxDays = 10` against `DaysCovered`. `Request_can_be_at_most_10_days` (11 refused with "This one is 11 days", 10 accepted) |
| AC5 | Yes | `CheckOverlapAsync` (inclusive bounds, not rejected, same employee). `Overlapping_requests_are_refused` (pending and approved; shared first day, shared last day, inside, around; adjacent ranges accepted) |
| AC6 | Yes | `Status != Rejected`. `Rejected_request_does_not_block_the_same_days` |
| AC7 | Yes | `EmployeeId == input.EmployeeId`. `Overlap_only_counts_for_the_same_person` |
| AC8 | Yes | `days <= 2 && IsWeekend(first) && IsWeekend(last)`. `Weekend_only_request_is_refused` (Sat, Sun, Sat–Sun), `Request_including_a_weekday_is_allowed` (Fri–Mon, Sun–Mon, Fri–Sat) |
| AC9 | Yes (unchanged) | `Reason_is_optional_and_at_most_500_characters` (none, 500 and 501) |
| AC10 | Yes (API automated; on-screen look is manual M1) | All checks feed one `RuleErrors`. `Several_broken_rules_are_reported_together`, `Past_weekend_request_gets_both_messages`, `Overlap_message_goes_to_the_form_summary_on_the_employee_page`, `EmployeePageTests.Page_script_uses_the_expected_api_routes` |
| AC11 | Yes | `DemoSeeder.NextWeekday` plus the explicit `today`. `SeedTests.Seed_succeeds_on_every_day_of_the_week` (each seeded request follows the rules on its seed day, none weekend-only, no overlaps), `Seeding_twice_does_not_duplicate` |
| AC12 | Yes (guard automated; timing is manual M2) | `manager.js` `openDecision` starts with `if (sending) return`. `ManagerPageTests.Page_script_uses_the_expected_api_routes` |

**Not run by the AI:** the two short browser checks in `test-report.md` (M1: messages beside the fields, M2: manager click timing). The
guardrails block browser and HTTP tools. Everything else is covered by automated tests through the real API and SQLite.

## Code quality
1. **The rules sit next to the existing checks** in one place (`AddAsync` → `CheckHrRules` + `CheckOverlapAsync`), with named constants
   (`MaxDays`, `SickGraceDays`). Each check only runs when its inputs make sense: the length, weekend and overlap checks need valid,
   ordered dates, so no follow-on noise. This follows project.md (rules in `Services/`, the API enforces them, the UI only shows them).
2. **The clock is a seam, not a global.** `Today()` reads the injected `TimeProvider`'s **local** date (spec Q1), and the seeder passes its
   own `today`, so seeding and rules always agree. `TestClock` pins `LocalTimeZone = UTC`, so tests don't depend on the machine's time zone.
3. **Changes to existing tests:** all listed in the implementation notes.
   - Service tests now pass the fixed clock (10 constructor calls).
   - `DecisionApiTests.Manager_approves_with_and_without_comment` asserts the decision time **equals** the fixed clock, instead of
     "within 5 minutes of now". That is stricter, and approved at G2.
   - No test was skipped, deleted or loosened, and no existing test date had to change.
4. **Minor:** the rule messages build dates with the `yyyy-MM-dd` format. Where the employee page shows them, they appear as ISO dates
   ("2026-12-09"), while the "My requests" table shows "9 Dec 2026". This is consistent with the existing LT-001/LT-002 messages ("The last
   day (2026-12-14) …"), but it is two date styles on one screen. It could be unified later.
5. **Minor (pre-existing):** the seeder records Priya's sick approval at "now − 8 days", which is before the request's own seeded days.
   It is cosmetic demo data and not changed here.
6. **`AddAsync(…, DateOnly? today = null, ct)`** mirrors `RecordDecisionAsync`'s `decidedAtUtc`. The one in-code caller that passed `ct`
   by position (`AskForSelfAsync`) now passes it by name.

## Security
- **Rules are enforced on the server** in the service, so a hand-made API call can't skip them. The UI does not repeat them (spec Q7).
- **The overlap check is scoped to the caller's own requests** (`EmployeeId`), so its message only ever reveals the caller's own dates and
  state, never someone else's.
- **Race condition (accepted in the design):** two requests sent at the same instant for overlapping days could both pass the check before
  either is saved. That is unlikely with one user per browser, and SQLite serialises writes, but it is not prevented by a database
  constraint. It is noted for a production version (for example a transaction with a serialisable check).
- **No new inputs, routes, packages or secrets.** No personal data is logged. Identity remains the documented demo limitation.

## Guardrail report
- Files changed: 11 · Lines changed: 533 · Violations: 0
- Tests: 162 passed, 0 failed, 0 skipped (re-run by the engine in TEST).

## Recommendation
**APPROVE.** Every AC is met with automated evidence through the real API and SQLite, including each boundary in HR's examples. Demo data
is proven to load on all seven weekdays. The LT-004 known issue is fixed. The guardrail scan is clean, with no new dependencies.
Before approving G3, please:
1. Run the two short manual checks in `test-report.md` (M1 and M2, about 2 minutes).
2. Keep in mind the open HR question **spec Q3** ("10 days" = calendar days, so Monday to the following Friday is refused). If HR says
   working days, it is a one-line change in a follow-up.
