-- Penalty exposure by category. Before the cap: breaches x the site's rate for the category's priority.
-- After the cap: each site-month's capped exposure is shared across categories in proportion to
-- their exposure before the cap, so the categories add up to the capped total.
WITH b AS (
    SELECT r.site, r.month, r.category, r.priority,
           sum(CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END) AS before_cap
    FROM request_measures r JOIN dim_site s USING (site)
    WHERE r.breached AND r.site <> 'UNALLOCATED'
    GROUP BY ALL),
t AS (SELECT b.*, sum(before_cap) OVER (PARTITION BY site, month) AS site_month_total FROM b)
SELECT t.category, t.priority,
       sum(t.before_cap)                                        AS exposure_before_cap,
       round(sum(t.before_cap * m.exposure / t.site_month_total)) AS exposure
FROM t JOIN site_month m USING (site, month)
GROUP BY t.category, t.priority
ORDER BY exposure DESC;
