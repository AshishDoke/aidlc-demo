# LT-006 Public holidays and counting working days: Plan

## Tasks
- **T1**: Data model and automatic database upgrade (covers AC12).
  - Add `Data/PublicHoliday.cs` (Id, Date, Name). Add `LeaveRequest.WorkingDays`. Update `LeaveDbContext` (`PublicHolidays` set, unique
    `Date`, required `Name` max 500).
  - Add `Data/DatabaseUpgrade.UpgradeAsync`: create the `PublicHolidays` table and index if missing, add the `WorkingDays` column if
    missing, then recount rows with `WorkingDays = 0` from weekends only (spec Q1). Idempotent.
  - `Program.cs`: run the upgrade after `EnsureCreatedAsync()` and before seeding.
  - For now `AddAsync` stores the weekend-only count, so new rows are never 0. Holidays come in T3.
  - Add `DatabaseUpgradeTests`: an old LT-005 schema with rows is upgraded (table, column, counts 5 and 2). A second run changes
    nothing. A fresh database is unaffected, and EF reads and writes work afterwards.
  - `app/README.md`: note the automatic upgrade.
  - Every existing test must still pass. No rule changes yet.
- **T2**: Holiday list rules and API (covers AC1, AC2, AC3, AC4, AC5, AC6).
  - Add `Services/PublicHolidayService` (list all, list upcoming, add, update, remove). Rules: manager only (403), name required, trimmed,
    max 500, date required, not in the past on add or date change (rename of a past holiday allowed, Q2), no duplicate date
    (`DbUpdateException` from the unique index is mapped to the same message).
  - Add `Contracts/HolidayContracts.cs`, `Endpoints/HolidayEndpoints.cs` (GET all, GET upcoming, POST, PUT, DELETE), and the `Program.cs`
    registration and mapping.
  - Add `HolidayApiTests` for AC1–AC6, plus service tests for renaming a past holiday and moving a date into the past.
- **T3**: Working days on requests, and rules 3 and 5 changed (covers AC7, AC8, AC9, AC10, AC11, AC12).
  - `LeaveRequestService`: `CountWorkingDays(first, last, holidays)`. `AddAsync` loads holidays in range, refuses 0 working days
    (`firstDay`, new wording) and more than 10 working days (`lastDay`, new wording), and stores `WorkingDays`.
  - `LeaveRequestResponse.daysCovered` = stored `WorkingDays`.
  - Add `WorkingDaysApiTests` (AC7–AC10, the AC11 holiday-overlap case) and `CountWorkingDays` unit tests.
  - Update the old-rule assertions in `LeaveRulesApiTests` (10-day boundary, weekend wording), `LeaveRequestApiTests` (seed
    `daysCovered` = working days) and `SeedTests` (stored 1–10 working days). Change only the assertions the approved rules make
    outdated.
- **T4**: Employee page "Upcoming public holidays" (covers AC1, AC6).
  - `index.html` card (heading, list, empty-state text, error slot). New `js/holidays.js#showUpcoming`, called from `employee.js` on load
    without needing a picked person. `format.js` holiday date text if needed. Small `site.css` styles.
  - `EmployeePageTests`: card markup present, and no holiday edit controls on the employee page (AC3).
- **T5**: Manager page holiday list and form (covers AC1, AC2, AC3, AC4, AC5).
  - `manager.html` card (table: Date, Name, Change, Remove; labelled Date and Name form, Add / Save change / Cancel; status and alert
    regions; field error slots), hidden by default.
  - `js/holidays.js#initManagerHolidays(getEmployeeId)`. `manager.js` shows the card only when a manager is picked. Names are set with
    `textContent`.
  - `ManagerPageTests`: card hidden by default, every input labelled, columns present, error and status regions.
  - Manual UI checklist in the test report: add, change, remove, errors beside fields, then visible on the employee page.

`allowed_files` lists the design's "Affected files". Test files use the test-project glob, because T3 updates existing tests whose
assertions encode the old LT-005 rules.

## Plan data
```aidlc-plan
{
  "tasks": [
    {"id": "T1", "title": "Data model and automatic database upgrade", "covers": ["AC12"]},
    {"id": "T2", "title": "Holiday list rules and API", "covers": ["AC1", "AC2", "AC3", "AC4", "AC5", "AC6"]},
    {"id": "T3", "title": "Working days on requests; rules 3 and 5 changed", "covers": ["AC7", "AC8", "AC9", "AC10", "AC11", "AC12"]},
    {"id": "T4", "title": "Employee page: upcoming public holidays", "covers": ["AC1", "AC6"]},
    {"id": "T5", "title": "Manager page: holiday list and form", "covers": ["AC1", "AC2", "AC3", "AC4", "AC5"]}
  ],
  "allowed_files": [
    "app/src/LeaveTracker.Api/Data/PublicHoliday.cs",
    "app/src/LeaveTracker.Api/Data/LeaveRequest.cs",
    "app/src/LeaveTracker.Api/Data/LeaveDbContext.cs",
    "app/src/LeaveTracker.Api/Data/DatabaseUpgrade.cs",
    "app/src/LeaveTracker.Api/Services/PublicHolidayService.cs",
    "app/src/LeaveTracker.Api/Services/LeaveRequestService.cs",
    "app/src/LeaveTracker.Api/Contracts/HolidayContracts.cs",
    "app/src/LeaveTracker.Api/Contracts/LeaveRequestResponse.cs",
    "app/src/LeaveTracker.Api/Endpoints/HolidayEndpoints.cs",
    "app/src/LeaveTracker.Api/Program.cs",
    "app/src/LeaveTracker.Api/wwwroot/index.html",
    "app/src/LeaveTracker.Api/wwwroot/manager.html",
    "app/src/LeaveTracker.Api/wwwroot/js/holidays.js",
    "app/src/LeaveTracker.Api/wwwroot/js/employee.js",
    "app/src/LeaveTracker.Api/wwwroot/js/manager.js",
    "app/src/LeaveTracker.Api/wwwroot/js/format.js",
    "app/src/LeaveTracker.Api/wwwroot/css/site.css",
    "app/README.md",
    "app/tests/LeaveTracker.Tests/**"
  ],
  "test_command": "dotnet test app/LeaveTracker.sln"
}
```
