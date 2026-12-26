# LT-009 Say "company public holiday" instead of "public holiday": Implementation notes

## Summary
Every text people see that said "public holiday" now says "company public holiday": both pages and all server messages. No behaviour, address, stored data or code name changed. All changed files are in the plan's Affected files.

## Tasks
### T1: Change the wording in the server messages
- Commit: 61a8e0e
- Changes: five messages in `PublicHolidayService.cs` and one in `LeaveRequestService.cs`. Expected text updated in `HolidayApiTests.cs`, `LeaveRulesApiTests.cs` and `WorkingDaysApiTests.cs`.
- Notes: the "only managers" test compared the message with the code's own constant, so it could not notice a wording change. It now checks the literal text.

### T2: Change the wording on the employee and manager pages
- Commit: 215c697
- Changes: `index.html`, `manager.html` and `holidays.js`, including the table description for screen readers and the comments that quote the headings. Employee page test updated. Two tests added: the manager page wording, and a check that no served page or script has "public holiday" without "company" in front.
- Notes: that last check also covers comments in the page and script files. Server code comments still say "public holiday", because nobody using the app sees them.

## Build environment
A copy of the app was running from the normal build folder, which locked its files. The tests were therefore built into a temporary folder outside the repository. The code and tests are the same.
