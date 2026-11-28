# LT-005 Leave rules from HR: Specification

## Overview
The leave process works end to end (LT-002 to LT-004), but people can still ask for leave that makes no sense: in the past, far too long,
on top of another request, or only on a weekend. HR wants a fixed set of rules checked on every new leave request. When a rule is
broken, the employee sees a clear message on the employee screen, beside the form, saying which rule it is. Managers then only get
requests that already follow HR's rules.

## Requirement
Whenever someone asks for leave, all of the following rules are checked. If any is broken, the request is not kept, and the person is
told which rule was broken, in plain words, next to the form on the employee screen.
1. **Not in the past.** The first day can't be before today. Sick leave is the exception: its first day can be up to 7 days before today.
2. **Last day not before first day.** (Already checked since LT-001; kept and shown the same way.)
3. **At most 10 days.** One request can't cover more than 10 days. Exactly 10 is allowed, 11 is not.
4. **No overlap.** A new request can't share any day with another request of the same person, unless that other request was rejected.
   Sharing even one day counts as overlapping.
5. **Not only a weekend.** A request whose days are all Saturdays or Sundays is not allowed.
6. **Reason at most 500 characters.** The reason stays optional. (Already checked since LT-001; kept and shown the same way.)

## Glossary
- **Today**: the current calendar date of the leave tracker (see Q1). "In the past" means a first day before today. Today itself is not
  in the past.
- **Days (for the 10-day limit)**: the "days covered" from LT-002: calendar days from first to last day, both included. Weekends count
  (see Q3).
- **Overlap**: two requests overlap when at least one calendar day lies within both, both ends included. 14–16 Dec and 16–18 Dec overlap.
  14–16 Dec and 17–18 Dec do not.
- **Another request of the same person**: any existing request of that employee in the state pending or approved. Rejected requests
  are ignored for overlaps (see Q4).
- **Weekend**: Saturday and Sunday.
- **Only a weekend**: every day from the first to the last day is a Saturday or Sunday (for example a single Saturday, or Saturday–Sunday).
  A request that includes at least one weekday is fine, even if it also includes weekend days.
- **Sick-leave grace period**: 7 days. A sick request may start on any day from today minus 7 days onward. 8 or more days ago is refused.
- **Which rule it is**: the message names the rule in words (for example "Leave can't be longer than 10 days.") and the values involved.

## Scope
- Checking rules 1, 3, 4 and 5 (new) and rules 2 and 6 (existing) on every new leave request, through the same "ask for leave"
  behaviour the employee page uses.
- Plain-words messages for each rule, shown beside the relevant field on the employee screen, using the existing message display from
  LT-003.
- Reporting every broken rule at once, rather than only the first.
- Keeping the demo data loadable on any day (see Q6).
- Carried over from the LT-004 review (accepted known issue 1): on the manager page, Approve or Reject on another row is ignored while a
  decision is being sent, so its result is never lost on screen (see Q8).

## Acceptance criteria
- AC1 (stated): Given today is 2026-12-10, when Alex asks for annual leave with first day 2026-12-09, then it is refused with a message
  saying leave can't start in the past, and nothing is kept. When the first day is 2026-12-10 (today), then it is accepted.
- AC2 (stated): Given today is 2026-12-10, when Alex asks for sick leave starting 2026-12-07 (3 days ago) or 2026-12-03 (exactly 7 days
  ago), then it is accepted. When it starts 2026-12-02 (8 days ago), then it is refused with a message saying sick leave can be entered
  at most 7 days after the fact. Unpaid and annual leave get no grace period.
- AC3 (stated): Given Alex asks for leave whose last day is before its first day, then it is refused with the existing message ("The last
  day … is before the first day …"), shown beside the last-day field, as in LT-003.
- AC4 (stated): Given Alex asks for leave from 2026-12-14 to 2026-12-23 (10 days), then it is accepted. When he asks from 2026-12-14 to
  2026-12-24 (11 days), then it is refused with a message saying a request can be at most 10 days long, and how many days this one has.
- AC5 (stated): Given Alex has a pending or approved request for 2026-12-14 to 2026-12-16, when he asks for 2026-12-16 to 2026-12-18
  (sharing one day), then it is refused with a message saying it overlaps his existing request, naming its dates and state. When he asks
  for 2026-12-17 to 2026-12-18, then it is accepted.
- AC6 (stated): Given Alex's request for 2026-12-14 to 2026-12-16 was rejected, when he asks again for 2026-12-14 to 2026-12-16, then it
  is accepted.
- AC7 (derived): Given Priya has a request for 2026-12-14 to 2026-12-16, when Alex asks for the same days, then it is accepted. Overlaps
  only count between requests of the same person.
- AC8 (stated): Given 2026-12-19 is a Saturday, when Alex asks for leave on 2026-12-19 only, or 2026-12-19 to 2026-12-20, then it is
  refused with a message saying a request that falls only on a weekend is not allowed. When he asks for 2026-12-18 (Friday) to 2026-12-21
  (Monday), then it is accepted.
- AC9 (stated): Given Alex gives a reason longer than 500 characters, then it is refused with the existing message saying the reason can be
  at most 500 characters. An empty reason is still allowed.
- AC10 (stated): Given a request breaks a rule, when Alex sends it from the employee page, then the message saying which rule it is
  appears next to the form, beside the field it concerns (first day for the past and weekend rules, last day for the length rule, and the
  form summary for overlaps), and nothing is added to "My requests". Given a request breaks several rules at once (for example 12 days
  long and starting in the past), then all of their messages are shown together.
- AC11 (derived): Given the app is started on any day of the week, then the demo data (the four people and their example requests) is
  created without errors, and restarting still does not duplicate it.
- AC12 (derived, carried over from the LT-004 review): Given Maya is sending an approval on the manager page, when she chooses Approve or
  Reject on another row before it finishes, then nothing happens on that other row. When the first decision completes, its row disappears
  and its confirmation is shown.

## Out of scope
- Public holidays (stated). They are treated like ordinary days.
- Changing how "days covered" is counted or shown. It stays calendar days (see Q3).
- Re-checking existing requests that already break the new rules (for example old seeded or test data). Rules apply when asking.
- Checking the rules again when a manager approves. A pending request that was valid when asked stays decidable.
- Leave balances or allowances, and limits per year.
- Overlaps between different people (for example team coverage).
- Cancelling or editing a request (still not built).
- A different time zone per employee.
- Repeating these rules in the browser before sending (see Q7).

## Dependencies
- LT-002: asking for leave (self only), days covered, plain-words refusals with a field name, and the API conventions for refusals.
  Matches front matter: not listed directly, but reached through LT-003/LT-004.
- LT-003: the employee page that shows refusal messages beside the field the system names, or in the summary. Matches front matter: yes.
- LT-004: the manager page (for AC12, the carried-over fix). Matches front matter: yes.
- LT-001 (via LT-002): the demo data, which must still load (AC11).

## Open questions
- Q1: What is "today": the server's local date or UTC? **Assumption:** the server's local calendar date. The demo runs on one machine in
  one office, so it is the date people see on their own clock. Tests fix the date to make the rules checkable.
- Q2: Does "can't ask for leave in the past" mean the first day, or any day? Is today allowed? **Assumption:** the first day must be today
  or later (for sick leave, today minus 7 or later). Starting today is allowed. "7 days after the fact" means the first day can be up to
  and including exactly 7 days ago. 8 days ago is refused (from the examples: 3 is fine, 8 is not).
- Q3: Are the "10 days" calendar days or working days? **Assumption:** calendar days, the same "days covered" number every screen already
  shows, so the limit matches what people see. A Monday-to-Friday-next-week request (12 calendar days) is therefore refused, even though
  it has only 10 working days. LT-002 Q4 expected this question here. HR should confirm.
- Q4: "Unless the earlier one was rejected": is "earlier" the one asked for first, or the one with earlier dates? **Assumption:** it means
  the existing request, whatever its dates. A rejected existing request never blocks a new one. Pending and approved ones always do.
- Q5: When several rules are broken, show all or only the first? **Assumption:** all at once, so the person can fix everything in one go
  (the system already collects several messages). The overlap check runs only when the dates themselves are valid.
- Q6: The demo data creates example requests relative to the day the app is first started. Some could land only on a weekend, or in the
  past. Must the demo data follow the new rules? **Assumption:** the demo data must always load (AC11), and its example requests should
  follow the rules when they are created. Sick leave from 7 days ago is within the grace period. Single days are moved to the next
  weekday if needed. The exact dates are a design decision.
- Q7: Should the employee page also stop obviously broken requests before sending (for example limiting the date picker)?
  **Assumption:** no. As in LT-003, the system's check and message are the deciding ones, and the page only shows them.
- Q8: Is the LT-004 review's known issue (a decision's result lost on screen when another row is opened while sending) part of LT-005?
  The requirement does not mention it. **Assumption:** yes, as a small carried-over fix, the same way LT-002 carried over an LT-001 review
  item. The human can remove it at G1.
- Q9: Do the rules apply to requests created outside the employee page, such as the demo data, or tests that create data directly?
  **Assumption:** every request made through "ask for leave" is checked. The demo data follows the rules by choosing valid dates
  (Q6), not by skipping the checks.
- Q10: What exactly should each message say? **Assumption:** these wordings (the dates are examples):
  - "Leave can't start in the past. The first day (2026-12-09) is before today (2026-12-10)."
  - "Sick leave can be entered at most 7 days after the fact. The first day (2026-12-02) is 8 days ago."
  - "A request can be at most 10 days long. This one is 11 days (2026-12-14 to 2026-12-24)."
  - "This request overlaps your pending request for 2026-12-14 to 2026-12-16. Requests can't overlap unless the earlier one was rejected."
  - "A request that falls only on a weekend isn't allowed. 2026-12-19 to 2026-12-20 is a Saturday and Sunday."
