-- Exposure from requests on hold, by site (capped basis, as in query 3).
WITH per_site_month AS (
    SELECT r.site, r.month, max(s.monthly_cap) AS cap,
           sum(CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END) AS all_breaches,
           sum(CASE WHEN NOT r.on_hold_now THEN
               CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END ELSE 0 END) AS without_hold
    FROM request_measures r JOIN dim_site s USING (site)
    WHERE r.breached AND r.site <> 'UNALLOCATED'
    GROUP BY r.site, r.month)
SELECT site,
       sum(least(all_breaches, cap)) - sum(least(without_hold, cap)) AS exposure_from_on_hold,
       sum(least(all_breaches, cap))                                 AS exposure
FROM per_site_month
GROUP BY site
ORDER BY exposure_from_on_hold DESC;
