<!-- AIDLC intake: verbatim copy. Do not edit. id=LT-006 source=requirements/LT-006.md fetched=2026-11-29T15:31:33Z -->
---
id: LT-006
title: Public holidays and counting working days
depends_on: [LT-005]
priority: medium
owner: product
---
# LT-006 Public holidays and counting working days

## Who
Managers, who keep the list of public holidays. Everyone benefits: employees, managers and HR.

## Problem
Public holidays are treated like ordinary days. People can ask for leave on a day the office is closed anyway,
and the number of days on a request includes weekends and holidays, so it doesn't show the real leave taken.

## What we want
- A list of public holidays. Each holiday has a date and a name, for example "25 December 2026, Christmas Day".
- Any manager can add a holiday to the list.
- Any manager can change or remove a holiday, for example when it was entered by mistake.
- The list is kept on the manager page (suggested).
- Anyone can see the upcoming holidays in a short "Upcoming public holidays" section on the employee page,
  soonest first. Past holidays are not shown.
- The number of days on a request counts only working days. Weekends and public holidays inside the request are left out.
- The employee's "My requests" list and the manager's list both show this one number, labelled "days".

## Rules
1. A request whose days are all weekends or public holidays isn't allowed. This extends the "only a weekend" rule from LT-005.
2. A single request can't be longer than 10 working days. This replaces the 10 calendar days in LT-005.
3. Existing requests don't change when a holiday is added, changed or removed. They keep the number of days they had
   when they were made. The rules apply only to new requests.
4. Two holidays can't be on the same date (suggested).
5. Every holiday must have a name (suggested).
6. A manager can't add a holiday in the past (suggested).
7. All other LT-005 rules stay as they are, for example sick leave up to 7 days after the fact, and no overlapping requests.

## Examples
- 25 December 2026 is a holiday and is a Friday. A request for 25 December only is refused. So is
  25 to 27 December (Friday to Sunday), because every day is a holiday or a weekend (suggested).
- A request for 24 to 28 December 2026 (Thursday to Monday) is allowed and counts as 2 days:
  Thursday 24 and Monday 28.
- Monday 7 to Friday 18 December 2026 is 10 working days and is allowed. Monday 7 to Monday 21 December is
  11 working days and is not allowed (suggested).
- With 25 December as a holiday, Monday 14 to Monday 28 December 2026 is exactly 10 working days and is allowed (suggested).
- A manager adds 25 December 2026 when it's already in the list. It's refused with a message saying
  that date is already a holiday (suggested).
- A request for 24 to 28 December was made before 25 December was added as a holiday. It keeps the number
  of days it had (suggested).

## Not included
- Holidays that repeat every year automatically (suggested).
- Different holidays for different countries or offices (suggested).
- Half-day holidays (suggested).
- Loading a list of holidays from a file (suggested).
- Telling people when a holiday is added, changed or removed (suggested).
- Leave balances or allowances.

## Still to decide
- Requests made before this change were counted in calendar days. Should they keep those numbers, which means
  old and new requests are counted differently, or be recounted once in working days?
- Can a manager change or remove a holiday that is already in the past?
- If a holiday is removed, existing requests keep their number of days. Is HR happy that some requests
  will then show fewer days than were really taken?
- Rules 4 to 6 on the holiday list were suggested and not confirmed.
