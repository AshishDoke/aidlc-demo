# LT-007: Change landing page title to Employee Leave Tracker

## Summary
This pull request updates the main `<h1>` heading on the Employee Leave Tracker landing page from "Leave Tracker" to "Employee Leave Tracker". The change clarifies the app's purpose without affecting the manager views or browser tab titles.

## Changes
- **Database:** None
- **API:** None
- **UI:** Modified `app/src/LeaveTracker.Api/wwwroot/index.html` to change the `<h1 class="app-name">` text.
- **Tests:** No automated tests changed. Validated existing UI via manual checks.

## Acceptance criteria
- [x] AC1: Main heading text on landing page is "Employee Leave Tracker" (Manual check)
- [x] AC2: Browser tab title remains unchanged (Manual check)
- [x] AC3: Manager view remains unchanged (Manual check)

## Testing
- Automated: `dotnet test app/LeaveTracker.sln`, 206 tests passed.
- Manual: Visually verified `index.html` and `manager.html`.

## AI disclosure
| Stage | Performed by |
|---|---|
| ANALYZE | ai:gemini-cli |
| PLAN | ai:gemini-cli |
| IMPLEMENT | ai:gemini-cli |
| TEST | ai:gemini-cli |
| REVIEW | ai:gemini-cli |
| MR | ai:gemini-cli |

| Gate | Approved by | When |
|---|---|---|
| G3 | Ashish Doke &lt;ashishdo@cybage.com&gt; | 2026-12-09T10:12:33Z |

Generated with AIDLC on the `quick` route. All gates on this route approved by humans. AI did not merge.
Full trace: `.aidlc/records/LT-007/`
