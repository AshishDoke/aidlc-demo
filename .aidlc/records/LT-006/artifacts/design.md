# LT-006 Public holidays and counting working days: Design

## Context
- `Services/LeaveRequestService.cs` holds every leave rule. `DaysCovered(first, last)` returns calendar days, and it is **computed on
  every read** in `LeaveRequestResponse.From`. Nothing is stored. `CheckHrRules` enforces the 10-day limit on calendar days
  (`MaxDays = 10`) and the "only a weekend" rule (only for 1–2 day requests).
- `Data/LeaveDbContext.cs` has two entities (`Employee`, `LeaveRequest`). The schema is made by `Database.EnsureCreated()` in
  `Program.cs`. **`EnsureCreated` does nothing on an existing `leave.db`**, so a new table or column would never reach a database
  created by LT-001..LT-005. There are no migrations (project.md).
- Identity: `Endpoints/CurrentEmployee.ResolveAsync` reads `X-Employee-Id`. Managers are `Employee.IsManager`.
- Errors: services throw `RuleViolationException` (field → messages, plus `RuleKind`). `RuleResults.ToResult` maps it to
  400/403/404/409. The pages show field errors beside the matching input (`js/api.js` → `fieldErrors`).
- Pages: `wwwroot/index.html` + `js/employee.js` (employee page), `wwwroot/manager.html` + `js/manager.js` (manager page; the team section
  is shown only when a manager is picked). Both show the API's `daysCovered` in a "Days" column, and `format.js#daysText` renders
  "N days" in confirmations.
- Tests: xUnit, `TestAppFactory` (SQLite in-memory, fixed `TestClock`, default today 2026-11-02 Monday), `TestDb` for service tests.
  Page tests check served markup. Interactive behaviour is covered by a manual checklist.

## Approach
1. **Holiday list.** Add a new entity `PublicHoliday { Id, Date (DateOnly), Name }` with a unique index on `Date`. Add a new
   `Services/PublicHolidayService` that owns the list rules: only managers may change it (Forbidden), the name is required, trimmed and
   at most 500 characters (spec Q7), the date is required, the date is not before today on add or when the date is changed (spec Q2:
   renaming or removing a past holiday is allowed), and no other holiday may have the same date. "Today" uses the same
   `TimeProvider` local-date rule as `LeaveRequestService.Today()` (LT-005 Q1).
2. **Working days, stored on the request.** Add `LeaveRequest.WorkingDays (int)`. `LeaveRequestService.AddAsync` loads the holidays
   between first and last day, counts working days with a new static `CountWorkingDays(first, last, holidays)`, then applies:
   - Rule 5 (extended): if working days = 0, add the "only weekends or public holidays" message on `firstDay`.
   - Rule 3 (changed): if working days > 10, add the "at most 10 working days" message on `lastDay`.
   It saves the count in `WorkingDays`. `LeaveRequestResponse.From` returns `r.WorkingDays` as `daysCovered`, so later holiday changes
   never alter an existing request (spec rule 6, AC10). `DaysCovered` (calendar) stays for internal calendar uses (seed tests).
   The overlap rule and the sick-leave grace period are untouched (calendar days, spec Q8, AC11).
3. **Upgrading existing databases.** Add a new `Data/DatabaseUpgrade.UpgradeAsync(db)`, run in `Program.cs` right after
   `EnsureCreatedAsync()` and before seeding. It is idempotent and does three things (SQLite SQL, matching what `EnsureCreated` makes for
   a new database):
   - `CREATE TABLE IF NOT EXISTS "PublicHolidays" (...)` + `CREATE UNIQUE INDEX IF NOT EXISTS ...` on `Date`.
   - If `pragma table_info('LeaveRequests')` has no `WorkingDays` column: `ALTER TABLE "LeaveRequests" ADD COLUMN "WorkingDays"
     INTEGER NOT NULL DEFAULT 0`.
   - The one-time recount (spec Q1): every request with `WorkingDays = 0` gets its count from weekends only (no holidays exist then).
     A request asked for under the new rules can never have 0 working days, so 0 safely means "not counted yet". Running it again
     finds no rows.
   On a fresh database `EnsureCreated` already makes both, so the first two steps do nothing.
4. **API.** Add a new `Endpoints/HolidayEndpoints.cs` with read routes open to anyone and write routes needing `X-Employee-Id` of a
   manager. The JSON field `daysCovered` keeps its name and now carries working days.
5. **Employee page.** Add a new "Upcoming public holidays" card to `index.html` (heading, `<ul>`, a "no upcoming holidays" text, an
   error slot). A new `js/holidays.js#showUpcoming()` fills it from `GET /api/holidays/upcoming` on load, without needing a picked
   person (spec Q13). Each item reads "Fri 25 Dec 2026 – Christmas Day" as text.
6. **Manager page.** Add a new "Public holidays" card to `manager.html`, shown and hidden together with the team section (managers
   only). It has a table (Date, Name, Change, Remove), listing all holidays soonest first (spec Q10), and one labelled form (Date,
   Name, "Add holiday"). "Change" loads the row into the same form ("Save change" + "Cancel"). "Remove" deletes straight away (spec
   Q11). Each action shows a confirmation in a status region. Field errors appear beside Date or Name, and others in an alert region.
   `js/holidays.js#initManagerHolidays(getEmployeeId)` holds this logic, and `manager.js` calls it.
7. **Messages** (spec Q14):
   - `firstDay`: "A request that falls only on weekends or public holidays isn't allowed. 2026-12-25 to 2026-12-27 has no working days."
     For a single day: "… isn't allowed. 2026-12-25 is not a working day."
   - `lastDay`: "A request can be at most 10 working days long. This one has 11 working days (2026-12-07 to 2026-12-21)."
   - 403: "Only managers can change the list of public holidays."
   - `date`: "2026-12-25 is already a public holiday (Christmas Day)." / "A public holiday can't be added in the past. 2026-11-30 is
     before today (2026-12-01)." / "Date is required." / "Date must be a date like 2026-12-25 (year-month-day)."
   - `name`: "A public holiday needs a name." / "Name must be 500 characters or fewer."
   - 404: "No public holiday with id {id}."

**Alternatives considered**
- Compute working days on every read from the current holiday list: rejected. Adding or removing a holiday would change existing
  requests, which spec rule 6 and AC10 forbid.
- Delete `leave.db` on start, or tell people to delete it: rejected. It loses real data and breaks "no manual setup steps".
  EF Core migrations were also rejected: project.md fixes `EnsureCreated` and no migrations.
- Rename the JSON field `daysCovered` to `days`: rejected as needless churn across both pages and about 10 tests. The label on screen
  is already "Days".
- Report a duplicate holiday date as 409 Conflict: rejected. It is an input problem, and 400 with a `date` field error puts the message
  beside the Date input, the same way the duplicate-email rule (LT-001) works.

## Affected files
| Path | Change |
|---|---|
| app/src/LeaveTracker.Api/Data/PublicHoliday.cs | create |
| app/src/LeaveTracker.Api/Data/LeaveRequest.cs | modify (add `WorkingDays`) |
| app/src/LeaveTracker.Api/Data/LeaveDbContext.cs | modify (`PublicHolidays` set, unique date, name length) |
| app/src/LeaveTracker.Api/Data/DatabaseUpgrade.cs | create |
| app/src/LeaveTracker.Api/Services/PublicHolidayService.cs | create |
| app/src/LeaveTracker.Api/Services/LeaveRequestService.cs | modify (working days, rules 3 and 5, store count) |
| app/src/LeaveTracker.Api/Contracts/HolidayContracts.cs | create (`SaveHolidayRequest`, `HolidayResponse`) |
| app/src/LeaveTracker.Api/Contracts/LeaveRequestResponse.cs | modify (`daysCovered` = stored working days) |
| app/src/LeaveTracker.Api/Endpoints/HolidayEndpoints.cs | create |
| app/src/LeaveTracker.Api/Program.cs | modify (register service, run upgrade, map endpoints) |
| app/src/LeaveTracker.Api/wwwroot/index.html | modify (upcoming holidays card) |
| app/src/LeaveTracker.Api/wwwroot/manager.html | modify (holiday list card + form) |
| app/src/LeaveTracker.Api/wwwroot/js/holidays.js | create |
| app/src/LeaveTracker.Api/wwwroot/js/employee.js | modify (call `showUpcoming`) |
| app/src/LeaveTracker.Api/wwwroot/js/manager.js | modify (show holiday card for managers, call `initManagerHolidays`) |
| app/src/LeaveTracker.Api/wwwroot/js/format.js | modify (weekday + date text for holidays, if not already available) |
| app/src/LeaveTracker.Api/wwwroot/css/site.css | modify (small styles for the holiday list) |
| app/README.md | modify (mention holidays and the automatic database upgrade) |
| app/tests/LeaveTracker.Tests/HolidayApiTests.cs | create |
| app/tests/LeaveTracker.Tests/WorkingDaysApiTests.cs | create |
| app/tests/LeaveTracker.Tests/DatabaseUpgradeTests.cs | create |
| app/tests/LeaveTracker.Tests/LeaveRequestServiceTests.cs | modify (unit tests for `CountWorkingDays`) |
| app/tests/LeaveTracker.Tests/LeaveRulesApiTests.cs | modify (LT-005 AC4/AC8/AC10 updated to the approved new rules and wording) |
| app/tests/LeaveTracker.Tests/LeaveRequestApiTests.cs | modify (seed-data check: `daysCovered` = working days, not calendar days) |
| app/tests/LeaveTracker.Tests/SeedTests.cs | modify (seeded requests store 1–10 working days) |
| app/tests/LeaveTracker.Tests/EmployeePageTests.cs | modify (upcoming holidays markup) |
| app/tests/LeaveTracker.Tests/ManagerPageTests.cs | modify (holiday card markup, labels, hidden by default) |

## Data
- **New table `PublicHolidays`**: `Id` INTEGER PK autoincrement. `Date` TEXT `yyyy-MM-dd` (DateOnly), required, **unique index**.
  `Name` TEXT required, max 500, stored trimmed.
- **`LeaveRequests.WorkingDays`**: INTEGER NOT NULL, default 0. It is set once when a request is made, and never recalculated
  afterwards (spec rule 6).
- **Upgrade of existing databases**: `DatabaseUpgrade.UpgradeAsync`, idempotent, run at every start (see Approach 3). The one-time
  recount sets `WorkingDays` for old rows from weekends only (spec Q1).
- **Seed data**: unchanged. No demo holidays (spec Q12). The example requests go through `AddAsync`, so they get `WorkingDays`, and the
  existing date choices already give 1–10 working days on any start day (5-day ranges starting any weekday give 3–5. The 2-day sick
  leave and the 1-day unpaid start on a weekday).

## API
| Method | Route | Request | Response | Codes |
|---|---|---|---|---|
| GET | /api/holidays | none (anyone) | `[{ id, date, name }]`, all holidays, date ascending | 200 |
| GET | /api/holidays/upcoming | none (anyone) | `[{ id, date, name }]`, date ≥ today, ascending | 200 |
| POST | /api/holidays | header `X-Employee-Id`, body `{ date: "yyyy-MM-dd", name }` | the new holiday, `Location: /api/holidays/{id}` | 201, 400 (who are you / validation: date, name), 403 (not a manager) |
| PUT | /api/holidays/{id} | header `X-Employee-Id`, body `{ date, name }` | the updated holiday | 200, 400, 403, 404 |
| DELETE | /api/holidays/{id} | header `X-Employee-Id` | empty | 204, 400 (who are you), 403, 404 |
| (changed) any route returning leave requests | — | `daysCovered` = the request's stored working days | — | unchanged |
| (changed) POST /api/leave-requests | unchanged | unchanged | — | 400 now also for "no working days" and "more than 10 working days" |

Check order for writes: who are you (400) → is a manager (403) → holiday exists (404, PUT/DELETE) → validation (400, all field errors
together). A duplicate date that slips past the check (two managers at once) hits the unique index. The `DbUpdateException` is caught
and returned as the same `date` message.

## Risks
| Risk | Mitigation |
|---|---|
| Existing `leave.db` files lack the new table and column, so the app would crash on the first query. | `DatabaseUpgrade` adds both at startup, idempotently. Covered by a test that builds the LT-005 schema by hand, inserts rows, runs the upgrade twice and checks the table, column and recounted values. |
| Hand-written upgrade SQL drifts from what EF expects, for example the wrong column type. | The upgrade test then runs normal EF queries (holiday add/list, request reads) on the upgraded database. A second test checks the upgrade does nothing on a fresh `EnsureCreated` database. |
| Existing tests encode the old rules (10 calendar days, weekend-only wording, calendar `daysCovered` for seed data). | Update only those assertions to the G1-approved rules and wording, as listed in Affected files. No test is deleted or skipped. Each changed test keeps its intent: boundary at 10 vs 11, weekend-only refused, seed counts valid. |
| Seed dates could yield 0 working days. | Not possible: the seed already moves single days off weekends, and multi-day ranges include weekdays. With no demo holidays, holidays can't reduce them. SeedTests asserts 1–10 stored working days across all weekdays as start days (the existing test loop). |
| Anyone can act as a manager by sending a manager's id (no login). | Known demo limitation (project.md). The API still enforces "manager only", so the rule is in place once real login exists. |
| Two managers add the same date at once. | Unique index on `Date`. The resulting error is translated into the normal duplicate-date message (400). |
| Past-date check on update could block renaming a past holiday. | The past check runs only when the date is changed (spec Q2). A unit test renames a past holiday successfully. |
| Large date ranges counted day by day. | A request is at most a few weeks long, and longer ones are refused after counting. Counting is O(days), and holidays are loaded for that range only. |
| Stored HTML injection via holiday names on pages. | Pages set names with `textContent`, never `innerHTML` (same as existing reason/comment rendering). |

No new dependencies.

## Test strategy
| AC | Test type | Test |
|---|---|---|
| AC1 | integration (API) | HolidayApiTests: Maya POSTs 2026-12-25 "Christmas Day" → 201. It appears in `GET /api/holidays` and `GET /api/holidays/upcoming`. |
| AC1, AC6 | page markup + manual | EmployeePageTests: "Upcoming public holidays" heading, list and empty-state text present. ManagerPageTests: holiday card hidden by default, labelled Date and Name inputs, status and alert regions. Manual check: add on the manager page, then see it on the employee page. |
| AC2 | integration | HolidayApiTests: PUT renames and re-dates (visible in both lists). DELETE → 204, gone from both lists. Unknown id → 404. |
| AC3 | integration | HolidayApiTests: Alex (not a manager) POST/PUT/DELETE → 403 with the message, list unchanged. No header → 400. The employee page has no holiday form (markup test). |
| AC4 | integration | HolidayApiTests: add a duplicate date → 400 `date` message naming the holiday. PUT another holiday onto that date → same. Count unchanged. |
| AC5 | integration + unit | HolidayApiTests (today 2026-12-01): empty or blank name → `name` message. 2026-11-30 → past message. 2026-12-01 → 201. Bad date text → parse message. LeaveRequest/holiday service unit test: renaming a past holiday is allowed, but moving a date into the past is refused (Q2). |
| AC6 | integration | HolidayApiTests (today 2026-12-10): holidays 12-09, 12-10, 12-31, 12-25 → upcoming returns 12-10, 12-25, 12-31 in order, and all four in `GET /api/holidays`. Empty list → `[]`. Manual check of the empty-state text. |
| AC7 | integration + unit | WorkingDaysApiTests: with 2026-12-25 a holiday, 24–28 Dec → 201 and `daysCovered` 2 in the POST reply, `/api/me/leave-requests` and Maya's pending list. 14–18 Dec → 5. Unit: `CountWorkingDays` for a weekday, weekend, holiday, holiday on a weekend (Q6), and a month and year boundary. |
| AC8 | integration | WorkingDaysApiTests: 25 Dec only, and 25–27 Dec → 400 `firstDay` "only weekends or public holidays" message, nothing kept. LeaveRulesApiTests: Saturday, Sunday, Sat–Sun still refused with the new wording. |
| AC9 | integration | WorkingDaysApiTests (no holidays): 7–18 Dec → 201 (`daysCovered` 10). 7–21 Dec → 400 `lastDay` "at most 10 working days … has 11 working days". With 25 Dec a holiday: 14–28 Dec → 201. LeaveRulesApiTests AC4 updated to the same boundary. |
| AC10 | integration | WorkingDaysApiTests: request 24–28 Dec made with no holidays (3). Then add 25 Dec: still 3. Request made while 25 Dec is a holiday (2). Remove the holiday: still 2. Both stay pending and can be approved. |
| AC10, Q1 | integration (DB) | DatabaseUpgradeTests: old schema plus rows (Mon–Fri = 5, Fri–Mon = 2), upgrade → `WorkingDays` 5 and 2, `PublicHolidays` exists. Second run changes nothing. A fresh database is unaffected. |
| AC11 | integration (existing) | LeaveRulesApiTests (LT-005) stay green: past, sick grace 7/8 days, last before first, reason 500, overlap including a shared weekend day, several messages at once. Plus one new overlap case where the shared day is a holiday. |
| AC12 | integration (existing + updated) | SeedTests: seeding on every weekday start date succeeds, no duplicates on restart, and stored working days are 1–10. |
| all | build | `dotnet test app/LeaveTracker.sln` green. |
