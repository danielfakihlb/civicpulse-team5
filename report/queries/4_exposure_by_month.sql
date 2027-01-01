-- Penalty exposure and requests by month, all sites.
SELECT m.month,
       sum(m.exposure_before_cap) AS exposure_before_cap,
       sum(m.exposure)            AS exposure,
       (SELECT count(*) FROM request_measures r WHERE r.month = m.month) AS requests
FROM site_month m
GROUP BY m.month
ORDER BY m.month;
