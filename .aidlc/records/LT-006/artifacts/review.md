# LT-006 Public holidays and counting working days: AI review

## Summary
- **Holiday list:** a shared list of public holidays (date and name, unique date). Any manager can add, change or remove a holiday on
  the manager page, and everyone else is refused. The rules are: name required, at most 500 characters; date not in the past on add
  or move; no duplicate date (service check plus a unique index as backstop).
- **Employee page:** an "Upcoming public holidays" card (today onwards, soonest first), shown before anyone is picked.
- **Working days:** a request's days are now working days (no weekends, no holidays), counted once when the request is made and
  stored, so later holiday changes never alter it. The 10-day limit uses working days. A request with no working days is refused.
  The overlap rule and the sick-leave grace period still use calendar days.
- **Database upgrade:** an idempotent start-up upgrade adds the new table and column to LT-001..LT-005 databases, and recounts their
  requests once in working days (spec Q1).
- **Commits and tests:** 5 task commits (T1–T5), and 206 tests pass (41 new).

## Acceptance criteria verification
| AC | Met? | Evidence |
|---|---|---|
| AC1 | yes (UI: manual M1) | `HolidayApiTests.Manager_adds_a_holiday_and_anyone_sees_it`; `ManagerPageTests.Holiday_card_is_hidden_by_default_and_has_list_and_form`; `EmployeePageTests.Page_has_upcoming_public_holidays_card` |
| AC2 | yes (UI: manual M1) | `HolidayApiTests.Manager_changes_and_removes_a_holiday`; `PublicHolidayService.UpdateAsync/RemoveAsync`; `js/holidays.js` startChange/remove |
| AC3 | yes | `HolidayApiTests.Non_manager_cannot_change_the_list` (403 on POST/PUT/DELETE, list unchanged); the employee page has no holiday form (page test) |
| AC4 | yes | `HolidayApiTests.Duplicate_date_is_refused_on_add_and_on_change`; unique index `IX_PublicHolidays_Date` |
| AC5 | yes | `HolidayApiTests.Holiday_needs_a_name`, `Holiday_in_the_past_is_refused_and_today_is_allowed`, `Missing_or_bad_date_is_refused`, `Past_holiday_can_be_renamed_and_removed_but_not_moved_into_the_past` |
| AC6 | yes (UI: manual M2) | `HolidayApiTests.Upcoming_shows_today_and_later_soonest_first`, `Upcoming_is_empty_when_there_are_no_holidays`; `index.html` empty-state text |
| AC7 | yes (UI: manual M2) | `WorkingDaysApiTests.Days_leave_out_weekends_and_holidays_everywhere` (POST reply, my list, manager list); `LeaveRequestServiceTests.Working_days_leave_out_weekends_and_holidays` |
| AC8 | yes | `WorkingDaysApiTests.Request_only_on_holidays_and_weekends_is_refused`; `LeaveRulesApiTests.Weekend_only_request_is_refused` |
| AC9 | yes | `WorkingDaysApiTests.Limit_is_10_working_days`, `Eleven_working_days_example_from_the_spec_is_refused`, `Holiday_inside_brings_a_longer_range_within_the_limit`; `LeaveRulesApiTests.Request_can_be_at_most_10_working_days` |
| AC10 | yes | `WorkingDaysApiTests.Existing_requests_keep_their_days_when_holidays_change`, `Request_made_while_a_holiday_existed_keeps_its_days_after_removal`; `DatabaseUpgradeTests.*` (Q1 recount) |
| AC11 | yes | the LT-005 `LeaveRulesApiTests` stay green (past, sick 7/8 days, reversed dates, reason 500, overlap, several messages); `WorkingDaysApiTests.Sharing_only_a_holiday_still_overlaps` |
| AC12 | yes | `SeedTests.Seed_succeeds_on_every_day_of_the_week` (stored working days 1–10), `Seeding_twice_does_not_duplicate`, `Restarting_the_app_does_not_duplicate`; `DatabaseUpgradeTests.Fresh_database_is_unaffected` |

## Code quality
- **Conventions:** this follows project.md. Rules live in `Services/` (`PublicHolidayService`, `LeaveRequestService`), and endpoints
  are one static class (`HolidayEndpoints`) with records for DTOs. Errors follow the API conventions: 400 `ValidationProblem` with
  field names, 403, 404. The code is `async` throughout, with no new packages and no static mutable state.
- **The upgrade is small, idempotent and well tested** (old schema, second run, fresh database). It is hand-written SQL, so it must be
  kept in step with the EF model if the `PublicHolidays` shape changes later. The test that runs EF reads and writes on an upgraded
  database would catch drift.
- **Updated existing tests** encode the G1-approved new rules. Each keeps its boundary or intent, and none were removed, skipped or
  weakened (the guardrail scan reports no test-integrity violations).
- **Known issue 1 (defect, low severity): a last day of 9999-12-31 gives a server error.** `LeaveRequestService.CountWorkingDays` steps
  with `day.AddDays(1)`, which throws after `DateOnly.MaxValue`. Asking for leave ending 9999-12-31 therefore returns 500 instead of a
  normal result. LT-005 did not have this problem, because it computed the length arithmetically. Only that one absurd date is
  affected, and no data is damaged. Fix: loop over `DayNumber` (`for (var n = first.DayNumber; n <= last.DayNumber; n++)`), plus a
  test. I found this in REVIEW but could not apply it: in this stage the engine allows writing only `review.md`, which contradicts
  the REVIEW skill's "you may fix real defects".
- **Known issue 2 (minor):** requests made before LT-005 that fall only on a weekend (possible only in very old or hand-made data)
  are recounted to 0 working days, show "0", and are re-checked on every start. That is harmless but wasted work.
- **Known issue 3 (wording):** the date-change refusal says "A public holiday can't be moved in the past". "Moved into the past" would
  read better. The spec (Q14) only gave the wording for adding.
- **Minor duplication:** "is a manager" is checked both in `HolidayEndpoints` (so 403 comes before 404 and before validation) and in
  `PublicHolidayService` (so the rule holds for any caller). That is intentional, but it costs one extra query.
- **API meaning change:** the JSON field `daysCovered` keeps its name (design decision) but now means working days. This matters only
  to other API clients, and there are none in this repo.
- **Performance:** working days are counted day by day. For any realistic request that is trivial, and even an extreme range (years)
  stays well under a second. The holiday query is limited to the request's date range.

## Security
- **Authorization:** list changes are refused for non-managers at the endpoint and in the service. Reads are open, as the spec
  intends. Identity is still the trusted `X-Employee-Id` header with no login, which is the documented demo limitation from
  project.md, so anyone can act as a manager. The rule is enforced server-side for when real login arrives.
- **Input validation:** dates are parsed strictly (`yyyy-MM-dd`), and names are trimmed with a length limit. Field errors are
  plain words and contain no internal details. Duplicate dates are caught both before saving and by the unique index.
- **Injection:** EF queries are parameterised. The upgrade's raw SQL is constant text with no user input. On the pages, holiday
  names are set with `textContent` and `setAttribute`, never `innerHTML` (page tests check holidays.js too). No external URLs.
- **Secrets and personal data:** none added. No logging of personal data.

## Guardrail report
- Files changed: 27 · Lines changed: 1538 · Violations: 0 (`python tools/aidlc/aidlc.py check LT-006`)

## Recommendation
**APPROVE**, with known issues listed. Every AC is met with automated evidence, the suite is green (206 of 206), and the database upgrade
is covered by tests and was started against a copy of a real LT-005 `leave.db`. The one real defect (known issue 1: a last day of
9999-12-31 gives a server error) is low severity, and the fix is one line and known. **If you want it fixed before merging, reject G3
with "fix known issue 1" (and optionally 3), and it will be done in rework.** The three manual UI checks (M1–M3 in the test report)
still need a human, because the guardrails block browsers and HTTP tools.
