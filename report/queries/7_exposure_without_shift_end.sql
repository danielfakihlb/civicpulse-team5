-- Capped exposure with breaches completed between 5:45 and 6:15 pm left out (decision 1).
WITH per_site_month AS (
    SELECT r.site, r.month, max(s.monthly_cap) AS cap,
           sum(CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END) AS exposure_before_cap
    FROM request_measures r JOIN dim_site s USING (site)
    WHERE r.breached AND NOT r.shift_end_flag AND r.site <> 'UNALLOCATED'
    GROUP BY r.site, r.month)
SELECT sum(least(exposure_before_cap, cap)) AS exposure_without_shift_end
FROM per_site_month;
