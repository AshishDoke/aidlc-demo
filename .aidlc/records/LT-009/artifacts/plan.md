# LT-009 Say "company public holiday" instead of "public holiday": Plan

## Affected files
| Path | Change | Why |
|---|---|---|
| app/src/LeaveTracker.Api/Services/PublicHolidayService.cs | modify | Five holiday-list messages (AC3) |
| app/src/LeaveTracker.Api/Services/LeaveRequestService.cs | modify | "Only weekends or public holidays" message (AC4) |
| app/src/LeaveTracker.Api/wwwroot/index.html | modify | Section heading and empty text (AC1) |
| app/src/LeaveTracker.Api/wwwroot/manager.html | modify | Heading, empty text, table caption, form title (AC2) |
| app/src/LeaveTracker.Api/wwwroot/js/holidays.js | modify | Form title when reset (AC2), two "could not be loaded" messages (AC5), comments that quote the card headings |
| app/tests/LeaveTracker.Tests/HolidayApiTests.cs | modify | Expect the new messages; check the "only managers" text literally (AC3) |
| app/tests/LeaveTracker.Tests/LeaveRulesApiTests.cs | modify | Expect the new message (AC4) |
| app/tests/LeaveTracker.Tests/WorkingDaysApiTests.cs | modify | Expect the new message (AC4) |
| app/tests/LeaveTracker.Tests/EmployeePageTests.cs | modify | Expect the new wording; check no old wording is left in the served files (AC1, AC5) |
| app/tests/LeaveTracker.Tests/ManagerPageTests.cs | modify | Check the manager page wording, which has no test today (AC2) |

Not changed: code names (`PublicHoliday`, `PublicHolidayService`), addresses, stored data, and code comments that describe the LT-006 rules. People using the app never see these.

## Tasks
### US1 (P1): The app says "company public holiday" everywhere
- **T1**: Change the wording in the server messages (covers AC3, AC4)
  - [ ] Update the messages in `PublicHolidayService.cs` and `LeaveRequestService.cs`
  - [ ] Update the expected text in `HolidayApiTests.cs`, `LeaveRulesApiTests.cs` and `WorkingDaysApiTests.cs`, keeping every existing check
  - [ ] Add a literal check of "Only managers can change the list of company public holidays."
- **T2**: Change the wording on the employee and manager pages (covers AC1, AC2, AC5)
  - [ ] Update `index.html`, `manager.html` and `holidays.js`
  - [ ] Update the employee page test for the new heading and empty text
  - [ ] Add a manager page test for the heading, empty text, caption and form title (in the page and in the script)
  - [ ] Add a test that both "could not be loaded" messages use the new wording, and that no served page or script has "public holiday" without "company" in front

## Plan data
```aidlc-plan
{
  "tasks": [
    {"id": "T1", "title": "Change the wording in the server messages", "covers": ["AC3", "AC4"]},
    {"id": "T2", "title": "Change the wording on the employee and manager pages", "covers": ["AC1", "AC2", "AC5"]}
  ],
  "allowed_files": [
    "app/src/LeaveTracker.Api/Services/PublicHolidayService.cs",
    "app/src/LeaveTracker.Api/Services/LeaveRequestService.cs",
    "app/src/LeaveTracker.Api/wwwroot/index.html",
    "app/src/LeaveTracker.Api/wwwroot/manager.html",
    "app/src/LeaveTracker.Api/wwwroot/js/holidays.js",
    "app/tests/LeaveTracker.Tests/HolidayApiTests.cs",
    "app/tests/LeaveTracker.Tests/LeaveRulesApiTests.cs",
    "app/tests/LeaveTracker.Tests/WorkingDaysApiTests.cs",
    "app/tests/LeaveTracker.Tests/EmployeePageTests.cs",
    "app/tests/LeaveTracker.Tests/ManagerPageTests.cs"
  ],
  "test_command": "dotnet test app/LeaveTracker.sln"
}
```
