# LT-005 Leave rules from HR: Test report

## Summary
162 automated tests, all passing (0 failed, 0 skipped), with `dotnet test app/LeaveTracker.sln`. That is 132 regression tests from LT-001
to LT-004 plus 30 new cases:
- `LeaveRulesApiTests` (22 cases through the API)
- `SeedTests.Seed_succeeds_on_every_day_of_the_week` (7 cases)
- one `LeaveRequestServiceTests` boundary test

The manager page guard (AC12) is covered by an extra assertion in an existing `ManagerPageTests` test.

All rules are business rules in the service and are tested through the API with a fixed clock: today = Thursday 2026-12-10 in
`LeaveRulesApiTests`, and the host default of 2026-11-02 elsewhere. Every boundary in the requirement's examples is therefore exact.
No new tests were needed in this stage.

The only parts that need a browser are how the messages look on the employee page (AC10) and the manager-page click timing (AC12).
Each has a one-minute manual check below. **The AI could not run them**, because the guardrails block browser and HTTP tools.

## Acceptance criteria evidence
| AC | Evidence (test or manual check) | Result |
|---|---|---|
| AC1 | LeaveTracker.Tests.LeaveRulesApiTests.Leave_cannot_start_in_the_past | pass |
| AC2 | LeaveTracker.Tests.LeaveRulesApiTests.Sick_leave_can_be_entered_up_to_7_days_late (3 cases: 3, 7 and 8 days ago); LeaveTracker.Tests.LeaveRulesApiTests.Other_leave_types_have_no_grace_period (annual, unpaid); LeaveTracker.Tests.LeaveRequestServiceTests.Rules_use_the_given_today_for_the_sick_grace_period | pass |
| AC3 | LeaveTracker.Tests.LeaveRulesApiTests.Last_day_before_first_day_is_still_refused; LeaveTracker.Tests.AskForLeaveApiTests.Last_day_before_first_day_is_refused | pass |
| AC4 | LeaveTracker.Tests.LeaveRulesApiTests.Request_can_be_at_most_10_days | pass |
| AC5 | LeaveTracker.Tests.LeaveRulesApiTests.Overlapping_requests_are_refused (pending and approved; one shared day at either end, inside, around; adjacent ranges accepted) | pass |
| AC6 | LeaveTracker.Tests.LeaveRulesApiTests.Rejected_request_does_not_block_the_same_days | pass |
| AC7 | LeaveTracker.Tests.LeaveRulesApiTests.Overlap_only_counts_for_the_same_person | pass |
| AC8 | LeaveTracker.Tests.LeaveRulesApiTests.Weekend_only_request_is_refused (Sat, Sun, Sat–Sun); LeaveTracker.Tests.LeaveRulesApiTests.Request_including_a_weekday_is_allowed (Fri–Mon, Sun–Mon, Fri–Sat) | pass |
| AC9 | LeaveTracker.Tests.LeaveRulesApiTests.Reason_is_optional_and_at_most_500_characters | pass |
| AC10 | LeaveTracker.Tests.LeaveRulesApiTests.Several_broken_rules_are_reported_together; LeaveTracker.Tests.LeaveRulesApiTests.Past_weekend_request_gets_both_messages; LeaveTracker.Tests.LeaveRulesApiTests.Overlap_message_goes_to_the_form_summary_on_the_employee_page; LeaveTracker.Tests.EmployeePageTests.Page_script_uses_the_expected_api_routes (firstDay / lastDay → error slots); manual M1 | pass (manual: pending human) |
| AC11 | LeaveTracker.Tests.SeedTests.Seed_succeeds_on_every_day_of_the_week (Mon–Sun); LeaveTracker.Tests.SeedTests.Seeding_twice_does_not_duplicate | pass |
| AC12 | LeaveTracker.Tests.ManagerPageTests.Page_script_uses_the_expected_api_routes (the `if (sending) return` guard in `openDecision`); manual M2 | pass (manual: pending human) |

### Manual checks (about 2 minutes)
Start the app with `dotnet run --project app/src/LeaveTracker.Api` and open the URL it prints (for example `http://localhost:5000/`).
For a clean start, stop it, delete `app/src/LeaveTracker.Api/leave.db`, and start again. These use the real date, so choose days relative
to today.
- **M1 (AC10):** On the employee page pick Alex Turner.
  1. Send yesterday → yesterday, Annual. "Error: Leave can't start in the past. …" appears under First day, and nothing is added.
  2. Send next Saturday only. The weekend message appears under First day.
  3. Send a 12-day range. "A request can be at most 10 days long. This one is 12 days …" appears under Last day.
  4. Send a valid weekday range, then the same range again. The second time, "This request overlaps your pending request for …" appears
     in the red box above Send request.
- **M2 (AC12):** Ask for two requests as Alex on different days. On the manager page as Maya, open Approve on the first row, click Confirm
  approval, and straight away click Approve on the second row. The first row disappears with "Approved: …", and the second row's panel
  does not open. (On a fast machine this may be hard to time. The guard is also asserted by the automated test above.)

## Test results
```
Passed!  - Failed:     0, Passed:   162, Skipped:     0, Total:   162, Duration: 5 s - LeaveTracker.Tests.dll (net8.0)
```
