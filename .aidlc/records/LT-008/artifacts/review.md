# LT-008 Employees can cancel pending leave requests: AI review

## Summary
- Added self-service leave cancellation for employees via `DELETE /api/my/requests/{id}` and an interactive "Cancel" button in the employee UI.
- Implemented cancellation validation and balance restoration in `LeaveRequestService`: verifies employee ownership, pending status, and future start date; transitions status to `Cancelled`; restores working days to `LeaveBalance`.
- Added data model changes (`LeaveStatus.Cancelled` and `Employee.LeaveBalance`) along with database schema migration in `DatabaseUpgrade.cs` to upgrade existing databases on start.
- Route: quick (gates on this route: G3)

## Acceptance criteria verification
| AC | Met? | Evidence |
|---|---|---|
| AC1 | Yes | `LeaveTracker.Tests.CancelRequestTests.Cancel_pending_request_should_succeed`, `employee.js`, `MyRequestsEndpoints.cs` |
| AC2 | Yes | `LeaveTracker.Tests.CancelRequestTests.Cancel_should_restore_leave_balance`, `LeaveRequestService.cs` |
| AC3 | Yes | `LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_request_with_past_start_date`, `LeaveRequestService.cs` |
| AC4 | Yes | `LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_approved_request`, `LeaveRequestService.cs` |
| AC5 | Yes | `LeaveTracker.Tests.CancelRequestTests.Cannot_cancel_another_employees_request`, `LeaveRequestService.cs` |

## Consistency and principles
- Consistency findings (CRITICAL/HIGH): None
- Coverage: 5/5 ACs planned · committed · in test report (from `aidlc.py trace`)

| Principle | Result | Note |
|---|---|---|
| P1. Tests prove behaviour | pass | All 5 ACs covered with automated unit tests; full suite passes (211/211 tests). |
| P2. The API enforces the rules | pass | Ownership, pending status, and future date checks reside in `LeaveRequestService`. |
| P3. Smallest change that works | pass | Changes scoped strictly to cancel endpoint, service logic, UI button, and DB upgrade. |
| P4. No new dependencies without approval | pass | No new runtime dependencies. `Microsoft.EntityFrameworkCore.InMemory` added to test project only. |
| P5. Security and data | pass | Server-side validation via `RuleViolationException` (403/404/409); no secrets or PII. |
| P6. Clear and accessible to everyone | pass | Clear error messages in plain words; UI cancel button is keyboard accessible and status is text-based. |
| P7. Consistency with what exists | pass | Minimal API conventions, standard route naming, and existing `RuleViolationException` pattern followed. |

## Code quality
- Clean endpoint mapping in `MyRequestsEndpoints.cs` adhering to project Minimal API patterns and standard HTTP status mappings (404, 403, 409).
- Business logic centralized in `LeaveRequestService.CancelAsync` with proper entity loading and null-safe balance restoration.
- Idempotent database schema migration in `DatabaseUpgrade.cs` ensuring pre-LT-008 databases receive `LeaveBalance` without crashing existing fixtures or production data.

## Security
- Caller authorization is enforced server-side: an employee can only cancel their own requests (`EmployeeId` verification), throwing `RuleKind.Forbidden` (403) on mismatch.
- State checks prevent cancelling requests that have already started or been decided (`RuleKind.Conflict`, 409).
- No secrets, credentials, or personal data exposed or logged.

## Guardrail report
- Files changed: 9 · Lines changed: 277 · Violations: 0 · Route limits: 15 files / 1000 lines
- Advisory plan scope notes: 3 files outside plan allowed_files (`DatabaseUpgrade.cs`, `DatabaseUpgradeTests.cs`, `LeaveTracker.Tests.csproj`), all documented and verified.

## Recommendation
**APPROVE**: All 5 acceptance criteria are proven with automated tests, code adheres to project principles and architectural conventions, and all guardrails pass without violations. Ready for human review at G3.
