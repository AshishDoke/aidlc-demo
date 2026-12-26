<!-- AIDLC intake: verbatim copy. Do not edit. id=LT-009 source=requirements/LT-009.md fetched=2026-12-26T15:01:38Z -->
---
id: LT-009
title: Say "company public holiday" instead of "public holiday"
depends_on: [LT-006]
profile: quick   # suggested: wording change only, no rule or data changes
priority: medium
owner: product
---
# LT-009 Say "company public holiday" instead of "public holiday"

## Who
Everyone who uses the app: employees and managers.

## Problem
The app says "public holiday". The product owner wants it to say "company public holiday" instead.

## What we want
- Everywhere people see "public holiday" in the app, it says "company public holiday".
- On the employee page, this covers the "Upcoming public holidays" section and its text when there are none.
- On the manager page, this covers the "Public holidays" section, its text when the list is empty,
  and the "Add a public holiday" form title.
- It also covers every message that mentions public holidays, for example when a request or a holiday is refused.

## Rules
1. Capital letters follow the way they are used today: a capital only at the start of a heading or sentence.
2. Only the wording changes. How holidays are kept and how days are counted stay the same.

## Examples
- "Upcoming public holidays" becomes "Upcoming company public holidays".
- "Add a public holiday" becomes "Add a company public holiday".
- "A public holiday needs a name." becomes "A company public holiday needs a name."
- "2026-12-25 is already a public holiday (Christmas Day)." becomes
  "2026-12-25 is already a company public holiday (Christmas Day)."
- Text that says only "holiday", without "public", stays as it is.

## Not included
- Changing the names of the holidays themselves, for example "Christmas Day".
- Changing the wording of earlier requirements, such as LT-006.
