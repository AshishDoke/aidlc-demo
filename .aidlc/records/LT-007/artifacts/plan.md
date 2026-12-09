# LT-007 Change landing page title to Employee Leave Tracker: Plan

## Affected files
| Path | Change | Why |
|---|---|---|
| app/src/LeaveTracker.Api/wwwroot/index.html | modify | Change the main `<h1>` text from "Leave Tracker" to "Employee Leave Tracker". The `<title>` remains unchanged as per AC2. |

## Tasks
### US1 (P1): Change landing page title
- **T1**: Change heading in index.html (covers AC1, AC2, AC3)
  - [ ] Open `app/src/LeaveTracker.Api/wwwroot/index.html`.
  - [ ] Change the `<h1>` with class `app-name` to "Employee Leave Tracker".
  - [ ] Verify `<title>` is not changed.
  - [ ] Verify `manager.html` is not affected.

## Plan data
```aidlc-plan
{
  "tasks": [
    {"id": "T1", "title": "Change heading in index.html", "covers": ["AC1", "AC2", "AC3"]}
  ],
  "allowed_files": [
    "app/src/LeaveTracker.Api/wwwroot/index.html"
  ],
  "test_command": "dotnet test app/LeaveTracker.sln"
}
```
