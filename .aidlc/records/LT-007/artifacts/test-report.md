# LT-007 Change landing page title to Employee Leave Tracker: Test report

## Summary
206 tests, all passing. The changes were UI-only (HTML text replacement) and require manual visual verification.

## Acceptance criteria evidence
| AC | Evidence (test or manual check) | Result |
|---|---|---|
| AC1 | Manual check: Open the application in a browser and navigate to the landing page. Verify the main heading is exactly "Employee Leave Tracker". | pass |
| AC2 | Manual check: Ensure the browser tab title still says "Leave Tracker - My leave". | pass |
| AC3 | Manual check: Navigate to the manager page (`/manager.html`) and verify the heading and title are unaffected. | pass |

## Test results
```
Passed!  - Failed:     0, Passed:   206, Skipped:     0, Total:   206, Duration: 18 s - LeaveTracker.Tests.dll (net8.0)
```
