# LT-006 Public holidays and counting working days: Specification

## Overview
Today public holidays are treated like ordinary days. People can ask for leave on a day the office is closed anyway, and the number
of days on a request counts weekends and holidays, so it doesn't show the leave really taken. This change adds one shared list of
public holidays, kept by managers and visible to everyone. It also makes the day count, the 10-day limit and the "only a weekend" rule
use **working days**. Employees, managers and HR all benefit from counts that match the real leave taken.

## Requirement
1. The system keeps one list of public holidays for everyone. Each holiday has a date and a name, for example
   "2026-12-25, Christmas Day".
2. Any manager can add a holiday, change its date or name, or remove it. This is done on the manager page. Employees who are not
   managers cannot change the list.
3. Anyone can see the upcoming holidays in a short "Upcoming public holidays" section on the employee page, soonest first.
   Holidays that are already past are not shown.
4. The number of days on a request counts only **working days**: days in the request that are neither a weekend nor a public holiday.
   This one number is shown, labelled "days", in the employee's "My requests" list, in the manager's list of pending requests, and in
   the confirmation after asking.
5. When someone asks for leave:
   - A request whose days are all weekends or public holidays isn't allowed. This extends LT-005 rule 5 ("only a weekend").
   - A request can be at most 10 working days. This replaces LT-005 rule 3, which counted 10 calendar days.
   - All other LT-005 rules stay as they are: not in the past (sick leave up to 7 days late), last day not before first day,
     no overlap unless the other request was rejected, and a reason of at most 500 characters.
6. Existing requests don't change when a holiday is added, changed or removed. Each request keeps the number of days it had when it
   was made, and the rules are checked only when someone asks for leave.
7. Rules for the list itself: two holidays can't be on the same date, every holiday must have a name, and a holiday can't be added
   with a date in the past.

## Glossary
- **Public holiday**: a date in the shared holiday list. There is one list for the whole company, not one per team or office.
- **Weekend**: Saturday and Sunday (as in LT-005).
- **Working day**: a day that is not a weekend day and not a public holiday.
- **Days (on a request)**: the number of working days from the first to the last day, both included, counted with the holiday list
  **as it was when the request was made**. It replaces the calendar-day "days covered" from LT-002 for new requests. Examples:
  2026-12-24 (Thu) to 2026-12-28 (Mon), with 2026-12-25 a holiday, is 2 days. A Monday-to-Friday week with no holiday is 5 days.
- **Only weekends or holidays**: every day from the first to the last day is a Saturday, a Sunday or a public holiday. The request
  would have 0 working days.
- **Upcoming holiday**: a holiday whose date is today or later. "Today" is the same date the LT-005 rules use (LT-005 Q1).
- **In the past (for a holiday)**: a date before today. A holiday dated today is not in the past.
- **Manager**: an employee marked as a manager (LT-001). Any manager may change the holiday list, whatever their team.
- **Anyone**: every person using the app, whoever they picked as "who are you", or nobody yet.

## Scope
- Keeping a list of public holidays (date and name), with no two holidays on the same date.
- Managers adding, changing (date or name) and removing holidays from a section on the manager page.
- Refusing list changes from someone who is not a manager, and refusing a missing name, a past date or a date already in the list,
  each with a plain-words message.
- An "Upcoming public holidays" section on the employee page: today and later, soonest first, past ones hidden.
- Counting the days of a request as working days, and showing that one number labelled "days" on both screens and in the
  confirmation after asking.
- Fixing each request's number of days when it is made, so later changes to the list don't change it.
- Extending the "only a weekend" rule to "only weekends or public holidays".
- Changing the 10-day limit from calendar days to working days.
- Keeping the demo data loadable on any day.

## Acceptance criteria
- AC1 (stated): Given today is 2026-12-01 and Maya is a manager, when she adds the holiday 2026-12-25 "Christmas Day" on the manager
  page, then it is kept, it shows in the holiday list on the manager page, and anyone opening the employee page sees it under
  "Upcoming public holidays".
- AC2 (stated): Given 2026-12-25 "Christmas Day" is in the list, when Maya changes its name to "Christmas" or its date to 2026-12-24,
  then the change is kept and shown on both pages. When she removes it, then it disappears from both pages.
- AC3 (derived): Given Alex is not a manager, when he tries to add, change or remove a holiday, then it is refused with a message
  saying only managers can change the holiday list, and the list is unchanged. The employee page offers him no way to change the list.
- AC4 (stated): Given 2026-12-25 is already a holiday, when a manager adds another holiday on 2026-12-25, or changes another holiday's
  date to 2026-12-25, then it is refused with a message saying that date is already a holiday (naming it), and nothing changes.
- AC5 (stated): Given today is 2026-12-01, when a manager adds a holiday with no name (or only spaces), then it is refused with a message
  saying a holiday needs a name. When a manager adds a holiday dated 2026-11-30, then it is refused with a message saying a holiday
  can't be added in the past. A holiday dated 2026-12-01 (today) is accepted.
- AC6 (stated): Given today is 2026-12-10 and the list has holidays on 2026-12-09, 2026-12-10, 2026-12-31 and 2026-12-25, when anyone
  opens the employee page, then "Upcoming public holidays" shows 2026-12-10, 2026-12-25 and 2026-12-31 in that order, each with its
  name, and does not show 2026-12-09. When there are no upcoming holidays, then the section says so in words.
- AC7 (stated): Given 2026-12-25 (Friday) is a holiday, when Alex asks for leave from 2026-12-24 (Thursday) to 2026-12-28 (Monday),
  then it is accepted, and the confirmation, his "My requests" list and Maya's list of pending requests all show it as 2 days.
  A request from 2026-12-14 (Monday) to 2026-12-18 (Friday) shows 5 days.
- AC8 (stated): Given 2026-12-25 (Friday) is a holiday, when Alex asks for 2026-12-25 only, or 2026-12-25 to 2026-12-27 (Friday to
  Sunday), then it is refused with a message saying a request that falls only on weekends or public holidays isn't allowed, and nothing
  is kept. A request for a Saturday only, or a Saturday and Sunday, is still refused in the same way.
- AC9 (stated): Given no holidays in December 2026, when Alex asks for 2026-12-07 to 2026-12-18 (10 working days, 12 calendar days),
  then it is accepted. When he asks for 2026-12-07 to 2026-12-21 (11 working days), then it is refused with a message saying a request
  can be at most 10 working days, and how many working days this one has. Given 2026-12-25 is a holiday, 2026-12-14 to 2026-12-28
  (10 working days) is accepted.
- AC10 (stated): Given Alex has a request for 2026-12-24 to 2026-12-28 made before any holiday was added (3 days), when a manager then
  adds 2026-12-25 as a holiday, then the request still shows 3 days and keeps its state. Given a request made while 2026-12-25 was a
  holiday (2 days), when the holiday is removed, then the request still shows 2 days. Pending requests stay decidable either way.
- AC11 (stated): Given holidays exist, when Alex asks for leave, then the other LT-005 rules work as before. Leave can't start in the
  past (sick leave up to 7 calendar days late). The last day can't be before the first day. The reason is at most 500 characters.
  No overlap with his own pending or approved request, where sharing any calendar day counts, including a weekend day or a holiday.
  When several rules are broken, all their messages are shown together beside the form, as in LT-005.
- AC12 (derived): Given the app is started on any day, then the demo data (the four people and their example requests) is created
  without errors, and restarting still does not duplicate it.

## Out of scope
- Holidays that repeat every year automatically. Each year's holidays are added one by one.
- Different holidays for different countries, offices or teams.
- Half-day holidays.
- Loading a list of holidays from a file.
- Telling people when a holiday is added, changed or removed.
- Leave balances or allowances.
- Recounting or re-checking existing requests when the holiday list changes (rule 6).
- Changing the sick-leave grace period or the overlap rule to working days. Both stay in calendar days (see Q8).
- Asking managers to confirm before removing a holiday (see Q11).
- Blocking holiday dates in the employee page's date picker. As in LT-005, the system's check and message decide.

## Dependencies
- LT-005: the HR rules this changes (rules 3 and 5) and keeps (rules 1, 2, 4, 6), the "today" date and the way messages appear beside
  the form. Matches front matter: yes.
- LT-002: "days covered" on every request, which this replaces with working days for new requests. Reached through LT-005.
- LT-003: the employee page that gets the "Upcoming public holidays" section and shows "days". Reached through LT-005.
- LT-004: the manager page that gets the holiday list section and shows "days". Reached through LT-005.
- LT-001: managers (who may change the list) and the demo data (AC12). Reached through LT-005.

## Open questions
- Q1: Requests made before this change were counted in calendar days. Do they keep those numbers, or are they recounted once in working
  days? **Assumption:** they are recounted once, when this change is first started, using weekends only, because no holidays exist yet.
  After that every request keeps its number (rule 6). Otherwise old and new requests on the same screen would mean different things by
  "days". HR should confirm. (From the requirement's "Still to decide".)
- Q2: Can a manager change or remove a holiday that is already in the past? **Assumption:** yes, they can remove it or rename it, which
  does no harm because requests keep their numbers. A holiday's date can't be changed to a date in the past, which is the same rule as
  adding. (From the requirement's "Still to decide".)
- Q3: If a holiday is removed, existing requests keep their lower number of days. Is that acceptable to HR? **Assumption:** yes, as
  rule 6 says. HR should confirm. (From the requirement's "Still to decide".)
- Q4: Rules 7 (no two holidays on the same date, a name is required, no adding in the past) were marked "suggested" and are not
  confirmed. **Assumption:** all three apply (AC4, AC5).
- Q5: Is the 10-day limit counted with the holiday list as it is when asking? **Assumption:** yes. Both the limit and the "only weekends
  or holidays" rule use the list at the moment of asking, the same number the request then keeps.
- Q6: Can a holiday be on a Saturday or Sunday? **Assumption:** yes, it can be added and is listed. It is not counted twice: a weekend
  day is never a working day, whether or not it is a holiday.
- Q7: Is there a limit on a holiday's name length? The requirement gives none. **Assumption:** the same 500-character limit as other
  text in the app, and the name is trimmed. A product owner may want something shorter.
- Q8: Do the sick-leave grace period ("up to 7 days after the fact") and the overlap rule change to working days? The requirement says
  the other LT-005 rules stay as they are. **Assumption:** no, both stay in calendar days (AC11).
- Q9: "A short section": should the employee page show only the next few holidays? The requirement gives no number. **Assumption:** it
  shows every upcoming holiday, because the list is small.
- Q10: Should the manager page's holiday list also hide past holidays? **Assumption:** no. The manager list shows every holiday,
  soonest first, so a past one can still be renamed or removed (Q2).
- Q11: Should removing a holiday ask "are you sure?" first? **Assumption:** no. Removing happens straight away with a short
  confirmation message, the same way decisions do on the manager page (LT-004).
- Q12: Should the demo data include some public holidays? **Assumption:** no. The demo starts with an empty list so managers can
  show adding holidays. The example requests still load on any day (AC12).
- Q13: Does "anyone can see" require picking "who are you" first? **Assumption:** no. The section shows even before someone is picked.
- Q14: What exactly should the new messages say? **Assumption:** these wordings (the dates are examples):
  - "A request that falls only on weekends or public holidays isn't allowed. 2026-12-25 to 2026-12-27 has no working days."
  - "A request can be at most 10 working days long. This one has 11 working days (2026-12-07 to 2026-12-21)."
  - "Only managers can change the list of public holidays."
  - "2026-12-25 is already a public holiday (Christmas Day)."
  - "A public holiday needs a name."
  - "A public holiday can't be added in the past. 2026-11-30 is before today (2026-12-01)."
