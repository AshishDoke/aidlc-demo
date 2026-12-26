# LT-009: Say "company public holiday" instead of "public holiday"

## Summary
The app now says "company public holiday" everywhere people used to see "public holiday": on the employee page, on the manager page and in every message. Only the wording changes. Holiday rules, day counting, addresses and stored data stay the same.

## Changes
- **Database:** none.
- **API:** new wording in six messages (five about the holiday list, one about leave requests that cover only weekends or holidays). Anything that matches the old message text exactly needs updating.
- **UI:** headings, empty-list texts, the "Add a company public holiday" form title, the table description for screen readers, and the "could not be loaded" messages.
- **Tests:** existing tests expect the new wording. Two added: the manager page wording, and a check that no page or script says "public holiday" without "company".

Code names such as `PublicHolidayService` are deliberately unchanged, because people using the app never see them.

## Acceptance criteria
- [x] AC1: employee page heading and empty text (EmployeePageTests.Page_has_upcoming_public_holidays_card)
- [x] AC2: manager page heading, empty text, form title and table description (ManagerPageTests.Holiday_card_says_company_public_holiday)
- [x] AC3: messages when a change to the holiday list is refused (HolidayApiTests)
- [x] AC4: message when a request covers only weekends or holidays (WorkingDaysApiTests, LeaveRulesApiTests)
- [x] AC5: "could not be loaded" messages, and no old wording left (EmployeePageTests.No_page_or_script_says_public_holiday_without_company)

## Testing
- Automated: `dotnet test app/LeaveTracker.sln`, 213 passed, 0 failed, 0 skipped. Built into a temporary folder because a running copy of the app had locked the normal build folder.
- Manual (not done by the AI; the pages were not opened in a browser during the run):
  1. Restart the app and open the employee page. The heading is "Upcoming company public holidays".
  2. On the manager page, pick a manager, choose Change on a holiday, then Cancel. The form title goes back to "Add a company public holiday".

## AI disclosure
| Stage | Performed by |
|---|---|
| ANALYZE, PLAN, IMPLEMENT, TEST, REVIEW, MR | ai:claude-code (Claude Opus 5.6) |

Route: quick, set in the requirement. Not rerouted.

| Gate | Approved by | When |
|---|---|---|
| G3 | Ashish Doke | 2026-12-26 15:07 UTC |

Generated with AIDLC on the quick route. All gates on this route approved by humans. AI did not merge.
Full trace: `.aidlc/records/LT-009/`

🤖 Generated with [Claude Code](https://claude.com/claude-code)
