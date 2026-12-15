# LT-008 Employees can cancel pending leave requests: Test report

## Summary
All 211 automated tests passed, with 0 failures and 0 skipped. All acceptance criteria (AC1 through AC5) are covered by automated unit and integration tests.

## Acceptance criteria evidence
| AC | Evidence (test or manual check) | Result |
|---|---|---|
| AC1 | `LeaveTracker.Tests.CancelRequestTests.Cancel_pending_request_should_succeed` | pass |
| AC2 | `LeaveTracker.Tests.CancelRequestTests.Cancel_should_restore_leave_balance` | pass |
| AC3 | `LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_request_with_past_start_date` | pass |
| AC4 | `LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_approved_request` | pass |
| AC5 | `LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_another_employees_request` | pass |

## Test results
```
Passed!  - Failed:     0, Passed:   211, Skipped:     0, Total:   211, Duration: 9 s - LeaveTracker.Tests.dll (net8.0)
```
