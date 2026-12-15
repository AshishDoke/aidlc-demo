# LT-008 Employees can cancel pending leave requests: Plan

## Affected files
| Path | Change | Why |
|---|---|---|
| `app/src/LeaveTracker.Api/Endpoints/MyRequestsEndpoints.cs` | modify | Add a new endpoint to cancel a leave request. |
| `app/src/LeaveTracker.Api/Services/LeaveRequestService.cs` | modify | Add a new method to cancel a leave request and restore the leave balance. |
| `app/src/LeaveTracker.Api/wwwroot/js/employee.js` | modify | Add a cancel button and the corresponding fetch call to the employee view. |
| `app/tests/LeaveTracker.Tests/CancelRequestTests.cs` | create | Add tests for the new cancel functionality. |
| `app/src/LeaveTracker.Api/Data/LeaveStatus.cs` | modify | Add `Cancelled` to the `LeaveStatus` enum. |
| `app/src/LeaveTracker.Api/Data/Employee.cs` | modify | Add `LeaveBalance` to the `Employee` entity. |

## Tasks
### US1 (P1): Employees can cancel pending leave requests
- **T1**: Backend changes (covers AC1, AC2, AC3, AC4, AC5)
  - [ ] Add a `Cancel` method to `LeaveRequestService` that takes a leave request ID and an employee ID.
  - [ ] The service method should check that the request exists, belongs to the employee, is in the pending state, and its start date is in the future.
  - [ ] If the checks pass, the method should change the request's status to `Cancelled` and add the leave duration back to the employee's balance.
  - [ ] Add a new endpoint `DELETE /api/my/requests/{id}` that calls the service method.
- **T2**: Frontend changes (covers AC1)
  - [ ] In `employee.js`, add a "Cancel" button to each pending leave request in the list.
  - [ ] When the cancel button is clicked, call the new `DELETE` endpoint.
  - [ ] On success, update the request's status to "Cancelled" in the UI.
- **T3**: Testing (covers AC1, AC2, AC3, AC4, AC5)
  - [ ] Create a new test file `CancelRequestTests.cs`.
  - [ ] Add a test for successfully cancelling a pending leave request.
  - [ ] Add a test to verify that the leave balance is restored after cancellation.
  - [ ] Add a test to verify that a request with a past start date cannot be cancelled.
  - [ ] Add a test to verify that an approved request cannot be cancelled.
  - [ ] Add a test to verify that an employee cannot cancel another employee's request.
- **T4**: Data model changes (covers AC2)
  - [ ] Add `Cancelled` to the `LeaveStatus` enum.
  - [ ] Add `LeaveBalance` to the `Employee` entity.

## Plan data
```aidlc-plan
{
  "tasks": [
    {"id": "T1", "title": "Backend changes", "covers": ["AC1", "AC2", "AC3", "AC4", "AC5"]},
    {"id": "T2", "title": "Frontend changes", "covers": ["AC1"]},
    {"id": "T3", "title": "Testing", "covers": ["AC1", "AC2", "AC3", "AC4", "AC5"]},
    {"id": "T4", "title": "Data model changes", "covers": ["AC2"]}
  ],
  "allowed_files": [
    "app/src/LeaveTracker.Api/Endpoints/MyRequestsEndpoints.cs",
    "app/src/LeaveTracker.Api/Services/LeaveRequestService.cs",
    "app/src/LeaveTracker.Api/wwwroot/js/employee.js",
    "app/tests/LeaveTracker.Tests/CancelRequestTests.cs",
    "app/src/LeaveTracker.Api/Data/LeaveStatus.cs",
    "app/src/LeaveTracker.Api/Data/Employee.cs"
  ],
  "test_command": "dotnet test app/LeaveTracker.sln"
}
```

