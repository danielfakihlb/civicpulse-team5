# Change request 1: restate breaches without time waiting for the resident

## The request (from Col. Arvind Rathee (Retd.), week 3)

> One association has agreed in the renewal talks that time waiting for the resident will not count, provided we can evidence it. From January technicians will record hold start and end. For the past year I want breaches restated for that site assuming every request that ended on hold is excluded. Can it be in the December release? Tell me what it involves.

## Our reply (sent in the Team Workspace, 1 January 2027)

1. **What changes:** for the agreed site we add a restated statement beside the original, with breaches and penalty recalculated leaving out every request that ended on hold. The original statement stays unchanged (R23).
2. **Effort:** 1 working day for the restated statement on the dashboard, plus 2 days to use hold start and end times once the first January file arrives.
3. **Risk: low.** Only requests that ended on hold can be excluded; requests held earlier and then completed cannot be identified, so the relief is understated.
4. **When:** not in the December release. Release 1.1 within 2 working days of the client naming the site (by 5 January). Hold start and end times from February, after the January file arrives.

## What was built (release 1.1)

- `pipeline/sql/05_site_statement.sql`: `site_statement` has `exposure_excl_on_hold`; `site_month` has `breaches_excl_on_hold`, `exposure_excl_on_hold_before_cap` and `exposure_excl_on_hold` (cap applied). The original columns are unchanged.
- `pipeline/rules.py`: `RESTATEMENT_SITES` lists the sites the agreement covers. Only those sites show a restatement (client's condition, 1 Jan 2027). It is empty until the client names the site.
- Dashboard, Monthly site statement tab, for those sites only: a section headed "Restatement: time waiting for the resident excluded", marked RESTATEMENT ONLY and placed below the original statement, which stays the deduction basis. A separate line per priority shows exactly what was removed (breaches that ended on hold and their value), then the restated breaches and exposure, before and after the cap.
- The restatement uses the same rule as the findings report (chart 4, query 3), so the figures agree. For example, Emerald Enclave over the year: ₹8,74,400 original, ₹8,07,600 restated.

## Client's answers

Effort and risk accepted, including that the relief is understated for requests held earlier and then completed. Conditions: the hold exclusion applies only to the agreed site; the restated statement stays labelled as a restatement beside the original, with what was removed shown as a separate line.

Timing agreed in principle (1 Jan 2027): release 1.1 by 5 January for the restated statement, hold times from February. The client will confirm the site with Col. Arvind Rathee (Retd.).

## Still to do when the client replies

- Add the site the client names to `RESTATEMENT_SITES` in `pipeline/rules.py` (one line) and upload.
- When the January file arrives with hold start and end columns: subtract hold time from contract hours in `pipeline/measures.py` and add a test.
