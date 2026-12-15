# LT-008 Employees can cancel pending leave requests: Specification

## Overview
This feature allows employees to cancel their own pending leave requests directly in the system. This makes the process self-service, removes the need for manager intervention for simple changes, and ensures leave balances are updated automatically.

## Requirement
An employee can cancel a leave request they have submitted, provided it is still in the "pending" state and its start date is not in the past. When cancelled, the request's status changes to "Cancelled" and it remains visible in the employee's leave history. The leave duration of the cancelled request is returned to the employee's available leave balance.

## Glossary
- **Pending leave:** A leave request that has been submitted but not yet approved or rejected by a manager.
- **Cancelled leave:** A leave request that was pending and has been cancelled by the employee.

## User stories
- **US1 (P1)**: As an employee, I want to cancel a pending leave request, so that I can correct a mistake or change my plans without waiting for a manager to reject it. Proven by AC1, AC2, AC3, AC4, AC5.

## Scope
- Employees can cancel their own pending leave requests.
- The cancelled leave request is shown with a "Cancelled" status.
- The leave duration is returned to the employee's leave balance.

## Acceptance criteria
- AC1 (stated): Given an employee has a pending leave request with a start date in the future, when they cancel the request, then the request's status changes to "Cancelled".
- AC2 (derived): Given an employee successfully cancels a pending leave request, when their balance is checked, then the number of days for that leave request has been added back to their leave balance.
- AC3 (stated): Given an employee has a pending leave request with a start date in the past, when they attempt to cancel it, then the cancellation fails with a clear error message.
- AC4 (stated): Given an employee has an approved leave request, when they attempt to cancel it, then the cancellation fails with a clear error message.
- AC5 (derived): Given an employee attempts to cancel a leave request belonging to another employee, when the action is attempted, then the cancellation fails with an error indicating they are not authorized.

## Edge cases
- Cancelling a request that has already been approved: covered by AC4.
- Cancelling a request whose start date is in the past: covered by AC3.

## Success criteria
- An employee can manage their own pending leave requests without needing to contact a manager.

## Out of scope
- Managers are not notified of cancellations.
- Cancelling of approved or rejected leave requests is not possible.

## Dependencies
- LT-003: The employee view, where the cancel button will be added.
- LT-005: The business rules for leave validation and balances, which will be updated.
- Matches front matter: yes.

## Open questions
None.

## Clarifications
- Q: When an employee cancels a leave request, what should happen to the leave that was deducted from their balance? Should it be returned? → A: Yes, the leave should be returned to the employee's balance. (affects AC2)
- Q: Can approved leaves be cancelled? → A: No, only pending leaves can be cancelled. (affects AC4)
