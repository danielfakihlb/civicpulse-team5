-- Review figure 2: hours to complete for P2 requests, November 2025 to October 2026.
-- Dashboard: Overview, Priority = P2, cards "Median hours to complete" and "90th percentile hours".
-- Expected: 8.1 | 48.0
SELECT round(median(clock_hours), 1)             AS median_hours,
       round(quantile_cont(clock_hours, 0.9), 1) AS p90_hours
FROM request_measures
WHERE priority = 'P2' AND completed_at IS NOT NULL;
