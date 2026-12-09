# LT-007 Change landing page title to Employee Leave Tracker: Specification

## Overview
This is a small wording change to the main landing page of the application. The goal is to make the purpose of the application clearer to all employees and managers by changing the main heading from "Leave Tracker" to "Employee Leave Tracker".

## Requirement
Update the main heading text on the application's landing page to read "Employee Leave Tracker" instead of "Leave Tracker", while leaving the browser tab title and other views (such as the manager view) unchanged.

## Glossary
None.

## User stories
- **US1 (P1)**: As an employee or manager, I want the landing page to clearly say "Employee Leave Tracker", so that I immediately understand the purpose of the application. Proven by AC1.

## Scope
- Updating the main text heading on the landing page.

## Acceptance criteria
- AC1 (stated): Given a user navigates to the landing page, when the page loads, then the main heading text displayed on the page must be exactly "Employee Leave Tracker".
- AC2 (derived): Given a user navigates to the landing page, when the page loads, then the browser tab title must remain unchanged.
- AC3 (derived): Given a user navigates to a view other than the landing page (e.g., manager view), then the headings on those views must remain unchanged.

## Edge cases
None.

## Success criteria
- The landing page clearly identifies itself as the "Employee Leave Tracker".

## Out of scope
- Changing the title in the browser tab.
- Changing headings or text on any view other than the landing page (e.g., manager view).

## Dependencies
- LT-003: Provides the frontend employee view (landing page). Matches front matter: yes.

## Open questions
None.
