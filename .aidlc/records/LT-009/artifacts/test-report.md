# LT-009 Say "company public holiday" instead of "public holiday": Test report

## Summary
213 tests, all passing, none skipped. Two are new (AC2, and AC5 for all served pages and scripts). Existing tests kept every check and now expect the new wording.

The tests were built into a temporary folder outside the repository, because a running copy of the app had locked the normal build folder.

## Acceptance criteria evidence
| AC | Evidence (test or manual check) | Result |
|---|---|---|
| AC1 | EmployeePageTests.Page_has_upcoming_public_holidays_card | pass |
| AC2 | ManagerPageTests.Holiday_card_says_company_public_holiday (page text, and the form title the script puts back) | pass |
| AC3 (no name) | HolidayApiTests.Holiday_needs_a_name | pass |
| AC3 (date already used) | HolidayApiTests.Duplicate_date_is_refused_on_add_and_on_change, Duplicate_date_is_enforced_by_the_service_and_by_the_database | pass |
| AC3 (date in the past) | HolidayApiTests.Holiday_in_the_past_is_refused_and_today_is_allowed, Past_holiday_can_be_renamed_and_removed_but_not_moved_into_the_past | pass |
| AC3 (not a manager) | HolidayApiTests.Non_manager_cannot_change_the_list | pass |
| AC3 (not found) | HolidayApiTests.Changing_or_removing_an_unknown_holiday_is_not_found | pass |
| AC4 | WorkingDaysApiTests.Request_only_on_holidays_and_weekends_is_refused, LeaveRulesApiTests.Weekend_only_request_is_refused, LeaveRulesApiTests.Past_weekend_request_gets_both_messages | pass |
| AC5 | EmployeePageTests.No_page_or_script_says_public_holiday_without_company (both "could not be loaded" messages, and all served pages and scripts); server messages by the AC3 and AC4 tests and a text search of the server code | pass |

## Manual check (under a minute, not done by the AI)
Restart the app so it uses the new code. Open the employee page and check the heading "Upcoming company public holidays". On the manager page, pick a manager, choose Change on a holiday, then Cancel: the form title goes back to "Add a company public holiday".

## Test results
The suite was run as two groups that together cover every test:
```
Passed!  - Failed:     0, Passed:    92, Skipped:     0, Total:    92 - LeaveTracker.Tests.dll (net8.0)
Passed!  - Failed:     0, Passed:   121, Skipped:     0, Total:   121 - LeaveTracker.Tests.dll (net8.0)
```
The engine's own full run is in test-output.log.
