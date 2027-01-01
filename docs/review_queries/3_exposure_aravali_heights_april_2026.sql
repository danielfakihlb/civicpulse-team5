-- Review figure 3: penalty exposure, Aravali Heights, April 2026, with the monthly cap.
-- Dashboard: Monthly site statement, Site = ARAVALI HEIGHTS, Month = 2026-04, card "Exposure with cap".
-- Expected: 60000
WITH per_priority AS (
    SELECT r.priority,
           count(*) FILTER (WHERE r.breached) AS breaches,
           CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END AS rate,
           s.monthly_cap
    FROM request_measures r JOIN dim_site s USING (site)
    WHERE r.site = 'ARAVALI HEIGHTS' AND r.month = '2026-04'
    GROUP BY ALL)
SELECT least(sum(breaches * rate), max(monthly_cap)) AS exposure
FROM per_priority;
