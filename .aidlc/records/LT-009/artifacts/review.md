# LT-009 Say "company public holiday" instead of "public holiday": AI review

## Summary
- Both pages now say "company public holiday(s)" in headings, empty texts, the form title and the table description for screen readers.
- All six server messages that mentioned public holidays use the new wording. Logic, addresses, stored data and code names are unchanged.
- Two tests added. Existing tests updated to the new wording, with every check kept.
- Route: quick (gates on this route: G3)

## Acceptance criteria verification
| AC | Met? | Evidence |
|---|---|---|
| AC1 | Yes | `index.html`; EmployeePageTests.Page_has_upcoming_public_holidays_card |
| AC2 | Yes | `manager.html`, `holidays.js`; ManagerPageTests.Holiday_card_says_company_public_holiday |
| AC3 | Yes | `PublicHolidayService.cs`; HolidayApiTests, one or more tests for each of the five messages |
| AC4 | Yes | `LeaveRequestService.cs`; WorkingDaysApiTests.Request_only_on_holidays_and_weekends_is_refused, LeaveRulesApiTests.Weekend_only_request_is_refused |
| AC5 | Yes | `holidays.js`; EmployeePageTests.No_page_or_script_says_public_holiday_without_company, plus a text search of the server code |

## Consistency and principles
- Consistency findings (CRITICAL/HIGH): None
- Coverage: 5/5 ACs planned · 5/5 committed · 5/5 in test report
- Approach: direct text replacement, the simplest one that fits. It stays within the quick route: no new rules, roles or data.

| Principle | Result | Note |
|---|---|---|
| P1 Tests prove behaviour | pass | 213 tests pass, none skipped or weakened |
| P2 The API enforces the rules | pass | Rules untouched |
| P3 Smallest change that works | pass | Only text, the comments that quote it, and tests |
| P4 No new dependencies | pass | None added |
| P5 Security and data | pass | No change to input handling or identity |
| P6 Clear and accessible | pass | Screen-reader table description updated too |
| P7 Consistency with what exists | pass | Same structure and conventions |

## Code quality
- The "only managers" test used to compare the message with the code's own constant. It now checks the literal text, so it can catch a wording mistake.
- LOW: code names (`PublicHoliday`, `PublicHolidayService`) and server code comments still say "public holiday". This is deliberate, because people using the app never see them.
- LOW: the check for leftover wording reads the page and script files, including their comments. A future comment that says "public holiday" there will fail that test.
- LOW: the page tests check the text in the files, not a real browser. The pages were not opened in a browser during this run; the test report has a short manual check.

## Security
- No findings. Only fixed text changed. Holiday names are still shown as plain text, never as markup.

## Guardrail report
- Files changed: 10 · Lines changed: 112 · Violations: 0 · Route limits: 15 files / 1000 lines
- The tests, including the engine's own run, were built into a temporary folder because a running copy of the app had locked the normal build folder. The test command, code and tests were unchanged. This is noted in the audit log.

## Recommendation
**APPROVE**: every acceptance criterion is met and tested, and the change is wording only.
