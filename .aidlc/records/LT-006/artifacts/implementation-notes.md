# LT-006 Public holidays and counting working days: Implementation notes

## Summary
Added a shared list of public holidays (a manager-only API, plus a card on the manager page) and an "Upcoming public holidays" card
on the employee page. Requests now store their working days when made (no weekends, no holidays), the 10-day limit counts working
days, and a request with no working days is refused. An idempotent start-up upgrade brings LT-001..LT-005 databases up to date and
recounts their requests once in working days (spec Q1). 206 tests pass (165 before this run).

## Tasks
### T1: Data model and automatic database upgrade
- Commit: 2cca387
- Changes: `Data/PublicHoliday.cs` (new), `Data/LeaveRequest.cs` (`WorkingDays`), `Data/LeaveDbContext.cs` (`PublicHolidays`, unique
  `Date`, `Name` max 500), `Data/DatabaseUpgrade.cs` (new), `Program.cs` (upgrade after `EnsureCreatedAsync`),
  `Services/LeaveRequestService.cs` (`CountWorkingDays`, stored on new requests, weekends only in this task),
  `tests/DatabaseUpgradeTests.cs` (new), `app/README.md`.
- Notes: the old schema is simulated in tests by dropping the new table and column from a fresh database (SQLite `DROP COLUMN`).
  That matches the real LT-005 shape exactly, without hand-written DDL. `WorkingDays = 0` is used as "not counted yet", which is
  safe because a request asked for under the current rules always has at least one working day.
  Manual check: started the built app against a copy of the existing local `leave.db` (made by LT-005) in the scratchpad. It
  started without errors, so the upgrade and seed check ran. Querying the running API with `curl` was blocked by the AIDLC
  guardrail, so the read-back is left to the manual checklist in TEST.

### T2: Holiday list rules and API
- Commit: 8881a08
- Changes: `Services/PublicHolidayService.cs`, `Contracts/HolidayContracts.cs`, `Endpoints/HolidayEndpoints.cs` (all new),
  `Program.cs` (register and map), `tests/HolidayApiTests.cs` (new, 19 tests).
- Notes: routes are `GET /api/holidays`, `GET /api/holidays/upcoming`, `POST /api/holidays`, `PUT /api/holidays/{id}` and
  `DELETE /api/holidays/{id}`. Check order: who are you (400), then manager (403), then exists (404), then validation (400, all field
  errors together). The date is parsed in the endpoint, so bad text gets a plain-words message, the same way leave requests work.
  The past-date message says "can't be added in the past" on add and "can't be moved in the past" on a date change. The second
  wording isn't in spec Q14, which only covered adding. The unique-index backstop (`DbUpdateException` → normal message) is in place.
  The test checks both layers separately, because a real race can't be reproduced reliably.

### T3: Working days on requests, and rules 3 and 5 changed
- Commit: fc1745b
- Changes: `Services/LeaveRequestService.cs` (holidays in range loaded, rule 3 = 10 working days, rule 5 = no working days, count
  stored with the current holiday list), `Contracts/LeaveRequestResponse.cs` (`daysCovered` = stored `WorkingDays`),
  `tests/WorkingDaysApiTests.cs` (new), `tests/LeaveRequestServiceTests.cs` (`CountWorkingDays` theory).
- Updated existing assertions for the approved rule change. No test was deleted or skipped:
  - `LeaveRulesApiTests`: the 10-day boundary is now 10 or 11 **working** days (dates moved to 2026-12-29 onwards, after Alex's demo
    request, so only the length rule is involved). The weekend-only wording is now "only on weekends or public holidays … is not a
    working day / has no working days". The "several rules" example is now 11 working days.
  - `LeaveRequestApiTests`: seed data `daysCovered` is now weekdays rather than calendar days.
  - `SeedTests`: also asserts that stored working days are between 1 and 10.
- Notes: the new working-day API tests first failed because their dates overlapped Alex's demo request (seeded 14 days after the
  test "today"). They now ask as Priya, whose only demo request is in the past. The overlap rule and the sick-leave grace period are
  unchanged (calendar days, spec Q8). A new test checks that sharing only a holiday still overlaps.

### T4: Employee page "Upcoming public holidays"
- Commit: faf71d0
- Changes: `wwwroot/index.html` (new card after "My requests"), `wwwroot/js/holidays.js` (new, `showUpcoming`), `wwwroot/js/employee.js`
  (called on load, independent of the picker), `wwwroot/js/format.js` (`formatDayWithWeekday`: "Fri 25 Dec 2026", computed in UTC),
  `wwwroot/css/site.css`, `tests/EmployeePageTests.cs` (new card test, weekday helper test, and holidays.js added to the asset-type
  and no-innerHTML or external-URL checks).
- Notes: checked `formatDayWithWeekday` with Node: 2026-12-25 → "Fri 25 Dec 2026", 2028-02-29 → "Tue 29 Feb 2028", and bad input is
  returned unchanged.

### T5: Manager page holiday list and form
- Commit: e509828
- Changes: `wwwroot/manager.html` (new "Public holidays" card: table Date/Name/Change/Remove, a labelled Date and Name form with error
  slots, status and alert regions, hidden by default), `wwwroot/js/holidays.js` (`initManagerHolidays`), `wwwroot/js/manager.js`
  (card shown only for managers, reset when someone else is picked), `wwwroot/css/site.css`, `tests/ManagerPageTests.cs`.
- Updated existing assertions: `Team_table_has_all_columns` now reads only the team table's headers, because the page has a second
  table. `Every_input_has_a_label` now expects the two new holiday inputs. Two new tests cover the card markup and the script wiring.
  The no-innerHTML check also covers holidays.js.
- Notes: "Change" loads the row into the same form ("Save change" plus "Cancel"). "Remove" acts straight away and confirms in the
  status region (spec Q11). A 403 or 404 shows the message and reloads the list. Row buttons have aria-labels naming the holiday,
  so keyboard and screen-reader users know which row they act on.
