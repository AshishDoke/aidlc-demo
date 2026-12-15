<!-- AIDLC intake: verbatim copy. Do not edit. id=LT-008 source=requirements/LT-008.md fetched=2026-12-15T11:50:11Z -->
---
id: LT-008
title: Employees can cancel pending leave requests
depends_on: [LT-003, LT-005]
profile: quick   # suggested: A small addition to one existing screen, one rule changed, a bug fix
priority: medium
owner: product
---
# LT-008 Employees can cancel pending leave requests

## Who
This is for all employees.

## Problem
Currently, employees are not able to cancel their pending leave requests. If they change their mind, they have to ask a manager to reject it.

## What we want
- Employees should be able to cancel their own leave requests that are in the "pending" state.

## Rules
- A pending leave request cannot be cancelled if its start date is in the past.
- When a leave request is cancelled, its status should change to "Cancelled". It should not be hidden from the employee's view.

## Not included
- Managers will not be notified when an employee cancels a leave request.
