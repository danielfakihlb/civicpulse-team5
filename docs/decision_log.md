# Decision log

Answers from the client contact, Col. Arvind Rathee (Retd.), given in the Team Workspace. They are part of the requirements.

## 8 December 2026: first list of questions

| # | Topic | Decision | Status |
|---|---|---|---|
| 1 | Completion time logged at shift end | Use the recorded completion time. Flag any request completed between 5:45 pm and 6:15 pm. Show breaches both with and without the flagged requests. | Agreed |
| 2 | Working hours | At Palm Court, Silver Oaks, Maple Residency and Green Meadows, P2 and P3 count only 9 am to 6 pm, Monday to Saturday; Sundays excluded. P1 always runs on the clock, around the day. | Agreed. Public holidays pending |
| 3 | Priority | Priority comes from the category, not the priority entered in the files. "LIFT NOT WORKING" is P1. "ELECTRICAL - NO POWER IN FLAT" is P1. "SEEPAGE" is not P1. | Agreed. Full category-to-priority list pending |
| 4 | Emergency response time | Not recorded, so no P1 response time is shown. Report P1 completion only, and say in the statement that response time is not recorded. | Agreed |
| 5 | Time on hold | No status history exists. Show requests whose current status is on hold separately. Do not estimate hold time for other requests. | Agreed |
| 6 | June 2026 file | Its timestamps are in UTC. Add 5 hours 30 minutes to every June timestamp before any time-to-close figure is calculated. Keep the raw values and record the conversion in the run log. | Agreed |
| 7 | Requests past their time and still open at month end | Counts as a breach for that month, on the site's own contract time for its priority (confirmed 1 Jan 2027). | Agreed |
| 8 | Requests with no site | Report as "Unallocated". Leave them out of every site's penalty exposure. Keep the rows, show their count separately in the statement, and never guess a site. | Agreed |
| 9 | Two sites added during the year | Both joined in March 2026. March is a grace month; contract terms apply from April 2026. | Agreed. Site names pending |
| 10 | Same request from app and phone | Keep the earliest opening time; set the others aside with a reason code, never silently removed (confirmed 1 Jan 2027). | Agreed |
| 11 | Dates | Delivery date is 5 January 2027. The 25 December date in the requirements document is being checked. | Agreed. 25 Dec pending |

## 1 January 2027: measure definitions

Definitions sent in two messages (volume, time to complete, open backlog; then within time and penalty). The client agreed to both, with these conditions. All are built.

| # | Topic | Client's answer | How it is built |
|---|---|---|---|
| 12 | Duplicates | Keep the earliest opening time; set the rest aside with a reason code. Amenity bookings, visitor passes and TEST rows may be excluded if each is recorded in the rejects table. | CHANNEL_DUPLICATE keeps the row raised first; EXACT_DUPLICATE, OUT_OF_SCOPE and TEST_ROW go to `rejected_rows` |
| 13 | Time to complete for P1 | State that only completion time is measured, as response time is not recorded. Use the recorded completion time and show the 5:45–6:15 pm flag beside it. | Noted on the dashboard and statement; the breach list has a "Completed 5:45–6:15 pm" column |
| 14 | Open backlog | Daily counts are right; show them by priority so P1 is visible on its own. | Backlog trend is split into P1, P2 and P3 |
| 15 | Within time | Use the recorded completion time; show breaches with and without shift-end completions. Working hours 9 am–6 pm Monday–Saturday for P2/P3 at the four working-hours sites; P1 always on the clock. | `pipeline/measures.py`; the statement shows breaches with and without shift-end completions |
| 16 | Penalty exposure | Per site; the cap applies to each site's own monthly total. Show the uncapped figure beside the capped one. | `site_month` and the dashboard show exposure before and after the cap |
| 17 | Open past time at month end | Counts as a breach for that month. | Breach rule in `pipeline/measures.py` |
| 18 | Who sees what | Finance sees penalty exposure for all sites; site managers see only their own site. | Finance uses the main dashboard link. Each site manager gets a link ending in `?site=<SITE NAME>`, which shows only that site. This separates the views but is not a login; a password per site needs the hosting to support sign-in. |

## Change request 1 (week 3): restate breaches without time on hold

| # | Topic | Decision | Status |
|---|---|---|---|
| 19 | Restated statement for one association's site | Breaches and exposure restated leaving out requests that ended on hold, shown beside the original, which stays unchanged. Release 1.1, not the December release. Details in `docs/change_request_1.md`. | Reply sent 1 Jan 2027. Effort, risk and timing agreed (release 1.1 by 5 Jan; hold times from Feb). Restatement only for the agreed site, labelled, beside the original. Site name pending |
