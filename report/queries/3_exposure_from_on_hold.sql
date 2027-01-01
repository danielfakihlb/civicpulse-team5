-- How much exposure comes from requests on hold: capped exposure with all breaches,
-- minus capped exposure with breached requests that are on hold now left out (R19).
-- Only the current status is recorded, so requests that were on hold earlier cannot be identified.
WITH per_site_month AS (
    SELECT r.site, r.month, max(s.monthly_cap) AS cap,
           sum(CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END) AS all_breaches,
           sum(CASE WHEN NOT r.on_hold_now THEN
               CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END ELSE 0 END) AS without_hold
    FROM request_measures r JOIN dim_site s USING (site)
    WHERE r.breached AND r.site <> 'UNALLOCATED'
    GROUP BY r.site, r.month)
SELECT sum(least(all_breaches, cap))                                  AS exposure,
       sum(least(without_hold, cap))                                  AS exposure_without_on_hold,
       sum(least(all_breaches, cap)) - sum(least(without_hold, cap))  AS exposure_from_on_hold,
       (SELECT count(*) FROM request_measures WHERE breached AND on_hold_now AND site <> 'UNALLOCATED') AS breaches_on_hold,
       (SELECT count(*) FROM request_measures WHERE breached AND site <> 'UNALLOCATED')                AS breaches
FROM per_site_month;
