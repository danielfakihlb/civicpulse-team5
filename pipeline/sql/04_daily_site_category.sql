-- daily_site_category: the daily table (R11, R14).
-- One row per day, site and category: requests raised that day, completed that day,
-- and still open at the end of the day, with the average age of those open requests.
-- Built from request_measures (fact_request plus the measures from pipeline/measures.py).

CREATE OR REPLACE TABLE daily_site_category AS
WITH days AS (SELECT day FROM dim_calendar),
keys AS (SELECT DISTINCT site, category FROM request_measures),
grid AS (SELECT d.day, k.site, k.category FROM days d CROSS JOIN keys k),
raised AS (
    SELECT CAST(raised_at AS DATE) AS day, site, category, count(*) AS raised
    FROM request_measures GROUP BY ALL),
completed AS (
    SELECT CAST(completed_at AS DATE) AS day, site, category, count(*) AS completed
    FROM request_measures WHERE completed_at IS NOT NULL GROUP BY ALL),
open_eod AS (
    SELECT g.day, g.site, g.category,
           count(r.req_no) AS open_end_of_day,
           avg(date_diff('hour', r.raised_at, g.day + INTERVAL 1 DAY)) / 24.0 AS avg_open_age_days
    FROM grid g
    JOIN request_measures r
      ON r.site = g.site AND r.category = g.category
     AND r.raised_at < g.day + INTERVAL 1 DAY
     AND (r.completed_at IS NULL OR r.completed_at >= g.day + INTERVAL 1 DAY)
    GROUP BY ALL)
SELECT g.day, g.site, g.category,
       coalesce(ra.raised, 0)          AS raised,
       coalesce(co.completed, 0)       AS completed,
       coalesce(o.open_end_of_day, 0)  AS open_end_of_day,
       round(o.avg_open_age_days, 1)   AS avg_open_age_days
FROM grid g
LEFT JOIN raised    ra USING (day, site, category)
LEFT JOIN completed co USING (day, site, category)
LEFT JOIN open_eod  o  USING (day, site, category)
ORDER BY g.day, g.site, g.category;
