# LT-006: Public holidays and counting working days

## Summary
Managers can now keep a shared list of public holidays: add, change or remove a date with a name, on the manager page. Everyone sees
the upcoming ones on the employee page. A request's "Days" now counts **working days**, leaving out weekends and public holidays. The
number is fixed when the request is made, so later holiday changes never alter existing requests. The 10-day limit now means 10
working days, and a request that falls only on weekends or holidays is refused. Existing databases are upgraded automatically on
start, and their requests are recounted once in working days. 206 tests pass. There are three known low-severity issues, listed
below.

## Changes
- **Database:**
  - New `PublicHolidays` table (`Date` unique, `Name` required, max 500).
  - New `LeaveRequests.WorkingDays` column, stored once when a request is made.
  - New `DatabaseUpgrade.UpgradeAsync`, run at every start after `EnsureCreated`. It is idempotent: it creates the table and index
    if missing, adds the column if missing, and recounts old requests (weekends only, spec Q1).
  - No demo holidays are seeded.
- **API:**
  - New `GET /api/holidays` (all, soonest first) and `GET /api/holidays/upcoming` (today onwards). Both are open to anyone.
  - New `POST /api/holidays`, `PUT /api/holidays/{id}` and `DELETE /api/holidays/{id}`. These need a manager's `X-Employee-Id`.
    Responses: 201, 200 or 204 on success; 400 who-are-you or field errors on `date` and `name`; 403 not a manager; 404 unknown.
  - `POST /api/leave-requests` has new refusal wording:
    - `lastDay`: "at most 10 working days … has N working days"
    - `firstDay`: "only on weekends or public holidays … isn't allowed"
  - **Meaning change:** the existing `daysCovered` field keeps its name but now carries the stored working days.
- **Services:**
  - New `PublicHolidayService` (the list rules, manager-only).
  - `LeaveRequestService.CountWorkingDays` is new. `AddAsync` loads the holidays in the request's range, applies the changed rules 3
    and 5, and stores `WorkingDays`.
  - The overlap rule and the sick-leave grace period are unchanged (calendar days).
- **UI:**
  - **Employee page:** an "Upcoming public holidays" card, shown without picking anyone, with an empty-state text.
  - **Manager page:** a "Public holidays" card, for managers only. It has a table with Change and Remove, and one labelled Date and
    Name form for adding and changing, with field errors and status and alert regions.
  - **Shared code:** new `js/holidays.js`, and `format.js#formatDayWithWeekday` ("Fri 25 Dec 2026").
- **Tests:**
  - **New:** `HolidayApiTests` (19), `WorkingDaysApiTests` (9), `DatabaseUpgradeTests` (3), a working-days unit theory (8 cases), and
    page tests for both cards.
  - **Updated to the approved new rules (none removed or skipped):** the LT-005 length and weekend assertions, the seed-data day
    counts, the manager page column check (now limited to the team table) and the input-label check (two new inputs).
- **Docs:** `app/README.md` notes the automatic database upgrade.

## Acceptance criteria
- [x] AC1: a manager adds a holiday, which is shown on both pages (`HolidayApiTests.Manager_adds_a_holiday_and_anyone_sees_it`, page tests, manual M1)
- [x] AC2: change a holiday's name or date, and remove it (`HolidayApiTests.Manager_changes_and_removes_a_holiday`, manual M1)
- [x] AC3: non-managers are refused, and the list is unchanged (`HolidayApiTests.Non_manager_cannot_change_the_list`)
- [x] AC4: no duplicate date, on add or on change (`HolidayApiTests.Duplicate_date_is_refused_on_add_and_on_change`, unique index)
- [x] AC5: a name is required; no past date; today is allowed (`HolidayApiTests.Holiday_needs_a_name`, `Holiday_in_the_past_is_refused_and_today_is_allowed`)
- [x] AC6: upcoming means today and later, soonest first, with an empty state (`HolidayApiTests.Upcoming_shows_today_and_later_soonest_first`, manual M2)
- [x] AC7: 24–28 Dec with 25 Dec a holiday counts as 2 days everywhere (`WorkingDaysApiTests.Days_leave_out_weekends_and_holidays_everywhere`)
- [x] AC8: a request only on holidays or weekends is refused (`WorkingDaysApiTests.Request_only_on_holidays_and_weekends_is_refused`)
- [x] AC9: at most 10 working days (`WorkingDaysApiTests.Limit_is_10_working_days`, `Holiday_inside_brings_a_longer_range_within_the_limit`)
- [x] AC10: existing requests keep their days (`WorkingDaysApiTests.Existing_requests_keep_their_days_when_holidays_change`, `DatabaseUpgradeTests`)
- [x] AC11: the other LT-005 rules are unchanged (`LeaveRulesApiTests`, `WorkingDaysApiTests.Sharing_only_a_holiday_still_overlaps`)
- [x] AC12: the demo data loads on any day without duplicates (`SeedTests`, `DatabaseUpgradeTests.Fresh_database_is_unaffected`)

## Known issues (from the AI review, accepted at G3)
1. **A last day of 9999-12-31 gives a server error.** `CountWorkingDays` steps with `AddDays(1)`, which overflows at
   `DateOnly.MaxValue`. A request ending on that date gets a 500 instead of a normal answer, but no data is damaged. One-line fix:
   loop over `DayNumber`. The fix could not be applied in REVIEW, because the engine allows only `review.md` in that stage.
2. **Old weekend-only requests show "0 days".** Requests made before LT-005 that fall only on a weekend (very unlikely) are recounted
   to 0 working days, and are re-checked on every start. This is harmless.
3. **Wording:** the date-change refusal says "can't be moved in the past". "Into the past" would read better.

## Testing
- Automated: `dotnet test app/LeaveTracker.sln` → 206 passed, 0 failed, 0 skipped. The engine ran it again in the TEST stage.
  Guardrail check: 27 files, 1538 lines, 0 violations.
- Upgrade smoke check: the built app started without errors against a copy of an existing LT-005 `leave.db`.
- Manual (about 3 minutes, steps in `test-report.md`). Start the app with `dotnet run --project app/src/LeaveTracker.Api`.
  - **M1:** on the manager page, as Maya:
    1. Add 25 Dec "Christmas Day".
    2. Add it again. The duplicate message appears under Date.
    3. Add a holiday with no name. The name message appears under Name.
    4. Change the holiday's name using only the keyboard.
    5. Pick Alex. The holiday card is hidden.
  - **M2:** on the employee page, "Upcoming public holidays" lists the holiday. As Priya, 24–28 Dec shows "2 days", and 25–27 Dec is
    refused.
  - **M3:** start the app on a database from before LT-006. It starts normally, and a Monday-to-Friday request shows 5 days.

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
| G1 (Specification) | Ashish Doke | 2026-11-29T15:36:31Z |
| G2 (Design) | Ashish Doke | 2026-11-29T15:42:25Z |
| G3 (Raise MR) | Ashish Doke | 2026-11-29T16:01:43Z |

Generated with AIDLC. All gates approved by humans. AI did not merge.
Full trace: `.aidlc/records/LT-006/`
