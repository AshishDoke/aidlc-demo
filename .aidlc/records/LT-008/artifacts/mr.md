# LT-008: Employees can cancel pending leave requests

## Summary
Enables employees to cancel their own pending leave requests whose start date is in the future without requiring manager intervention. When cancelled, the leave request status is updated to `Cancelled` and the leave duration (working days) is automatically restored to the employee's available leave balance.

## Changes
- **Database:** Added `Cancelled` to `LeaveStatus` enum, added `LeaveBalance` to `Employee` entity, and updated `DatabaseUpgrade.cs` to automatically migrate pre-LT-008 SQLite databases by adding `LeaveBalance INTEGER NOT NULL DEFAULT 0`.
- **API:** Added `DELETE /api/my/requests/{id}` endpoint and implemented `LeaveRequestService.CancelAsync`, which validates employee ownership (403), pending status (409), and future start date (409) before updating status and restoring leave balance.
- **UI:** Added an interactive "Cancel" button next to pending leave requests in `employee.js`, dynamically sending `DELETE /api/my/requests/{id}` and updating the UI status.
- **Tests:** Created `CancelRequestTests.cs` verifying cancellation success, balance restoration, past date prohibition, non-pending prohibition, and cross-employee authorization failure. Updated `DatabaseUpgradeTests.cs` to validate upgrade from legacy database shapes.

## Acceptance criteria
- [x] AC1: Given an employee has a pending leave request with a start date in the future, when they cancel the request, then the request's status changes to "Cancelled". (`LeaveTracker.Tests.CancelRequestTests.Cancel_pending_request_should_succeed`)
- [x] AC2: Given an employee successfully cancels a pending leave request, when their balance is checked, then the number of days for that leave request has been added back to their leave balance. (`LeaveTracker.Tests.CancelRequestTests.Cancel_should_restore_leave_balance`)
- [x] AC3: Given an employee has a pending leave request with a start date in the past, when they attempt to cancel it, then the cancellation fails with a clear error message. (`LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_request_with_past_start_date`)
- [x] AC4: Given an employee has an approved leave request, when they attempt to cancel it, then the cancellation fails with a clear error message. (`LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_approved_request`)
- [x] AC5: Given an employee attempts to cancel a leave request belonging to another employee, when the action is attempted, then the cancellation fails with an error indicating they are not authorized. (`LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_another_employees_request`)

## Testing
- **Automated:** `dotnet test app/LeaveTracker.sln` — 211 tests passed, 0 failed, 0 skipped.
- **Manual verification:**
  1. Start the API with `dotnet run --project app/src/LeaveTracker.Api`.
  2. Open the web UI as an employee (e.g. Maya or an employee reporting to Maya).
  3. Locate a pending leave request with future dates and click the "Cancel" button.
  4. Confirm the status updates to "Cancelled" and the employee's leave balance increases by the request's working days.

## AI disclosure
| Stage | Performed by |
|---|---|
| INTAKE | engine (initiated by ai:gemini-cli) |
| ANALYZE | ai:gemini-cli |
| PLAN | ai:gemini-cli |
| IMPLEMENT | ai:gemini-cli |
| TEST | ai:gemini-cli |
| REVIEW | ai:gemini-cli |
| MR | ai:gemini-cli |

| Gate | Approved by | When |
|---|---|---|
| G3 | Ashish Doke <ashishdo@cybage.com> | 2026-12-15T14:22:51Z |

Generated with AIDLC on the quick route. All gates on this route approved by humans. AI did not merge.
Full trace: `.aidlc/records/LT-008/`
