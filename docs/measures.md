# Measures: definitions and review figures

Team No 5. Version 1, 1 January 2027. Prepared by Daniel Fakih.

Every measure is defined once, in `pipeline/measures.py` (R10). The five measures (volume, median hours, 90th percentile hours, open backlog, share within time) are the `MEASURES` dictionary there, and the penalty calculation is `penalty_exposure()`. The dashboard imports them from that module; the daily table and the monthly statements use the SQL files in `pipeline/sql/`, built from the same `request_measures` table. Each measure has a test in `tests/test_measures.py` against a small hand-made set of rows with a known answer.

## Client agreement

Sent to Col. Arvind Rathee (Retd.) in the Team Workspace on 1 January 2027. He agreed to the definitions with conditions, all built: duplicates keep the earliest opening time; P1 is measured on completion only, with the 5:45–6:15 pm flag shown; backlog shown by priority; breaches shown with and without shift-end completions; penalty capped per site with the uncapped figure beside it; open requests past their time at month end count as breaches; Finance sees all sites and site managers only their own. Details in `docs/decision_log.md`, decisions 12 to 18.

## Definitions

| Measure | Definition | Requirement |
|---|---|---|
| Requests raised | Requests raised in the period, counted by the day they were raised. A request belongs to the month it was raised. Amenity bookings, visitor passes, TEST rows and duplicates are not requests. | R11, rules 1, 4, 6, 7 |
| Completed | Requests with a completion time. | R11 |
| Open backlog | Requests still open at the end of each day (raised before midnight and not completed by then), with their average age in days, shown by priority so P1 is visible on its own. | R14 |
| Hours to complete | Hours from raised to completed, counting every hour. Reported as the median and the 90th percentile. Completion times logged at shift end are used as recorded (decision 1). | R12 |
| Allowed hours | From the targets file, for the site and the request's priority. Priority comes from the category (decision 3). | R15, R16 |
| Contract hours | Hours to complete on the site's own terms. At WORKING sites, P2 and P3 count only 9 am to 6 pm, Monday to Saturday. P1 always counts every hour (decision 2). | R15 |
| Within time | Completed, and contract hours ≤ allowed hours. Share within time = within time ÷ requests, to one decimal place. | R13, rule 8 |
| Breach | Completed late (contract hours > allowed hours), or still open when its allowed time ran out before the end of the month it was raised in. | R18 |
| Breaches without hold | Breaches, leaving out requests whose current status is ON HOLD. Hold time itself cannot be measured because the files hold only the current status (decision 5). | R19 |
| Breaches without shift-end completions | Breaches, leaving out requests completed between 5:45 pm and 6:15 pm (decision 1). | Decision 1 |
| Emergencies (P1) | Reported separately. The files have no response time, so P1 is measured on completion (decision 4). | R17 |
| Penalty exposure | For each site and month: breaches × the site's rate, per priority, added up and capped at the site's monthly cap. Whole rupees. | R20, rule 8 |
| Unallocated | Requests with no site are counted in volumes but have no contract, so they have no allowed hours, no breaches and no penalty (decision 8). | Rule 5 |

### Points still to confirm with the client

1. Priority for PLUMBING, ELECTRICAL, SEEPAGE, INTERCOM (P2) and CARPENTRY, PAINTING, PEST CONTROL (P3) is provisional until the full category-to-priority list arrives.
2. Public holidays at working-hours sites are treated as working days until the list arrives.
3. The March 2026 grace month for the two new sites is not applied yet, because their names are pending (decision 9).

## Three review figures, with the query that reproduces each

Each query is stored in `docs/review_queries/`. After `python -m pipeline.run`, this command runs all three and checks each against the recorded figure:

```
python -m pipeline.review
```

Result on 1 January 2027: PASS, PASS, PASS.

| # | Figure | Recorded value | Where it shows on the dashboard |
|---|---|---|---|
| 1 | Requests raised, April 2026 | 2,161 | Overview, Date raised 1–30 Apr 2026: "Requests" |
| 2 | P2 hours to complete, median and 90th percentile | 8.1 and 48.0 | Overview, Priority = P2: "Median hours to complete", "90th percentile hours" |
| 3 | Penalty exposure, Aravali Heights, April 2026 | ₹60,000 | Monthly site statement, ARAVALI HEIGHTS, 2026-04: "Exposure with cap" |

### 1. Requests raised in April 2026, all sites: **2,161**

```sql
SELECT count(*) AS requests
FROM request_measures
WHERE month = '2026-04';
```

### 2. Hours to complete, P2 requests, November 2025 to October 2026: median **8.1**, 90th percentile **48.0**

```sql
SELECT round(median(clock_hours), 1)              AS median_hours,
       round(quantile_cont(clock_hours, 0.9), 1)  AS p90_hours
FROM request_measures
WHERE priority = 'P2' AND completed_at IS NOT NULL;
```

### 3. Penalty exposure, Aravali Heights, April 2026: **₹60,000** (capped)

```sql
SELECT priority, count(*) FILTER (WHERE breached) AS breaches
FROM request_measures
WHERE site = 'ARAVALI HEIGHTS' AND month = '2026-04'
GROUP BY priority ORDER BY priority;
```

| Priority | Breaches | Rate (₹) | Exposure (₹) |
|---|---:|---:|---:|
| P1 | 13 | 5,000 | 65,000 |
| P2 | 57 | 500 | 28,500 |
| P3 | 14 | 100 | 1,400 |
| **Total before cap** | | | **94,900** |
| Monthly cap | | | 60,000 |
| **Exposure** | | | **60,000** |

Hand check: 13 × 5,000 + 57 × 500 + 14 × 100 = 94,900, which is above the ₹60,000 cap, so the exposure is ₹60,000. The same figure is in the `site_month` table and on the dashboard's statement tab.

## Whole-year view, for reference

- Requests: 25,422. Share within time (sites with a contract): 59.2%.
- Breaches: 9,808, of which 1,102 are on hold now.
- Penalty exposure, capped per site and month: ₹64,28,800 (₹84,39,350 before caps). In 70 of 168 site-months the cap applies.
