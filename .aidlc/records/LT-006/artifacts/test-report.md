# LT-006 Public holidays and counting working days: Test report

## Summary
206 automated tests, all passing (0 failed, 0 skipped), with `dotnet test app/LeaveTracker.sln`. That is 165 tests from before this
run plus 41 new cases:
- `HolidayApiTests` (19 cases)
- `WorkingDaysApiTests` (9 cases)
- `DatabaseUpgradeTests` (3)
- `LeaveRequestServiceTests.Working_days_leave_out_weekends_and_holidays` (8 cases)
- 4 page tests in `EmployeePageTests` and `ManagerPageTests`

Existing tests whose assertions encoded the old LT-005 rules (10 calendar days, the "only a weekend" wording, calendar-day counts on
seed data) were updated to the G1-approved rules. Each keeps its boundary or intent, and none were removed or skipped. See
implementation-notes T3 and T5. No new tests were needed in this stage: every AC already had automated evidence.

Every rule is tested through the API with a fixed clock (today = 2026-12-01 in `HolidayApiTests` and `WorkingDaysApiTests`, and
2026-12-10 in `LeaveRulesApiTests`), so every date in the spec's examples is checked exactly. The database upgrade is tested on an
LT-005-shaped database. The built app was also started against a copy of the real local LT-005 `leave.db` and started without
errors. Reading the data back over HTTP was blocked by the guardrails, so it is part of manual check M3.

The only parts that need a browser are how the two new cards look and behave. Each has a short manual check below. **The AI could
not run them**, because the guardrails block browser and HTTP tools.

## Acceptance criteria evidence
| AC | Evidence (test or manual check) | Result |
|---|---|---|
| AC1 | LeaveTracker.Tests.HolidayApiTests.Manager_adds_a_holiday_and_anyone_sees_it; LeaveTracker.Tests.ManagerPageTests.Holiday_card_is_hidden_by_default_and_has_list_and_form; LeaveTracker.Tests.ManagerPageTests.Holiday_script_is_wired_to_the_manager_page_and_the_api; LeaveTracker.Tests.EmployeePageTests.Page_has_upcoming_public_holidays_card; manual M1 | pass (manual: pending human) |
| AC2 | LeaveTracker.Tests.HolidayApiTests.Manager_changes_and_removes_a_holiday; LeaveTracker.Tests.HolidayApiTests.Changing_or_removing_an_unknown_holiday_is_not_found; LeaveTracker.Tests.HolidayApiTests.Saving_a_holiday_under_its_own_date_is_not_a_duplicate; manual M1 | pass (manual: pending human) |
| AC3 | LeaveTracker.Tests.HolidayApiTests.Non_manager_cannot_change_the_list (POST, PUT, DELETE → 403, list unchanged); LeaveTracker.Tests.HolidayApiTests.Changing_the_list_without_saying_who_you_are_is_refused; LeaveTracker.Tests.EmployeePageTests.Page_has_upcoming_public_holidays_card (no holiday form on the employee page) | pass |
| AC4 | LeaveTracker.Tests.HolidayApiTests.Duplicate_date_is_refused_on_add_and_on_change; LeaveTracker.Tests.HolidayApiTests.Duplicate_date_is_enforced_by_the_service_and_by_the_database | pass |
| AC5 | LeaveTracker.Tests.HolidayApiTests.Holiday_needs_a_name (missing, empty, spaces); LeaveTracker.Tests.HolidayApiTests.Holiday_in_the_past_is_refused_and_today_is_allowed; LeaveTracker.Tests.HolidayApiTests.Missing_or_bad_date_is_refused; LeaveTracker.Tests.HolidayApiTests.Name_longer_than_500_characters_is_refused (Q7); LeaveTracker.Tests.HolidayApiTests.Past_holiday_can_be_renamed_and_removed_but_not_moved_into_the_past (Q2) | pass |
| AC6 | LeaveTracker.Tests.HolidayApiTests.Upcoming_shows_today_and_later_soonest_first (12-09 hidden, 12-10 shown, in date order; all four in the full list); LeaveTracker.Tests.HolidayApiTests.Upcoming_is_empty_when_there_are_no_holidays; LeaveTracker.Tests.EmployeePageTests.Page_has_upcoming_public_holidays_card (empty-state text); manual M2 | pass (manual: pending human) |
| AC7 | LeaveTracker.Tests.WorkingDaysApiTests.Days_leave_out_weekends_and_holidays_everywhere (24–28 Dec = 2 in the POST reply, "my requests" and the manager's pending list; 14–18 Dec = 5); LeaveTracker.Tests.LeaveRequestServiceTests.Working_days_leave_out_weekends_and_holidays (8 cases, including a holiday on a weekend, year end, leap day); manual M2 | pass (manual: pending human) |
| AC8 | LeaveTracker.Tests.WorkingDaysApiTests.Request_only_on_holidays_and_weekends_is_refused (25 Dec; 25–27 Dec); LeaveTracker.Tests.LeaveRulesApiTests.Weekend_only_request_is_refused (Sat, Sun, Sat–Sun, new wording); LeaveTracker.Tests.LeaveRulesApiTests.Request_including_a_weekday_is_allowed | pass |
| AC9 | LeaveTracker.Tests.WorkingDaysApiTests.Limit_is_10_working_days (7–18 Dec = 10 accepted); LeaveTracker.Tests.WorkingDaysApiTests.Eleven_working_days_example_from_the_spec_is_refused (7–21 Dec); LeaveTracker.Tests.WorkingDaysApiTests.Holiday_inside_brings_a_longer_range_within_the_limit (14–28 Dec with 25 Dec = 10 accepted); LeaveTracker.Tests.LeaveRulesApiTests.Request_can_be_at_most_10_working_days | pass |
| AC10 | LeaveTracker.Tests.WorkingDaysApiTests.Existing_requests_keep_their_days_when_holidays_change (3 stays 3 after a holiday is added and removed; still approvable); LeaveTracker.Tests.WorkingDaysApiTests.Request_made_while_a_holiday_existed_keeps_its_days_after_removal (2 stays 2); LeaveTracker.Tests.DatabaseUpgradeTests.Old_database_gets_holiday_table_and_recounted_working_days (Q1 one-time recount: 5 and 2); LeaveTracker.Tests.DatabaseUpgradeTests.Running_the_upgrade_twice_changes_nothing; manual M3 | pass (manual: pending human) |
| AC11 | LeaveTracker.Tests.LeaveRulesApiTests.Leave_cannot_start_in_the_past; LeaveTracker.Tests.LeaveRulesApiTests.Sick_leave_can_be_entered_up_to_7_days_late; LeaveTracker.Tests.LeaveRulesApiTests.Last_day_before_first_day_is_still_refused; LeaveTracker.Tests.LeaveRulesApiTests.Reason_is_optional_and_at_most_500_characters; LeaveTracker.Tests.LeaveRulesApiTests.Overlapping_requests_are_refused; LeaveTracker.Tests.WorkingDaysApiTests.Sharing_only_a_holiday_still_overlaps; LeaveTracker.Tests.LeaveRulesApiTests.Several_broken_rules_are_reported_together | pass |
| AC12 | LeaveTracker.Tests.SeedTests.Seed_succeeds_on_every_day_of_the_week (Mon–Sun, stored working days 1–10); LeaveTracker.Tests.SeedTests.Seeding_twice_does_not_duplicate; LeaveTracker.Tests.SeedTests.Restarting_the_app_does_not_duplicate; LeaveTracker.Tests.DatabaseUpgradeTests.Fresh_database_is_unaffected | pass |

### Manual checks (about 3 minutes)
Start the app with `dotnet run --project app/src/LeaveTracker.Api` and open the URL it prints. These use the real date, so pick dates
after today.
- **M1 (AC1, AC2, AC4, AC5):** Open the manager page and pick Maya Manager. A "Public holidays" card shows "There are no public
  holidays yet."
  1. Add 25 Dec (this year or next), "Christmas Day". "Added Fri 25 Dec … – Christmas Day." appears, and the row shows in the table.
  2. Add the same date again. "Error: … is already a public holiday (Christmas Day)." appears under Date.
  3. Add with an empty name. "Error: A public holiday needs a name." appears under Name.
  4. Press Change on the row, rename it to "Christmas", and press "Save change". The row updates. Use only the keyboard (Tab, Enter)
     for this step.
  5. Pick Alex Turner. The page shows the "not a manager" message, and the holiday card is gone.
- **M2 (AC6, AC7):** Open the employee page (no one picked needed). "Upcoming public holidays" lists "Fri 25 Dec … – Christmas", and
  past holidays don't appear. Pick Priya Shah and ask for 24 → 28 Dec, Annual. The confirmation says "2 days", and "My requests"
  shows 2 under Days. Ask for 25 → 27 Dec. "Error: A request that falls only on weekends or public holidays isn't allowed. …" appears
  under First day.
- **M3 (AC10, upgrade of a real database):** With an existing `leave.db` made before LT-006, start the app. It starts normally,
  existing requests show working days in "My requests" (a Monday-to-Friday request shows 5), and the manager page shows the empty
  holiday card. Back up `leave.db` first if its contents matter.

## Test results
```
Passed!  - Failed:     0, Passed:   206, Skipped:     0, Total:   206, Duration: 6 s - LeaveTracker.Tests.dll (net8.0)
```
