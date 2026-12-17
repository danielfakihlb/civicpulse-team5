# Design document: CivicPulse Phase 1

Team No 5, Data Science & Analytics. Version 1, 17 December 2026.
Prepared by Daniel Fakih. For approval by Chandan Mishra (mentor).

This document explains how we turn the client's twelve monthly files into checked data, measures, site statements and a dashboard. It covers the tables we build in DuckDB and the rules for setting rows aside. Client decisions referred to here are listed in `docs/decision_log.md`.

## 1. What we found in the files

We looked at all twelve monthly files (31,722 rows) and the targets file before writing this.

| What | How often | How we handle it |
|---|---|---|
| Three date formats (`08-11-2025 20:24`, `14/11/25 06:22 AM`, `2026-08-11T08:40:00`) | All months mix them | Read all three. Correction, not a rejection |
| June 2026 timestamps are in UTC | Whole June file | Add 5 h 30 min (client decision 6) |
| Completed before it was opened | 296 rows | Set aside |
| `TEST` rows | 129 rows | Set aside |
| Exact duplicate rows | 324 rows | Keep one copy, set aside the rest |
| Same request number twice from two channels | About 760 numbers | Keep one row, set aside the other (rule for which to keep is pending, decision 10) |
| Same category spelled several ways (`Plumbing`, `Tap leak`, `PLUMBING - LEAKAGE`) | About 5,000 rows | Map to one category name |
| Site written several ways (`Aravali Hts S-57`, `PALM COURT S-65`, `GROVE`) | About 1,000 rows | Map to the site name in the targets file |
| Blank site | 1,294 rows | Load as `UNALLOCATED`, keep out of penalties (decision 8) |
| Status in upper and lower case | About 2,500 rows | Make upper case |
| Flat written four ways (`T8-804`, `8-804`, `Tower 8 / 804`, `COMMON`) | All rows | Make one format: `T8-804` |
| Priority typed as P1, P2, P3, Urgent, High or blank | All rows | Ignore it. Take priority from the category (decision 3) |
| Amenity bookings and visitor passes | About 5,100 rows | Set aside as out of scope (business rule 4) |
| Resident name and mobile number | All rows | Dropped when the file is read. Never stored in any table |

## 2. How data moves

```
data/raw/*.csv  (never changed)
      |
      v
1. Load      read each file, drop names and mobiles, add file name and row number
      |
      v
2. Check     apply corrections, then the row checks below
      |                     \
      v                      v
3. Warehouse  good rows      rejected_rows (with reason code)
      |
      v
4. Measures   daily table, site statements, breaches, penalty exposure
      |
      v
5. Dashboard (Streamlit) and findings report
```

One command, `python -m pipeline.run`, runs all five steps. Every run writes a run log: file, rows read, rows loaded, rows set aside, time taken, and any corrections such as the June time conversion.

Loading a month again replaces that month's rows. It never adds a second copy. Each row's key is the file name plus the row number, so a reload gives the same result.

## 3. Tables in DuckDB

Stored in `data/processed/civicpulse.duckdb`, with Parquet copies of each table. The SQL for each table sits in `pipeline/sql/` with a comment on what it does.

### 3.1 `stg_requests`: rows as read
One row per row in the files, values as text, plus `source_file` and `source_row`. No names or mobiles.

### 3.2 `rejected_rows`: rows set aside
| Column | Meaning |
|---|---|
| source_file, source_row | Where the row came from |
| req_no | Request number as written |
| reason_code | See section 4 |
| reason_detail | Short explanation, e.g. the value that failed |

### 3.3 `fact_request`: one row per real request
| Column | Meaning |
|---|---|
| req_no | Request number |
| raised_at, completed_at | Local time (IST), after date fixes |
| month | Month raised, e.g. `2026-04` (business rule 1) |
| site_key | Link to `dim_site`, or `UNALLOCATED` |
| category_key | Link to `dim_category` |
| priority | P1, P2 or P3, from the category |
| status | COMPLETED, OPEN, ASSIGNED or ON HOLD |
| source | APP, HELPDESK or SITE OFFICE |
| flat | Tower and flat, one format, or `COMMON` |
| hours_to_complete | Clock hours or working hours, per the site's contract |
| shift_end_flag | True if completed between 5:45 pm and 6:15 pm (decision 1) |
| on_hold_now | True if the current status is ON HOLD (decision 5) |
| breached | True if it missed the contract time |
| source_file, source_row | Trace back to the raw file |

### 3.4 `dim_site`: the 14 sites and their contract terms
From the targets file: site name, P1/P2/P3 hours allowed, clock or working hours, P1/P2/P3 penalty rate, monthly cap. Also holds the list of name variants we map, and the month contract terms start (April 2026 for the two sites added in March, decision 9).

### 3.5 `dim_category`: categories and priority
| Category | Spellings mapped to it | Priority |
|---|---|---|
| LIFT | Lift, Lift stuck, LIFT NOT WORKING | P1 (confirmed) |
| POWER FAILURE | ELECTRICAL - NO POWER IN FLAT | P1 (confirmed) |
| PLUMBING | Plumbing, Tap leak, PLUMBING - LEAKAGE | P2 (to be confirmed) |
| ELECTRICAL | Electrical, MCB tripping | P2 (to be confirmed) |
| SEEPAGE | | P2 (not P1, confirmed; P2 vs P3 to be confirmed) |
| INTERCOM | | P2 (to be confirmed) |
| CARPENTRY | | P3 (to be confirmed) |
| PAINTING | | P3 (to be confirmed) |
| PEST CONTROL | | P3 (to be confirmed) |
| AMENITY BOOKING, VISITOR PASS | | Out of scope |

The full category-to-priority list is pending with the client. This table is the only place priority is set, so changing it later is a one-line change.

### 3.6 `dim_calendar`: one row per day
Date, weekday, month, and whether it is a working day (Monday to Saturday; public holidays pending, decision 2).

### 3.7 `daily_site_category`: the daily table (R9)
One row per day, site and category: opened, completed, and still open at the end of the day.

### 3.8 `site_statement`: monthly statement per site (R22)
One row per site, month and priority: requests, completed within time, breaches, penalty rate, exposure. A total per site and month applies the cap. Unallocated requests are shown as a separate count, not as penalties.

## 4. Row checks and reason codes

Each check runs in this order. A row that fails is set aside with the first code it fails and is never silently fixed. Every check has its own automatic test.

| Code | Check | Example |
|---|---|---|
| `TEST_ROW` | Category is TEST | Business rule 6 |
| `OUT_OF_SCOPE` | Amenity booking or visitor pass | Business rule 4 |
| `EXACT_DUPLICATE` | Same values as a row already loaded | 324 rows |
| `CHANNEL_DUPLICATE` | Same request number already loaded from another channel | Business rule 7 |
| `BAD_RAISED_DATE` | Raised date missing or not a real date | |
| `BAD_COMPLETED_DATE` | Completed date present but not a real date | |
| `CLOSED_BEFORE_OPENED` | Completed earlier than raised | 296 rows |
| `UNKNOWN_CATEGORY` | Category not in `dim_category` after mapping | |
| `UNKNOWN_SITE` | Site given but not one of the 14 after mapping | A blank site is not rejected, it becomes UNALLOCATED |
| `STATUS_DATE_MISMATCH` | Completed with no completion date, or open with one | |
| `WRONG_MONTH_FILE` | Raised date is outside the file's month | 2 rows; raised with the client |

Corrections that do not reject a row (dates, June time zone, spellings, site names, status case, flat format) are each a named rule in code, and the run log counts how many rows each rule changed.

The check: for every file, rows read = rows loaded + rows set aside.

## 5. Measures

Each measure is written once, in `pipeline/measures.py`, and the dashboard and statements read from it.

| Measure | Definition |
|---|---|
| Requests raised | Count of requests by day, site and category |
| Completed | Count with a completion time |
| Open backlog | Requests not completed at the end of each day, and their age |
| Time to complete | Hours from raised to completed; median and 90th percentile |
| Within time | Completed within the site's allowed hours for its priority |
| Breach | Completed late, or still open past the allowed hours (the month-end rule is pending, decision 7) |
| Penalty exposure | Breaches × site rate, per priority, then capped at the site's monthly cap, in whole rupees |

Clock rules:
- Clock-hours sites count every hour.
- Working-hours sites count only 9 am to 6 pm, Monday to Saturday, for P2 and P3. P1 always counts every hour.
- Breaches are shown with and without shift-end-flagged requests, and on-hold requests are shown separately.

## 6. Risks

| Risk | What we do about it |
|---|---|
| Category-to-priority list not yet received | Use the proposed list in 3.5, mark it as provisional, and change one table when it arrives |
| Completion times logged at shift end make some breaches look worse or better | Flag them and show results both ways (decision 1) |
| Hold time cannot be measured | Show requests on hold now as a separate group and state the limit in the report |
| A later month's file changes an earlier statement | Statements are built per month from that month's requests only, so April stays the same after October is loaded |
| Personal data leaks | Names and mobiles are dropped on load; raw files are in `.gitignore` |

## 7. Still open with the client

- Full category-to-priority list (decision 3)
- Public holidays at working-hours sites (decision 2)
- Requests past their time and still open at month end (decision 7)
- Names of the two sites added in March 2026 (decision 9)
- Which row to keep for channel duplicates (decision 10)
- The 2 rows raised outside their file's month
