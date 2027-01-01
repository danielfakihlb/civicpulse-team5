-- Emergencies (P1): breaches and share completed within time, by category.
SELECT category,
       count(*)                                                    AS requests,
       count(*) FILTER (WHERE breached)                            AS breaches,
       round(100.0 * count(*) FILTER (WHERE within_time) / count(*), 1) AS within_time_pct,
       round(median(clock_hours), 1)                               AS median_hours
FROM request_measures
WHERE priority = 'P1' AND site <> 'UNALLOCATED'
GROUP BY category
ORDER BY breaches DESC;
