-- Penalty exposure by site, November 2025 to October 2026, before and after each site's monthly cap.
SELECT site,
       sum(exposure_before_cap) AS exposure_before_cap,
       sum(exposure)            AS exposure
FROM site_month
GROUP BY site
ORDER BY exposure DESC;
