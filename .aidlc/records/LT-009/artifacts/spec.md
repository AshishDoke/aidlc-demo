# LT-009 Say "company public holiday" instead of "public holiday": Specification

## Overview
The app calls the days in the shared holiday list "public holidays". The product owner wants them called "company public holidays". This is a wording change for everyone who uses the app. Nothing about how holidays or leave work changes.

## Requirement
Wherever a person sees the words "public holiday" or "public holidays" in the app (the employee page, the manager page and every message), they see "company public holiday" or "company public holidays" instead. Capital letters follow today's usage: a capital only at the start of a heading or sentence. Text that says only "holiday" stays as it is.

## Glossary
- **Company public holiday**: a day in the shared holiday list that managers keep (LT-006). Only the name is new; it is the same list with the same rules.
- **Message**: any text the app shows to say that something was refused, was not found or could not be loaded.
- **See**: read on screen or hear through a screen reader.

## User stories
- **US1 (P1)**: As an employee or manager, I want the app to say "company public holiday", so that the wording is what the product owner asked for and is the same everywhere. Proven by AC1, AC2, AC3, AC4, AC5.

## Scope
- The upcoming holidays section on the employee page.
- The holiday section on the manager page, including the table description read by screen readers.
- Every message that mentions public holidays.

## Acceptance criteria
- AC1 (stated): Given anyone opens the employee page, then the holiday section is headed "Upcoming company public holidays", and its text when there are none is "There are no upcoming company public holidays."
- AC2 (stated): Given a manager opens the manager page, then the holiday section is headed "Company public holidays", its text when the list is empty is "There are no company public holidays yet. Add one below.", and the form is titled "Add a company public holiday", both when the page opens and when the form goes back to adding after a change. The table description for screen readers is "All company public holidays, soonest first".
- AC3 (stated): Given a change to the holiday list is refused, then the message says "company public holiday" where it said "public holiday":
  - no name: "A company public holiday needs a name."
  - date already used: "2026-12-25 is already a company public holiday (Christmas Day)."
  - date in the past: "A company public holiday can't be added in the past. …" or "A company public holiday can't be moved in the past. …"
  - not a manager: "Only managers can change the list of company public holidays."
  - holiday not found: "No company public holiday with id 999."
- AC4 (stated): Given a leave request covers only weekends or holidays, when it is sent, then it is refused with "A request that falls only on weekends or company public holidays isn't allowed.", followed by the same detail as today.
- AC5 (derived): Given the holiday list can't be loaded on either page, then the message starts "The company public holidays could not be loaded." No text shown to people anywhere in the app still says "public holiday" without "company" in front.

## Edge cases
- Heading that starts with the words: "Company public holidays", with only the first letter a capital. Covered by AC2.
- Form title after changing or cancelling a change to a holiday: covered by AC2.
- Text that says only "holiday", such as the "Add holiday" button: unchanged. See Out of scope.

## Success criteria
- A person using the app never sees "public holiday" without "company" in front of it.

## Out of scope
- Text that says only "holiday", without "public".
- The names of the holidays themselves, for example "Christmas Day".
- The wording of earlier requirements, such as LT-006.
- How holidays are kept, who may change them, and how days are counted.

## Dependencies
- LT-006: the holiday list, its two page sections and its messages. Matches front matter: yes

## Open questions
None

## Clarifications
Answered by the requester while the requirement was being written:
- Q: Where should the wording change? → A: In all places: both pages and the messages (affects AC1–AC5)
- Q: Should every word have a capital ("Company Public Holiday")? → A: No, match the capitals used today (affects AC1–AC5)
